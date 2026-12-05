"""Controlled, opt-in live smoke test for the Royal Road evidence adapter.

FREE TIER ONLY. This performs at most one fiction request and one reviews
request (<= 2 credits) for a single Royal Road fiction id, then prints a
redacted summary. It refuses to run unless the feature is enabled AND a key is
configured, and it never prints the API key or full review text.

Run it yourself (PowerShell) with your own key supplied via the environment;
never commit the key:

    $env:ROYALROAD_EVIDENCE_ENABLED = "true"
    $env:ROYALROAD_API_KEY = "your-own-api-sh-key"
    ./.venv/Scripts/python.exe scripts/live_royalroad_smoke.py 21220

This script is not part of the automated test suite and is the only place a
real API call is expected to happen. The 24-hour cache and the monthly credit
ledger still apply, so re-running within the cache window spends nothing.
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

# Allow running as a plain script from the repository root.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.core.config import settings
from backend.services import royalroad_evidence_service as rrs
from backend.services.credit_ledger import CreditLedger


def main(argv: list[str]) -> int:
    fiction_id = argv[1] if len(argv) > 1 else "21220"

    if not settings.royalroad_evidence_enabled:
        print(
            "Refusing to run: set ROYALROAD_EVIDENCE_ENABLED=true in the "
            "environment first."
        )
        return 2
    if rrs.is_placeholder_key(settings.royalroad_api_key):
        print(
            "Refusing to run: ROYALROAD_API_KEY is empty or a placeholder. "
            "Set your own real API key."
        )
        return 2
    if not rrs.is_configured():
        print(
            "Refusing to run: the Royal Road evidence integration is not "
            "configured."
        )
        return 2

    ledger = CreditLedger(
        settings.royalroad_credit_ledger_path,
        settings.royalroad_monthly_credit_limit,
    )
    if ledger.used >= ledger.limit:
        print(
            f"Refusing to run: monthly credit cap reached "
            f"({ledger.used}/{ledger.limit})."
        )
        return 3

    book = SimpleNamespace(source="royalroad", external_id=fiction_id)
    evidence = rrs.fetch_candidate_evidence(book)

    print(f"fiction_id={fiction_id}")
    print(f"ratings={len(evidence.ratings)}")
    for rating in evidence.ratings:
        print(
            f"  source={rating.source} "
            f"average={rating.average_rating}/{rating.rating_scale} "
            f"count={rating.rating_count} url={rating.reference_url}"
        )
    print(f"reviews={len(evidence.reviews)}")
    for review in evidence.reviews[:3]:
        # Print only the id and length; never the full review text.
        print(
            f"  id={review.review_id} chars={len(review.text)} "
            f"url={review.reference_url}"
        )

    after = CreditLedger(
        settings.royalroad_credit_ledger_path,
        settings.royalroad_monthly_credit_limit,
    )
    print(f"credits_used_this_month={after.used}/{after.limit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))