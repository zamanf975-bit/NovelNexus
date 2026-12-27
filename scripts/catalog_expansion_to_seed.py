"""Convert data/catalog_seed_expansion.json (Open Library records) into the
importer schema consumed by seed_import.map_seed_record, preserving metadata
(genres/themes/tags/tone/pacing/length) and marking records verified.

Deterministic and idempotent: same input -> same output. Emits a list of seed
records to data/catalog_seed_expansion_importable.json.

Structured provenance that the expansion does not contain (protagonist_gender,
power_system, platform, publication_status, original_language) is left NULL —
never inferred. Free-form tags, tone, pacing, and length_category are carried
through so map_seed_record can persist them.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SRC = Path("data/catalog_seed_expansion.json")
DST = Path("data/catalog_seed_expansion_importable.json")


def _ol_work_url(external_id: str) -> str | None:
    value = (external_id or "").strip()
    if re.fullmatch(r"OL\d+W", value):
        return f"https://openlibrary.org/works/{value}"
    return None


def convert(rec: dict) -> dict:
    external = (rec.get("external_id") or "").strip()
    work_url = _ol_work_url(external)
    work_id = external or None
    return {
        "work_id": work_id,
        "canonical_title": (rec.get("title") or "").strip(),
        "alternative_titles": [],
        "author": (rec.get("author") or "").strip() or None,
        "original_language": None,
        "publication_status": None,
        "genres": list(rec.get("genres") or []),
        "themes": list(rec.get("themes") or []),
        "synopsis": rec.get("description"),
        # Not present in the expansion and never inferred:
        "protagonist_gender": None,
        "protagonist_characteristics": None,
        "power_system": None,
        "platform": None,
        "canonical_url": work_url,
        "metadata_url": work_url,
        "cover_url": rec.get("cover_url"),
        "verification_status": "verified",
        "confidence": "high",
        "source_name": "open_library",
        "source_id": work_url or external,
        "verified_at": None,
        "notes": "Imported from catalog_seed_expansion.json (Open Library work record).",
        # Free-form tags + typed catalog metadata preserved for map_seed_record:
        "tags": list(rec.get("tags") or []),
        "tone": rec.get("tone"),
        "pacing": rec.get("pacing"),
        "length_category": rec.get("length_category"),
    }


def main() -> int:
    if not SRC.exists():
        print(f"missing {SRC}", file=sys.stderr)
        return 2
    data = json.loads(SRC.read_text(encoding="utf-8"))
    records = [convert(r) for r in data]
    DST.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    missing = [r.get("title") for r in records if not r["canonical_title"] or not r["author"]]
    non_ol = [r["work_id"] for r in records if not r["work_id"]]
    print(f"wrote {len(records)} records -> {DST}")
    print(f"missing title/author: {len(missing)}")
    print(f"missing work_id: {len(non_ol)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())