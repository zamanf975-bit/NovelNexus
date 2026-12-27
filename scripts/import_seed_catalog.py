"""Seed catalog importer CLI (Phase L2.2). DRY-RUN BY DEFAULT.

Without ``--execute`` this only plans (SELECT-only) and prints the report —
it writes nothing. ``--execute`` applies the plan transactionally; it
refuses to run when migration ``0005_book_details`` has not been applied.

    # Dry-run (safe, read-only):
    ./.venv/Scripts/python.exe scripts/import_seed_catalog.py

    # Actual import (requires separately executed migration + approval):
    ./.venv/Scripts/python.exe scripts/import_seed_catalog.py --execute
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.core.database import SessionLocal  # noqa: E402
from backend.services.seed_import import import_seed, load_seed_records  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--seed",
        default="data/catalog_seed_50.json",
        help="Path to the seed JSON (default: data/catalog_seed_50.json)",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Apply the import. Without this flag the run is a read-only dry-run.",
    )
    args = parser.parse_args(argv)

    records = load_seed_records(args.seed)
    db = SessionLocal()
    try:
        result = import_seed(db, records, dry_run=not args.execute)
    except RuntimeError as exc:
        print(json.dumps({"error": str(exc)}))
        return 3
    except Exception as exc:  # apply aborted; importer already rolled back
        print(json.dumps({"aborted": f"{type(exc).__name__}: {exc}"}))
        return 4
    finally:
        db.rollback()
        db.close()

    summary = result["summary"]
    print(json.dumps(summary, indent=1, default=str))
    for entry in result["entries"]:
        if entry["disposition"] not in ("inserted", "already_present"):
            print(
                f'  {entry["disposition"]}: {entry["title"]!r}'
                + (f' diff={entry["diff_fields"]}' if entry["diff_fields"] else "")
                + (f' messages={entry["messages"]}' if entry["messages"] else "")
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
