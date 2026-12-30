"""Import books from Open Library into the local catalog and generate embeddings.

Fetches fiction books from Open Library by subject, deduplicates against
existing catalog records, inserts new books into the local MySQL database,
generates BGE embeddings, and stores them in Supabase pgvector.

Usage:
    .venv/Scripts/python.exe scripts/import_openlibrary_catalog.py --limit 600
    .venv/Scripts/python.exe scripts/import_openlibrary_catalog.py --limit 600 --no-embeddings
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import requests
from sqlalchemy.orm import Session, selectinload

from backend.core.database import SessionLocal
from backend.services.book_service import _get_or_create_terms
from backend.schemas.book import BookCreate
from database.models.book import Book
from database.models.library import Genre
from database.models.catalog_metadata import Tag, Theme

try:
    from backend.services.semantic_embedding import get_embedding_provider
    import psycopg
    import os
    from dotenv import load_dotenv
    load_dotenv()
    _EMBEDDING_AVAILABLE = True
except Exception:
    _EMBEDDING_AVAILABLE = False

# Open Library subjects to fetch from - broad range of fiction genres
SUBJECTS = [
    "fantasy",
    "science fiction",
    "mystery",
    "thriller",
    "romance",
    "horror",
    "historical fiction",
    "adventure",
    "young adult",
    "dystopian",
    "magic",
    "dragon",
    "cultivation",
    "progression",
    "litrpg",
    "gameLit",
    "portal fantasy",
    "urban fantasy",
    "dark fantasy",
    "epic fantasy",
    "sword and sorcery",
    "superhero",
    "time travel",
    "steampunk",
    "cyberpunk",
    "space opera",
    "military science fiction",
    "alternate history",
    "ghost stories",
    "vampire fiction",
    "werewolf fiction",
    "zombie fiction",
    "apocalyptic fiction",
    "post-apocalyptic fiction",
    "cozy mystery",
    "police procedural",
    "noir",
    "historical mystery",
    "regency romance",
    "historical romance",
    "paranormal romance",
    "romantic suspense",
    "western",
    "political thriller",
    "spy fiction",
    "legal thriller",
    "medical thriller",
    "disaster fiction",
    "survival fiction",
    "crime fiction",
    "detective fiction",
    "heist fiction",
    "conspiracy fiction",
    "family saga",
    "coming of age",
    "bildungsroman",
    "satire",
    "comedy",
    "humorous fiction",
    "magical realism",
    "fairy tale",
    "folklore",
    "mythology",
    "legend",
    "epic",
    "heroic fantasy",
    "high fantasy",
    "low fantasy",
    "sword and planet",
    "planetary romance",
    "dying earth",
    "new weird",
    "weird fiction",
    "bizarro fiction",
    "slipstream",
    "speculative fiction",
    "utopian fiction",
    "social science fiction",
    "hard science fiction",
    "soft science fiction",
    "first contact",
    "alien invasion",
    "time loop",
    "groundhog day",
    "cultivation novels",
    "xianxia",
    "wuxia",
    "progression fantasy",
    "litrpg",
    "game lit",
    "progression",
    "game lit",
    "ability theft",
    "power absorption",
    "ability copying",
    "antihero",
    "anti-hero",
    "villain protagonist",
    "revenge",
    "redemption",
    "political conspiracy",
    "court intrigue",
    "kingdom building",
    "domain management",
    "reincarnation",
    "transmigration",
    "isekai",
    "summoning",
    "necromancy",
    "blood magic",
    "elemental magic",
    "rune magic",
    "alchemy",
    "artificer",
    "enchanted",
    "cursed",
    "dark lord",
    "chosen one",
    "prophecy",
    "quest",
    "fellowship",
    "companions",
    "found family",
    "mentor",
    "tragic hero",
    "flawed protagonist",
    "strong female lead",
    "strong male lead",
    "ensemble cast",
    "multiple pov",
    "first person",
    "third person",
    "epic length",
    "short novel",
    "novella",
    "series starter",
    "standalone",
]

# Rate limit: Open Library allows ~1 request/second without auth
REQUEST_DELAY = 0.6
BOOKS_PER_SUBJECT = 12


def _ol_search(subject: str, limit: int = BOOKS_PER_SUBJECT) -> list[dict[str, Any]]:
    """Search Open Library for books in a subject."""
    url = "https://openlibrary.org/search.json"
    params = {
        "q": f'subject:"{subject}"',
        "limit": limit,
        "fields": "key,title,author_name,first_publish_year,description,subject,cover_i,ia,ocaid",
    }
    try:
        resp = requests.get(url, params=params, timeout=15)
        if resp.status_code != 200:
            return []
        data = resp.json()
        return data.get("docs", [])
    except Exception:
        return []


def _ol_work_details(work_key: str) -> dict[str, Any]:
    """Fetch work details from Open Library."""
    try:
        resp = requests.get(f"https://openlibrary.org{work_key}.json", timeout=15)
        if resp.status_code != 200:
            return {}
        return resp.json()
    except Exception:
        return {}


def _ol_edition_details(edition_key: str) -> dict[str, Any]:
    """Fetch edition details including description and covers."""
    try:
        resp = requests.get(f"https://openlibrary.org/books/{edition_key}.json", timeout=15)
        if resp.status_code != 200:
            return {}
        return resp.json()
    except Exception:
        return {}


def _extract_description(doc: dict[str, Any]) -> str | None:
    """Extract description text from an Open Library doc."""
    desc = doc.get("description")
    if isinstance(desc, str):
        return desc.strip() or None
    if isinstance(desc, dict):
        value = desc.get("value")
        if isinstance(value, str):
            return value.strip() or None
    return None


def _dedupe_key(title: str, author: str | None) -> str:
    return f"{title.strip().lower()}|{ (author or '').strip().lower() }"


def import_openlibrary_books(
    limit: int = 600,
    generate_embeddings: bool = True,
) -> dict:
    """Import books from Open Library.

    Returns a summary dict with counts.
    """
    db = SessionLocal()
    inserted = 0
    skipped = 0
    errors = 0
    seen_keys: set[str] = set()

    # Load existing title+author keys to avoid duplicates
    existing_books = db.query(Book.title, Book.author).all()
    for title, author in existing_books:
        seen_keys.add(_dedupe_key(title, author))

    # Track embedding provider
    provider = None
    if generate_embeddings and _EMBEDDING_AVAILABLE:
        try:
            provider = get_embedding_provider()
            print("Embedding provider ready.")
        except Exception as exc:
            print(f"Embedding provider unavailable: {exc}")
            provider = None

    pg_conn = None
    if generate_embeddings and provider is not None:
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
            print("Supabase connection ready for embeddings.")
        except Exception as exc:
            print(f"Supabase connection unavailable: {exc}")
            pg_conn = None

    embedding_batch: list[tuple[int, list[float]]] = []

    try:
        for subject in SUBJECTS:
            if inserted + skipped >= limit:
                break
            docs = _ol_search(subject, limit=BOOKS_PER_SUBJECT)
            for doc in docs:
                if inserted + skipped >= limit:
                    break

                title = doc.get("title")
                if not title:
                    continue
                author_list = doc.get("author_name") or []
                author = author_list[0] if author_list else None
                if not author:
                    continue

                dedupe_key = _dedupe_key(title, author)
                if dedupe_key in seen_keys:
                    skipped += 1
                    continue
                seen_keys.add(dedupe_key)

                # Extract description
                description = _extract_description(doc)

                # Try to get richer description from work/edition
                if not description:
                    work_key = doc.get("key")
                    if work_key:
                        work = _ol_work_details(work_key)
                        if work:
                            wdesc = work.get("description")
                            if isinstance(wdesc, str):
                                description = wdesc.strip() or None
                            elif isinstance(wdesc, dict):
                                v = wdesc.get("value")
                                if isinstance(v, str):
                                    description = v.strip() or None

                # Build genres from subjects
                subjects = doc.get("subject") or []
                genres = [s for s in subjects[:3] if isinstance(s, str)]
                themes = [s for s in subjects[3:6] if isinstance(s, str)]

                # Derive tags from subjects
                tags = [s for s in subjects[:5] if isinstance(s, str)]

                # Create book
                try:
                    book_data = BookCreate(
                        title=title.strip()[:255],
                        author=author.strip()[:255] if author else None,
                        description=description,
                        source="openlibrary",
                        external_id=None,
                        cover_url=None,
                        tone=None,
                        pacing=None,
                        length_category=None,
                        genres=genres,
                        themes=themes,
                        tags=tags,
                    )
                    # Check for duplicates within this batch + DB
                    existing = (
                        db.query(Book)
                        .filter(
                            Book.source == "openlibrary",
                            Book.title == book_data.title,
                            Book.author == book_data.author,
                        )
                        .first()
                    )
                    if existing:
                        skipped += 1
                        continue

                    from backend.services.book_service import create_book

                    book = create_book(db, book_data)
                    inserted += 1

                    # Queue embedding generation
                    if provider is not None and pg_conn is not None:
                        text_for_embedding = f"{title}. {author or ''}. {description or ''}"
                        try:
                            vec = provider.embed([text_for_embedding])[0]
                            embedding_batch.append((book.id, vec))
                        except Exception:
                            pass

                    if inserted % 25 == 0:
                        print(f"  Imported {inserted} books...")

                except Exception as exc:
                    errors += 1
                    db.rollback()
                    continue

            time.sleep(REQUEST_DELAY)

        # Write embeddings to Supabase in batch
        if embedding_batch and pg_conn is not None:
            cur = pg_conn.cursor()
            for book_id, vec in embedding_batch:
                vstr = "[" + ",".join(str(float(x)) for x in vec) + "]"
                cur.execute(
                    """
                    INSERT INTO books (id, embedding)
                    VALUES (%s, %s::vector)
                    ON CONFLICT (id) DO UPDATE SET embedding = EXCLUDED.embedding
                    """,
                    (book_id, vstr),
                )
            pg_conn.commit()
            cur.close()
            print(f"  Wrote {len(embedding_batch)} embeddings to Supabase.")

    finally:
        db.close()
        if pg_conn is not None:
            pg_conn.close()

    return {
        "inserted": inserted,
        "skipped": skipped,
        "errors": errors,
        "total": inserted + skipped + errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Import books from Open Library")
    parser.add_argument(
        "--limit",
        type=int,
        default=600,
        help="Maximum number of new books to import",
    )
    parser.add_argument(
        "--no-embeddings",
        action="store_true",
        help="Skip embedding generation and Supabase write",
    )
    args = parser.parse_args()

    result = import_openlibrary_books(
        limit=args.limit,
        generate_embeddings=not args.no_embeddings,
    )
    print(f"\nImport complete: {result['inserted']} inserted, {result['skipped']} skipped, {result['errors']} errors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
