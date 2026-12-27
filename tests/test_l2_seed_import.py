"""Phase L2.2 tests: BookDetails model, idempotent seed importer, safety.

All tests run against the isolated SQLite ``test_engine`` fixture from
conftest (Base.metadata.create_all). No test touches the real database,
runs Alembic migrations, or performs network calls.
"""

from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from backend.services.seed_import import import_seed, load_seed_records, plan_import
from database.models.book import Book
from database.models.book_details import BookDetails
from database.models.catalog_metadata import Tag, Theme
from database.models.library import Genre


def _session(test_engine):
    return sessionmaker(bind=test_engine, autoflush=False, autocommit=False)()


def _rec(**overrides):
    base = {
        "work_id": "some-book",
        "canonical_title": "Some Book",
        "author": "An Author",
        "synopsis": "A sufficiently long synopsis about some book.",
        "genres": ["Fantasy"],
        "themes": ["Magic"],
        "alternative_titles": [],
        "protagonist_gender": "unknown",
        "protagonist_characteristics": "unknown",
        "power_system": "unknown",
        "publication_status": "unknown",
        "original_language": "unknown",
        "platform": "unknown",
        "canonical_url": "https://openlibrary.org/works/OL123W",
        "metadata_url": "https://openlibrary.org/works/OL123W",
        "cover_url": None,
        "source_id": "/works/OL123W",
        "source_name": "Open Library",
        "verification_status": "verified",
        "confidence": "high",
        "verified_at": "2026-12-10",
        "notes": "",
    }
    base.update(overrides)
    return base


def _counts(db):
    return {
        "books": db.query(Book).count(),
        "details": db.query(BookDetails).count(),
        "genres": db.query(Genre).count(),
        "themes": db.query(Theme).count(),
        "tags": db.query(Tag).count(),
    }


# ---------------------------------------------------------------------------
# Model / relationship behavior
# ---------------------------------------------------------------------------


def test_book_without_details_row_is_valid(test_engine):
    db = _session(test_engine)
    try:
        book = Book(title="Manual Book", author="Someone", source="manual")
        db.add(book)
        db.commit()
        db.refresh(book)
        assert book.details is None
        assert db.query(Book).filter_by(title="Manual Book").one().details is None
    finally:
        db.rollback(); db.close()


def test_details_relationship_round_trip(test_engine):
    db = _session(test_engine)
    try:
        book = Book(title="Seeded", source="open_library", external_id="OL1W")
        db.add(book); db.flush()
        db.add(BookDetails(
            book_id=book.id,
            canonical_url="https://openlibrary.org/works/OL1W",
            protagonist_gender="female",
            alternative_titles=["Alt Title"],
            seed_work_id="seeded",
            verification_status="verified",
            confidence="medium",
            verified_at=date(2026, 12, 10),
        ))
        db.commit()
        loaded = db.query(Book).one()
        assert loaded.details.seed_work_id == "seeded"
        assert loaded.details.alternative_titles == ["Alt Title"]
        assert loaded.details.verified_at == date(2026, 12, 10)
        assert loaded.details.book is loaded
    finally:
        db.rollback(); db.close()


def test_fk_cascade_on_orm_delete(test_engine):
    db = _session(test_engine)
    try:
        book = Book(title="Seeded", source="open_library", external_id="OL2W")
        db.add(book); db.flush()
        db.add(BookDetails(book_id=book.id, seed_work_id="seeded-2"))
        db.commit()
        db.delete(db.query(Book).one())
        db.commit()
        assert db.query(BookDetails).count() == 0
    finally:
        db.rollback(); db.close()


def test_fk_cascade_on_raw_sql_delete(test_engine):
    db = _session(test_engine)
    try:
        book = Book(title="Seeded", source="open_library", external_id="OL3W")
        db.add(book); db.flush()
        db.add(BookDetails(book_id=book.id, seed_work_id="seeded-3"))
        db.commit()
        book_id = book.id
        db.execute(text("PRAGMA foreign_keys=ON"))
        db.execute(text("DELETE FROM books WHERE id = :bid"), {"bid": book_id})
        db.commit()
        assert db.query(BookDetails).count() == 0
    finally:
        db.rollback(); db.close()


def test_unique_source_external_id_enforced(test_engine):
    db = _session(test_engine)
    try:
        db.add(Book(title="One", source="open_library", external_id="OL9W"))
        db.commit()
        db.add(Book(title="Two", source="open_library", external_id="OL9W"))
        with pytest.raises(IntegrityError):
            db.commit()
    finally:
        db.rollback(); db.close()


def test_confidence_check_constraint(test_engine):
    db = _session(test_engine)
    try:
        book = Book(title="Seeded", source="open_library", external_id="OL4W")
        db.add(book); db.flush()
        db.add(BookDetails(book_id=book.id, confidence="urgent"))
        with pytest.raises(IntegrityError):
            db.commit()
    finally:
        db.rollback(); db.close()


def test_seed_work_id_unique_index(test_engine):
    db = _session(test_engine)
    try:
        b1 = Book(title="A", source="open_library", external_id="OL5W")
        b2 = Book(title="B", source="open_library", external_id="OL6W")
        db.add_all([b1, b2]); db.flush()
        db.add_all([
            BookDetails(book_id=b1.id, seed_work_id="dup-work"),
            BookDetails(book_id=b2.id, seed_work_id="dup-work"),
        ])
        with pytest.raises(IntegrityError):
            db.commit()
    finally:
        db.rollback(); db.close()


# ---------------------------------------------------------------------------
# Importer: insert, idempotency, conflicts, backfill, exclusion, rollback
# ---------------------------------------------------------------------------


def test_import_inserts_books_terms_and_details(test_engine):
    db = _session(test_engine)
    try:
        rec = _rec(
            alternative_titles=["Some Book: Alt Edition"],
            protagonist_gender="female",
            platform="Royal Road",
            power_system="System LitRPG merged with eastern cultivation",
        )
        result = import_seed(db, [rec], dry_run=False)
        assert result["summary"]["inserted"] == 1
        book = db.query(Book).one()
        assert book.source == "open_library"
        assert book.external_id == "OL123W"
        assert [g.name for g in book.genres] == ["Fantasy"]
        details = book.details
        assert details is not None
        assert details.canonical_url == "https://openlibrary.org/works/OL123W"
        assert details.protagonist_gender == "female"
        assert details.platform == "Royal Road"
        assert details.power_system.startswith("System LitRPG")
        assert details.alternative_titles == ["Some Book: Alt Edition"]
        assert details.seed_work_id == "some-book"
        assert details.confidence == "high"
        assert details.verified_at == date(2026, 12, 10)
        assert [t.name for t in book.tags] == [
            "protagonist-female", "platform-royal-road", "power-cultivation",
            "power-litrpg", "power-system",
        ]
    finally:
        db.rollback(); db.close()


def test_import_is_idempotent_second_run_changes_nothing(test_engine):
    db = _session(test_engine)
    try:
        records = [
            _rec(),
            _rec(work_id="other-book", canonical_title="Other Book",
                 source_id="/works/OL999W", genres=["Science Fiction"], themes=["Space"]),
        ]
        first = import_seed(db, records, dry_run=False)
        assert first["summary"]["inserted"] == 2
        counts_after_first = _counts(db)

        second = import_seed(db, records, dry_run=False)
        assert second["summary"]["inserted"] == 0
        assert second["summary"]["already_present"] == 2
        assert _counts(db) == counts_after_first
    finally:
        db.rollback(); db.close()


def test_dry_run_writes_nothing(test_engine):
    db = _session(test_engine)
    try:
        result = import_seed(db, [_rec()], dry_run=True)
        assert result["summary"]["dry_run"] is True
        assert result["summary"]["inserted"] == 1
        assert _counts(db) == {"books": 0, "details": 0, "genres": 0, "themes": 0, "tags": 0}
    finally:
        db.rollback(); db.close()


def test_conflict_same_external_id_different_content_not_overwritten(test_engine):
    db = _session(test_engine)
    try:
        existing = Book(
            title="Some Book", author="An Author", description="MANUAL DESCRIPTION",
            source="open_library", external_id="OL123W",
        )
        db.add(existing); db.commit()

        result = import_seed(db, [_rec()], dry_run=False)
        assert result["summary"]["conflict"] == 1
        assert result["summary"]["inserted"] == 0
        stored = db.query(Book).one()
        assert stored.description == "MANUAL DESCRIPTION"
        assert stored.details is None  # conflict never backfills or overwrites
    finally:
        db.rollback(); db.close()


def test_conflict_cross_source_same_work_manual_book_untouched(test_engine):
    db = _session(test_engine)
    try:
        manual = Book(
            title="Some Book", author="An Author", description="Hand curated.",
            source="manual",
        )
        db.add(manual); db.commit()

        result = import_seed(db, [_rec()], dry_run=False)
        assert result["summary"]["conflict"] == 1
        assert db.query(Book).count() == 1
        assert db.query(Book).one().source == "manual"
        assert db.query(BookDetails).count() == 0
    finally:
        db.rollback(); db.close()


def test_details_backfill_when_book_exists_without_details(test_engine):
    db = _session(test_engine)
    try:
        rec = _rec()
        book = Book(
            title=rec["canonical_title"], author=rec["author"],
            description=rec["synopsis"], source="open_library", external_id="OL123W",
        )
        db.add(book); db.flush()
        from backend.services.book_service import _get_or_create_terms
        book.genres = _get_or_create_terms(db, Genre, ["Fantasy"])
        book.themes = _get_or_create_terms(db, Theme, ["Magic"])
        db.commit()

        result = import_seed(db, [rec], dry_run=False)
        assert result["summary"]["details_backfilled"] == 1
        stored = db.query(Book).one()
        assert stored.details is not None
        assert stored.details.seed_work_id == "some-book"
        assert db.query(Book).count() == 1
    finally:
        db.rollback(); db.close()


def test_partial_records_are_excluded_never_imported(test_engine):
    db = _session(test_engine)
    try:
        result = import_seed(db, [_rec(verification_status="partially_verified")], dry_run=False)
        assert result["summary"]["excluded_partial"] == 1
        assert result["summary"]["inserted"] == 0
        assert _counts(db)["books"] == 0
    finally:
        db.rollback(); db.close()


def test_invalid_record_error_isolated_others_commit(test_engine):
    db = _session(test_engine)
    try:
        records = [
            _rec(work_id="good-1", canonical_title="Good One", source_id="/works/OL1W"),
            _rec(work_id="bad", canonical_title="Bad Confidence", source_id="/works/OL2W",
                 confidence="urgent"),
            _rec(work_id="good-2", canonical_title="Good Two", source_id="/works/OL3W"),
        ]
        result = import_seed(db, records, dry_run=False)
        assert result["summary"]["inserted"] == 2
        assert result["summary"]["error"] == 1
        titles = {b.title for b in db.query(Book).all()}
        assert titles == {"Good One", "Good Two"}
    finally:
        db.rollback(); db.close()


def test_commit_failure_rolls_back_entire_batch(test_engine, monkeypatch):
    db = _session(test_engine)
    try:
        def boom():
            raise RuntimeError("commit boom")

        monkeypatch.setattr(db, "commit", boom)
        with pytest.raises(RuntimeError, match="commit boom"):
            import_seed(db, [_rec()], dry_run=False)
        monkeypatch.undo()
        assert _counts(db)["books"] == 0
        assert _counts(db)["details"] == 0
    finally:
        db.rollback(); db.close()


def test_missing_details_table_refuses_apply_before_writing(test_engine):
    db = _session(test_engine)
    try:
        BookDetails.__table__.drop(test_engine)
        plan = plan_import(db, [_rec()])
        assert plan["summary"]["details_table_exists"] is False
        assert plan["summary"]["inserted"] == 1
        with pytest.raises(RuntimeError, match="0005_book_details"):
            import_seed(db, [_rec()], dry_run=False)
        assert db.query(Book).count() == 0
    finally:
        db.rollback(); db.close()


# ---------------------------------------------------------------------------
# Genre overrides, unknown preservation, existing catalog compatibility
# ---------------------------------------------------------------------------


def test_explicit_genre_overrides_applied_in_import(test_engine):
    db = _session(test_engine)
    try:
        iron = _rec(work_id="iron-prince", canonical_title="Iron Prince",
                    source_id="/works/OL777W", genres=[],
                    themes=["Military academy", "Artificial intelligence"])
        perfect = _rec(work_id="the-perfect-run", canonical_title="The Perfect Run",
                       source_id="/works/OL888W", genres=[],
                       themes=["Time loops", "Superpowers"],
                       power_system="Time save-point: redo life on death (per synopsis)")
        result = import_seed(db, [iron, perfect], dry_run=False)
        assert result["summary"]["inserted"] == 2
        by_title = {b.title: b for b in db.query(Book).all()}
        assert [g.name for g in by_title["Iron Prince"].genres] == ["Science Fiction"]
        assert [g.name for g in by_title["The Perfect Run"].genres] == ["Urban Fantasy"]
        assert "power-time-loop" in [t.name for t in by_title["The Perfect Run"].tags]
        assert db.query(Genre).filter_by(name="Progression Fantasy").count() == 0
    finally:
        db.rollback(); db.close()


def test_unknown_metadata_preserved_verbatim(test_engine):
    db = _session(test_engine)
    try:
        import_seed(db, [_rec()], dry_run=False)
        details = db.query(BookDetails).one()
        assert details.protagonist_gender == "unknown"
        assert details.protagonist_characteristics == "unknown"
        assert details.power_system == "unknown"
        assert details.publication_status == "unknown"
        assert details.original_language == "unknown"
        assert details.platform == "unknown"
        assert details.alternative_titles == []
        assert db.query(Book).one().tags == []
    finally:
        db.rollback(); db.close()


def test_existing_manual_catalog_untouched_by_import(test_engine):
    db = _session(test_engine)
    try:
        manual = Book(title="Sky Pride", author="Warby Picus", source="manual",
                      description="Hand-curated entry.")
        db.add(manual); db.commit()
        manual_id = manual.id

        import_seed(db, [_rec()], dry_run=False)
        db.expire_all()
        stored_manual = db.query(Book).filter_by(id=manual_id).one()
        assert stored_manual.description == "Hand-curated entry."
        assert stored_manual.details is None
        assert db.query(Book).count() == 2
    finally:
        db.rollback(); db.close()


def test_load_seed_records_shape(tmp_path):
    path = tmp_path / "seed.json"
    path.write_text('{"records": [{"work_id": "x"}]}', encoding="utf-8")
    assert load_seed_records(path) == [{"work_id": "x"}]
    path.write_text('[{"work_id": "y"}]', encoding="utf-8")
    assert load_seed_records(path) == [{"work_id": "y"}]
