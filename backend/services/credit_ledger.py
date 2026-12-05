"""Persistent local monthly credit-usage ledger for the Royal Road provider.

Stores only request metadata (the UTC month and a running credit count). It
never stores API keys, review text, or novel content. The ledger is used to
reserve one credit before each external request so concurrent callers cannot
exceed the application-side monthly limit.

Reservations are counted before a request is made and are intentionally not
refunded when a request fails or times out, because the provider may still have
processed (and charged for) a timed-out request.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

logger = logging.getLogger("novelnexus.backend.credit_ledger")


def _utc_month() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


class CreditLedger:
    """Thread-safe, file-backed monthly credit counter with reservations."""

    def __init__(
        self,
        path: str | Path,
        limit: int,
        *,
        month_provider: Callable[[], str] | None = None,
    ) -> None:
        self._path = Path(path)
        self._limit = max(0, int(limit))
        self._month_provider = month_provider or _utc_month
        self._lock = threading.Lock()
        self._month, self._used = self._load()

    def _load(self) -> tuple[str, int]:
        """Load the current month's usage, failing closed on uncertainty.

        A missing file is a fresh start (0 used). Any other read error, a
        corrupt/invalid file, or an invalid count fails closed by reporting the
        month as already at the limit, so no request is made until the ledger is
        readable again.
        """
        month = self._month_provider()
        try:
            raw = self._path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return month, 0
        except OSError as exc:
            logger.error(
                "credit ledger unreadable; failing closed error_type=%s",
                type(exc).__name__,
            )
            return month, self._limit
        try:
            data = json.loads(raw)
        except ValueError:
            logger.error("credit ledger corrupt; failing closed")
            return month, self._limit
        if not isinstance(data, dict) or data.get("month") != month:
            return month, 0
        used = data.get("credits_used")
        if isinstance(used, bool) or not isinstance(used, int) or used < 0:
            logger.error("credit ledger has invalid count; failing closed")
            return month, self._limit
        return month, used

    def _persist(self, month: str, used: int) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._path.with_name(self._path.name + ".tmp")
        temporary.write_text(
            json.dumps({"month": month, "credits_used": used}), encoding="utf-8"
        )
        os.replace(temporary, self._path)

    def reserve(self) -> bool:
        """Reserve one credit atomically. Returns False if it cannot be reserved.

        Fails closed: if the reservation cannot be durably persisted, no credit
        is reserved and the caller must not make the request. Reservations are
        never released on a failed or timed-out request.
        """
        with self._lock:
            month = self._month_provider()
            if month != self._month:
                self._month, self._used = month, 0
            if self._used >= self._limit:
                return False
            new_used = self._used + 1
            try:
                self._persist(month, new_used)
            except OSError as exc:
                logger.error(
                    "credit ledger write failed; failing closed error_type=%s",
                    type(exc).__name__,
                )
                return False
            self._used = new_used
            return True

    @property
    def used(self) -> int:
        with self._lock:
            if self._month_provider() != self._month:
                return 0
            return self._used

    @property
    def limit(self) -> int:
        return self._limit