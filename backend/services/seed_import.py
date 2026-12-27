"""Idempotent, transaction-safe seed catalog importer (Phase L2.2).

Imports the 46 verified Open Library seed records using the approved
``seed_catalog_mapping`` contract. Nothing in this module runs against a
database unless a caller passes a session to ``apply_import`` /
``import_seed``; planning is SELECT-only.

Dispositions (reported separately, never silently merged):
- ``inserted``: no book with the (source, external_id) key; created with
  genres/themes/tags and a ``book_details`` provenance row.
- ``already_present`` (skipped): identical mapped book + details exist.
- ``details_backfilled`` (updated): identical book exists but has no
  details row; only the details row is created. Book fields are never
  modified by a backfill.
- ``conflict``: a book with the same (source, external_id), or a same-work
  book under another source (e.g. manually curated), exists with different
  mapped content. Reported with differing fields; **never overwritten**.
- ``error``: record fails validation (BookCreate rules, confidence
  vocabulary, verified_at parsing) or fails during apply inside its
  savepoint. Other records are unaffected.
- ``excluded_partial`` (skipped): ``verification_status != "verified"``;
  the four partial seed records are never imported.

Transaction model: ``apply_import`` takes ownership of the session
transaction (any read transaction left by planning is rolled back first),
then applies all inserts/backfills in **one explicit transaction —
all-or-nothing**. Per-record validation, conflicts, and skips are decided
at plan time; apply-time races are re-checked. Any unexpected failure
during apply (including commit) rolls back the entire batch and
re-raises — and because import is idempotent, the operator fixes the cause
and simply re-runs. (Per-record SAVEPOINTs were considered and rejected:
on SQLite/pysqlite a savepoint issued before the driver's implicit BEGIN
becomes the outermost transaction and RELEASE silently commits, defeating
rollback; all-or-nothing semantics are driver-proof and sufficient given
idempotent re-runs.)

Re-running is safe: identical state yields ``already_present`` everywhere,
with no duplicate books, terms, or details rows (details uniqueness on
``seed_work_id`` is the database-level backstop).
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from backend.schemas.book import BookCreate
from backend.services.book_service import _get_or_create_terms, _metadata_slug
from backend.services.seed_catalog_mapping import (
    PROPOSED_GENRE_OVERRIDES,
    map_seed_record,
)
from backend.services.work_dedupe import same_work
from database.models.book import Book
from database.models.book_details import CONFIDENCE_VALUES, BookDetails
from database.models.catalog_metadata import Tag, Theme
from database.models.library import Genre

INSERT = "inserted"
ALREADY_PRESENT = "already_present"
DETAILS_BACKFILLED = "details_backfilled"
CONFLICT = "conflict"
ERROR = "error"
EXCLUDED_PARTIAL = "excluded_partial"


def load_seed_records(path: str | Path) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return list(data) if isinstance(data, list) else list(data.get("records", []))


def details_table_exists(db: Session) -> bool:
    return inspect(db.get_bind()).has_table("book_details")


def _parse_verified_at(value) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value).strip())


def _build_details_values(provenance: dict) -> dict:
    """Provenance sidecar -> BookDetails kwargs, with validation."""
    confidence = provenance.get("confidence")
    if confidence is not None:
        if not isinstance(confidence, str) or confidence.casefold() not in CONFIDENCE_VALUES:
            raise ValueError(f"invalid confidence value: {confidence!r}")
    return {
        "canonical_url": provenance.get("canonical_url"),
        "metadata_url": provenance.get("metadata_url"),
        "protagonist_gender": provenance.get("protagonist_gender"),
        "protagonist_characteristics": provenance.get("protagonist_characteristics"),
        "power_system": provenance.get("power_system"),
        "publication_status": provenance.get("publication_status"),
        "original_language": provenance.get("original_language"),
        "platform": provenance.get("platform"),
        "alternative_titles": list(provenance.get("alternative_titles") or []),
        "seed_work_id": provenance.get("work_id"),
        "verification_status": provenance.get("verification_status"),
        "confidence": confidence,
        "verified_at": _parse_verified_at(provenance.get("verified_at")),
    }


def _term_slugs(terms) -> set[str]:
    return {_metadata_slug(t.name) for t in terms}


def _book_diffs(book: Book, mapped: dict) -> list[str]:
    diffs = []
    if (book.title or "").strip() != mapped["title"]:
        diffs.append("title")
    if (book.author or None) != (mapped["author"] or None):
        diffs.append("author")
    if (book.description or None) != (mapped["description"] or None):
        diffs.append("description")
    if (book.cover_url or None) != (mapped["cover_url"] or None):
        diffs.append("cover_url")
    if _term_slugs(book.genres) != {_metadata_slug(g) for g in mapped["genres"]}:
        diffs.append("genres")
    if _term_slugs(book.themes) != {_metadata_slug(t) for t in mapped["themes"]}:
        diffs.append("themes")
    if _term_slugs(book.tags) != {_metadata_slug(t) for t in mapped["tags"]}:
        diffs.append("tags")
    return diffs


def _details_diffs(details: BookDetails, values: dict) -> list[str]:
    diffs = []
    for field, expected in values.items():
        actual = getattr(details, field, None)
        if isinstance(expected, list):
            actual_list = list(actual) if actual is not None else []
            if actual_list != expected:
                diffs.append(field)
        elif actual != expected:
            diffs.append(field)
    return diffs


def plan_import(
    db: Session,
    records: list[dict],
    *,
    genre_overrides: dict[str, list[str]] | None = None,
) -> dict:
    """SELECT-only planning. Returns {"entries": [...], "summary": {...}}."""
    has_details_table = details_table_exists(db)
    existing_terms = {
        "genres": {slug for (_id, slug) in db.query(Genre.id, Genre.slug).all()},
        "themes": {slug for (_id, slug) in db.query(Theme.id, Theme.slug).all()},
        "tags": {slug for (_id, slug) in db.query(Tag.id, Tag.slug).all()},
    }
    catalog_identity = db.query(Book.id, Book.title, Book.author, Book.source, Book.external_id).all()

    entries: list[dict] = []
    seen_keys: set[tuple[str, str]] = set()
    new_terms = {"genres": set(), "themes": set(), "tags": set()}

    for rec in records:
        entry = {
            "work_id": rec.get("work_id"),
            "title": rec.get("canonical_title"),
            "disposition": None,
            "diff_fields": [],
            "messages": [],
            "mapped": None,
            "details_values": None,
        }
        if rec.get("verification_status") != "verified":
            entry["disposition"] = EXCLUDED_PARTIAL
            entries.append(entry)
            continue

        mapped_full = map_seed_record(rec, genre_overrides=genre_overrides)
        mapped = mapped_full["book"]
        provenance = mapped_full["provenance"]
        entry["mapped"] = mapped
        entry["title"] = mapped["title"]

        try:
            BookCreate(**mapped)
            details_values = _build_details_values(provenance)
        except (ValidationError, ValueError) as exc:
            entry["disposition"] = ERROR
            entry["messages"].append(str(exc)[:300])
            entries.append(entry)
            continue
        entry["details_values"] = details_values

        key = (mapped["source"], mapped["external_id"] or "")
        if mapped["external_id"] and key in seen_keys:
            entry["disposition"] = CONFLICT
            entry["messages"].append("duplicate (source, external_id) within seed batch")
            entries.append(entry)
            continue
        seen_keys.add(key)

        existing = None
        if mapped["external_id"]:
            existing = (
                db.query(Book)
                .filter(Book.source == mapped["source"], Book.external_id == mapped["external_id"])
                .first()
            )
        if existing is None:
            clash = None
            for _bid, btitle, bauthor, bsource, _bext in catalog_identity:
                if same_work(mapped["title"], mapped["author"], btitle, bauthor):
                    clash = (btitle, bsource)
                    break
            if clash is not None:
                entry["disposition"] = CONFLICT
                entry["messages"].append(
                    f"same work exists under source={clash[1]!r} as {clash[0]!r}; not touched"
                )
                entries.append(entry)
                continue
            entry["disposition"] = INSERT
            for field in ("genres", "themes", "tags"):
                for name in mapped[field]:
                    name_slug = _metadata_slug(name)
                    if name_slug not in existing_terms[field]:
                        new_terms[field].add(name)
            entries.append(entry)
            continue

        diffs = _book_diffs(existing, mapped)
        details = existing.details if has_details_table else None
        if details is None:
            if diffs:
                entry["disposition"] = CONFLICT
                entry["diff_fields"] = diffs
            else:
                entry["disposition"] = DETAILS_BACKFILLED
                entry["messages"].append(
                    "book exists without details row"
                    if has_details_table
                    else "book_details table missing (migration 0005 not applied)"
                )
        else:
            detail_diffs = _details_diffs(details, details_values)
            if diffs or detail_diffs:
                entry["disposition"] = CONFLICT
                entry["diff_fields"] = diffs + [f"details.{f}" for f in detail_diffs]
            else:
                entry["disposition"] = ALREADY_PRESENT
        entries.append(entry)

    summary = {
        "total_records": len(entries),
        "inserted": sum(1 for e in entries if e["disposition"] == INSERT),
        "already_present": sum(1 for e in entries if e["disposition"] == ALREADY_PRESENT),
        "details_backfilled": sum(1 for e in entries if e["disposition"] == DETAILS_BACKFILLED),
        "conflict": sum(1 for e in entries if e["disposition"] == CONFLICT),
        "error": sum(1 for e in entries if e["disposition"] == ERROR),
        "excluded_partial": sum(1 for e in entries if e["disposition"] == EXCLUDED_PARTIAL),
        "details_table_exists": has_details_table,
        "new_genre_terms": sorted(new_terms["genres"]),
        "new_theme_terms": sorted(new_terms["themes"]),
        "new_tag_terms": sorted(new_terms["tags"]),
    }
    return {"entries": entries, "summary": summary}


def _apply_insert(db: Session, entry: dict) -> None:
    mapped = entry["mapped"]
    book = Book(
        title=mapped["title"],
        author=mapped["author"],
        description=mapped["description"],
        source=mapped["source"],
        external_id=mapped["external_id"],
        cover_url=mapped["cover_url"],
        tone=mapped["tone"],
        pacing=mapped["pacing"],
        length_category=mapped["length_category"],
    )
    db.add(book)
    db.flush()
    book.genres = _get_or_create_terms(db, Genre, mapped["genres"])
    book.themes = _get_or_create_terms(db, Theme, mapped["themes"])
    book.tags = _get_or_create_terms(db, Tag, mapped["tags"])
    db.add(BookDetails(book_id=book.id, **entry["details_values"]))
    db.flush()


def _apply_backfill(db: Session, entry: dict) -> None:
    mapped = entry["mapped"]
    existing = (
        db.query(Book)
        .filter(Book.source == mapped["source"], Book.external_id == mapped["external_id"])
        .first()
    )
    if existing is None:
        raise RuntimeError("backfill target vanished during apply")
    if existing.details is not None:
        entry["disposition"] = ALREADY_PRESENT
        return
    db.add(BookDetails(book_id=existing.id, **entry["details_values"]))
    db.flush()


def apply_import(db: Session, plan: dict) -> dict:
    """Execute a plan in one explicit all-or-nothing transaction.

    Takes ownership of the session transaction: any transaction left open
    by planning (read-only SELECTs) is rolled back first, then an explicit
    transaction is begun. Any unexpected failure rolls back the whole
    batch and re-raises; re-running after fixing the cause is safe because
    import is idempotent.
    """
    summary = plan["summary"]
    actionable = [
        e for e in plan["entries"] if e["disposition"] in (INSERT, DETAILS_BACKFILLED)
    ]
    if actionable and not summary["details_table_exists"]:
        raise RuntimeError(
            "book_details table does not exist; apply migration 0005_book_details first"
        )

    if db.in_transaction():
        db.rollback()
    db.begin()
    try:
        for entry in actionable:
            if entry["disposition"] == INSERT:
                # Race-safe re-check at apply time.
                mapped = entry["mapped"]
                twin = (
                    db.query(Book)
                    .filter(
                        Book.source == mapped["source"],
                        Book.external_id == mapped["external_id"],
                    )
                    .first()
                )
                if twin is not None:
                    diffs = _book_diffs(twin, mapped)
                    entry["disposition"] = CONFLICT if diffs else ALREADY_PRESENT
                    entry["diff_fields"] = diffs
                else:
                    _apply_insert(db, entry)
            else:
                _apply_backfill(db, entry)
        db.commit()
    except Exception:
        db.rollback()
        raise

    refreshed = {
        INSERT: 0,
        ALREADY_PRESENT: 0,
        DETAILS_BACKFILLED: 0,
        CONFLICT: 0,
        ERROR: 0,
        EXCLUDED_PARTIAL: 0,
    }
    for e in plan["entries"]:
        refreshed[e["disposition"]] = refreshed.get(e["disposition"], 0) + 1
    summary.update(refreshed)
    return summary


def import_seed(
    db: Session,
    records: list[dict],
    *,
    dry_run: bool = True,
    genre_overrides: dict[str, list[str]] | None = PROPOSED_GENRE_OVERRIDES,
) -> dict:
    """Plan always; apply only when dry_run is False. Returns the report."""
    plan = plan_import(db, records, genre_overrides=genre_overrides)
    if dry_run:
        summary = dict(plan["summary"])
        summary["dry_run"] = True
        return {"summary": summary, "entries": plan["entries"]}
    summary = apply_import(db, plan)
    summary["dry_run"] = False
    return {"summary": summary, "entries": plan["entries"]}
