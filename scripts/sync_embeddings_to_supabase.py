"""Sync new Open Library books from local MySQL to Supabase with embeddings.

Reads books from MySQL that don't yet have embeddings in Supabase,
generates BGE embeddings, and inserts/upserts them into Supabase's
books table (id, title, author, description, embedding).

Usage:
    .venv/Scripts/python.exe scripts/sync_embeddings_to_supabase.py --limit 600
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.core.database import SessionLocal
from database.models.book import Book

try:
    from backend.services.semantic_embedding import get_embedding_provider
    import psycopg
    import os
    from dotenv import load_dotenv
    load_dotenv()
    _EMBEDDING_AVAILABLE = True
except Exception as exc:
    print(f"Embedding deps unavailable: {exc}")
    _EMBEDDING_AVAILABLE = False


def sync_embeddings(limit: int = 600) -> dict:
    db = SessionLocal()
    synced = 0
    errors = 0

    # Get books from MySQL that are openlibrary source and have descriptions
    books = (
        db.query(Book)
        .filter(Book.source == "openlibrary")
        .order_by(Book.id.asc())
        .limit(limit)
        .all()
    )

    print(f"Found {len(books)} openlibrary books in MySQL")

    provider = None
    pg_conn = None

    if _EMBEDDING_AVAILABLE:
        try:
            provider = get_embedding_provider()
            print("Embedding provider ready.")
        except Exception as exc:
            print(f"Embedding provider unavailable: {exc}")

        try:
            load_dotenv = __import__("dotenv", fromlist=["load_dotenv"]).load_dotenv
            load_dotenv()
            pg_conn = psycopg.connect(
                host=os.getenv("PG_HOST", "aws-0-ap-southeast-1.pooler.supabase.com"),
                port=int(os.getenv("PG_PORT", "5432")),
                dbname=os.getenv("PG_DBNAME", "postgres"),
                user=os.getenv("PG_USER", "postgres.fmeypwatcbarpselnsed"),
                password=os.getenv("PG_PASSWORD", "").strip(chr(34)),
                sslmode="require",
            )
            print("Supabase connection ready.")
        except Exception as exc:
            print(f"Supabase connection unavailable: {exc}")
            pg_conn = None

    if pg_conn is None:
        print("Cannot sync without Supabase connection.")
        db.close()
        return {"synced": 0, "errors": 0, "total": len(books)}

    cur = pg_conn.cursor()

    try:
        for book in books:
            try:
                text = f"{book.title}. {book.author or ''}. {book.description or ''}"
                vec = provider.embed([text])[0]
                vstr = "[" + ",".join(str(float(x)) for x in vec) + "]"

                cur.execute(
                    """
                    INSERT INTO books (id, title, author, description, source, embedding)
                    VALUES (%s, %s, %s, %s, %s, %s::vector)
                    ON CONFLICT (id) DO NOTHING
                    """,
                    (
                        book.id,
                        book.title,
                        book.author,
                        book.description,
                        "openlibrary",
                        vstr,
                    ),
                )
                synced += 1

                if synced % 50 == 0:
                    pg_conn.commit()
                    print(f"  Synced {synced} books...")

            except Exception as exc:
                errors += 1
                print(f"  Error on book {book.id}: {exc}")
                continue

        pg_conn.commit()
        cur.close()

    finally:
        db.close()
        if pg_conn is not None:
            pg_conn.close()

    print(f"\nSync complete: {synced} synced, {errors} errors")
    return {"synced": synced, "errors": errors, "total": len(books)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync embeddings to Supabase")
    parser.add_argument("--limit", type=int, default=600, help="Max books to sync")
    args = parser.parse_args()
    sync_embeddings(limit=args.limit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
