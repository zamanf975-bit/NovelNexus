"""Persisted Tavily credit ledger with atomic reservations and settlement.

Generalizes the API.SH `CreditLedger` pattern (fail-closed, thread-safe,
file-backed, atomic replace) for Tavily's per-call billing model:

- Basic search: 1 credit per API request.
- Advanced search: 2 credits per API request.
- Basic extract: 1 credit per 5 successful URL extractions.

Callers reserve the worst-case credits *before* the API call, then settle
against the actual billable amount once the outcome is known. Settlement is
idempotent per reservation id: settling the same reservation twice is a
no-op. Reservations that time out after the request was sent should be
settled at the full reserved amount (the provider may have processed --
and charged for -- the request); requests rejected before processing
(HTTP 4xx) settle at 0. The caller decides based on the outcome and passes
the actual billable credits to `settle`.

Limits are enforced against both a monthly and a daily credit counter.
State is a single process-local ledger guarded by a thread lock (same
assumption as the API.SH ledger): concurrent threads in this process
cannot overspend; running multiple processes against one ledger file is
not supported.

This is a separate implementation from `credit_ledger.CreditLedger`
because (a) billing granularity differs (multi-credit reservations with
settlement adjustment vs reserve-one-never-refund), and (b) the existing
ledger's on-disk format is covered by its own tests.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

logger = logging.getLogger("novelnexus.backend.tavily_ledger")


def _utc_month() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


def _utc_day() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class TavilyCreditLedger:
    """Thread-safe, file-backed Tavily credit counter with reservations."""

    def __init__(
        self,
        path: str | Path,
        monthly_limit: int,
        daily_limit: int,
        *,
        month_provider: Callable[[], str] | None = None,
        day_provider: Callable[[], str] | None = None,
    ) -> None:
        self._path = Path(path)
        self._monthly_limit = max(0, int(monthly_limit))
        self._daily_limit = max(0, int(daily_limit))
        self._month_provider = month_provider or _utc_month
        self._day_provider = day_provider or _utc_day
        self._lock = threading.Lock()
        self._state = self._load()

    # -- persistence -----------------------------------------------------

    def _load(self) -> dict:
        month = self._month_provider()
        day = self._day_provider()
        fresh = {
            "month": month,
            "credits_used": 0,
            "day": day,
            "day_credits_used": 0,
            "reservations": {},
            "fail_closed": False,
        }
        try:
            raw = self._path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return fresh
        except OSError as exc:
            logger.error("tavily ledger unreadable; failing closed error_type=%s", type(exc).__name__)
            fresh["fail_closed"] = True
            fresh["credits_used"] = self._monthly_limit
            fresh["day_credits_used"] = self._daily_limit
            return fresh
        try:
            data = json.loads(raw)
        except ValueError:
            logger.error("tavily ledger corrupt; failing closed")
            fresh["fail_closed"] = True
            fresh["credits_used"] = self._monthly_limit
            fresh["day_credits_used"] = self._daily_limit
            return fresh
        if not isinstance(data, dict):
            fresh["fail_closed"] = True
            return fresh
        if data.get("month") == month and isinstance(data.get("credits_used"), int) and not isinstance(data.get("credits_used"), bool):
            fresh["credits_used"] = max(0, data["credits_used"])
        if data.get("day") == day and isinstance(data.get("day_credits_used"), int) and not isinstance(data.get("day_credits_used"), bool):
            fresh["day_credits_used"] = max(0, data["day_credits_used"])
        reservations = data.get("reservations")
        if data.get("month") == month and isinstance(reservations, dict):
            fresh["reservations"] = {
                str(k): v
                for k, v in reservations.items()
                if isinstance(v, dict) and isinstance(v.get("reserved"), int)
            }
        return fresh

    def _persist(self, state: dict) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._path.with_name(self._path.name + ".tmp")
        payload = {
            "month": state["month"],
            "credits_used": state["credits_used"],
            "day": state["day"],
            "day_credits_used": state["day_credits_used"],
            "reservations": state["reservations"],
        }
        temporary.write_text(json.dumps(payload), encoding="utf-8")
        os.replace(temporary, self._path)

    def _refresh_windows_locked(self) -> None:
        month = self._month_provider()
        day = self._day_provider()
        if month != self._state["month"]:
            self._state["month"] = month
            self._state["credits_used"] = 0
            self._state["reservations"] = {}
        if day != self._state["day"]:
            self._state["day"] = day
            self._state["day_credits_used"] = 0

    # -- reservations ----------------------------------------------------

    def reserve(self, amount: int, reservation_id: str | None = None) -> str | None:
        """Atomically reserve ``amount`` credits. Returns the reservation id.

        Returns ``None`` (fail closed, caller must not call the provider)
        when the amount would exceed the monthly or daily limit, or when
        the reservation cannot be persisted. Re-reserving with an existing
        unsettled (or settled) reservation id returns that id without
        double-counting.
        """
        amount = int(amount)
        if amount <= 0:
            return None
        rid = reservation_id or uuid.uuid4().hex
        with self._lock:
            self._refresh_windows_locked()
            existing = self._state["reservations"].get(rid)
            if existing is not None:
                return rid
            if self._state.get("fail_closed"):
                return None
            if self._state["credits_used"] + amount > self._monthly_limit:
                return None
            if self._state["day_credits_used"] + amount > self._daily_limit:
                return None
            new_state = {
                **self._state,
                "credits_used": self._state["credits_used"] + amount,
                "day_credits_used": self._state["day_credits_used"] + amount,
                "reservations": {
                    **self._state["reservations"],
                    rid: {"reserved": amount, "settled": False, "actual": None},
                },
            }
            try:
                self._persist(new_state)
            except OSError as exc:
                logger.error("tavily ledger write failed; failing closed error_type=%s", type(exc).__name__)
                return None
            self._state = new_state
            return rid

    def settle(self, reservation_id: str, actual: int) -> bool:
        """Settle a reservation at ``actual`` billable credits. Idempotent.

        Adjusts both counters by ``actual - reserved`` exactly once.
        Settling an already-settled or unknown reservation is a no-op and
        returns ``False``.
        """
        actual = max(0, int(actual))
        with self._lock:
            self._refresh_windows_locked()
            entry = self._state["reservations"].get(reservation_id)
            if entry is None or entry.get("settled"):
                return False
            reserved = int(entry["reserved"])
            delta = actual - reserved
            new_reservations = {
                **self._state["reservations"],
                reservation_id: {"reserved": reserved, "settled": True, "actual": actual},
            }
            new_state = {
                **self._state,
                "credits_used": max(0, self._state["credits_used"] + delta),
                "day_credits_used": max(0, self._state["day_credits_used"] + delta),
                "reservations": new_reservations,
            }
            try:
                self._persist(new_state)
            except OSError as exc:
                logger.error("tavily ledger settle write failed error_type=%s", type(exc).__name__)
                return False
            self._state = new_state
            return True

    def release(self, reservation_id: str) -> bool:
        """Refund a reservation in full (settle at 0). Idempotent."""
        return self.settle(reservation_id, 0)

    # -- introspection ---------------------------------------------------

    @property
    def credits_used(self) -> int:
        with self._lock:
            self._refresh_windows_locked()
            return self._state["credits_used"]

    @property
    def day_credits_used(self) -> int:
        with self._lock:
            self._refresh_windows_locked()
            return self._state["day_credits_used"]

    @property
    def monthly_limit(self) -> int:
        return self._monthly_limit

    @property
    def daily_limit(self) -> int:
        return self._daily_limit
