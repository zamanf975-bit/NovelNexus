"""MySQL-to-PostgreSQL data migration for NovelNexus.

READ-ONLY on MySQL. Writes to PostgreSQL only when --execute is passed.
Default mode is dry-run: reports what would happen without writing anything.

Does not modify .env, requirements files, or any existing source files.
Does not commit or push Git changes.
Preserves the original MySQL database completely.

Usage:
    # Dry run (default) - shows what would happen, no writes:
    python scripts/migrate_mysql_to_postgres.py

    # Execute the migration:
    PG_USER=... PG_PASSWORD=... python scripts/migrate_mysql_to_postgres.py --execute

Environment variables required for PostgreSQL target:
    PG_USER, PG_PASSWORD            (credentials, required)
    PG_HOST, PG_PORT, PG_DBNAME, PG_SSLMODE, PG_CONNECT_TIMEOUT (optional, have defaults)
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

PROJECT_ROOT = r"C:\Users\USER\Desktop\NovelNexus"
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from backend.core.database import engine as mysql_engine
from backend.core.database_postgres import get_postgres_url, get_engine


# Migration order: parent tables before dependent tables.
# Each entry: (table_name, primary_key_columns)
MIGRATION_ORDER = [
    ("users", ["id"]),
    ("genres", ["id"]),
    ("tags", ["id"]),
    ("themes", ["id"]),
    ("books", ["id"]),
    ("user_profiles", ["user_id"]),
    ("book_details", ["book_id"]),
    ("user_library_entries", ["user_id", "book_id"]),
    ("user_preferred_genres", ["user_id", "genre_id"]),
    ("book_genres", ["book_id", "genre_id"]),
    ("book_tags", ["book_id", "tag_id"]),
    ("book_themes", ["book_id", "theme_id"]),
]

# Tables with single auto-increment PK that need sequence synchronization
SEQUENCE_TABLES = ["users", "genres", "tags", "themes", "books"]


def get_table_columns(conn, table: str) -> list[str]:
    """Return ordered column names for a MySQL table."""
    result = conn.execute(text(f"SELECT * FROM `{table}` LIMIT 0"))
    return list(result.keys())


def read_mysql_rows(conn, table: str) -> list[dict[str, Any]]:
    """Read all rows from a MySQL table as a list of dicts."""
    columns = get_table_columns(conn, table)
    cols_sql = ", ".join(f"`{c}`" for c in columns)
    result = conn.execute(text(f"SELECT {cols_sql} FROM `{table}`"))
    return [dict(row) for row in result.mappings()]


def write_pg_rows(conn, table: str, rows: list[dict[str, Any]]) -> int:
    """Write rows to a PostgreSQL table. Returns count written."""
    if not rows:
        return 0
    # MySQL TINYINT(1) is read as Python int (0/1); PostgreSQL BOOLEAN
    # requires actual bool values. Convert is_active on the users table.
    if table == "users":
        for row in rows:
            if "is_active" in row and isinstance(row["is_active"], int):
                row["is_active"] = bool(row["is_active"])
    columns = list(rows[0].keys())
    cols_sql = ", ".join(f'"{c}"' for c in columns)
    placeholders = ", ".join(f":{c}" for c in columns)
    insert_sql = text(f'INSERT INTO "{table}" ({cols_sql}) VALUES ({placeholders})')
    conn.execute(insert_sql, rows)
    return len(rows)


def reset_pg_sequences(conn) -> None:
    """Reset PostgreSQL identity sequences so nextval > MAX(id).

    setval(seq, max_id, true) makes nextval return max_id + 1.
    Empty tables: max_id is NULL -> COALESCE to 0 -> nextval returns 1
    (no skipped ID). Non-empty tables: nextval returns MAX(id) + 1.
    """
    for table in SEQUENCE_TABLES:
        conn.execute(
            text(
                f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                f"COALESCE(MAX(id), 0), true) FROM {table}"
            )
        )


def create_pg_schema(database_url: str, execute: bool) -> None:
    """Create PostgreSQL schema using existing Alembic upgrade history."""
    if not execute:
        masked = database_url.split("@")[-1] if "@" in database_url else database_url
        print(f"[DRY RUN] Would run: alembic upgrade head -> {masked}")
        return
    alembic_cfg = Config("alembic.ini")
    # Alembic uses configparser, which interprets '%' as interpolation.
    # Escape '%' as '%%' so passwords containing '%' are passed literally.
    alembic_cfg.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(alembic_cfg, "head")
    print("[OK] PostgreSQL schema created via Alembic upgrade head.")


def pg_tables_have_data(conn) -> list[str]:
    """Return list of tables that already contain rows in PostgreSQL.

    Used as a safety guard before data transfer: abort if any target
    table already has data to avoid silent duplication or overwrite.
    """
    nonempty: list[str] = []
    for table, _pks in MIGRATION_ORDER:
        result = conn.execute(text(f'SELECT COUNT(*) AS cnt FROM "{table}"'))
        if result.scalar() > 0:
            nonempty.append(table)
    return nonempty


def migrate_data(execute: bool) -> dict[str, int]:
    """Transfer data from MySQL to PostgreSQL in dependency order.

    Returns per-table row counts. No writes occur unless execute=True.
    """
    counts: dict[str, int] = {}

    with mysql_engine.connect() as mysql_conn:
        mysql_conn = mysql_conn.execution_options(autocommit=True)

        if not execute:
            for table, pks in MIGRATION_ORDER:
                rows = read_mysql_rows(mysql_conn, table)
                count = len(rows)
                counts[table] = count
                print(f"  Would write {count} rows to {table}")
            return counts

        with get_engine().begin() as pg_trans:
            try:
                already = pg_tables_have_data(pg_trans)
                if already:
                    raise RuntimeError(
                        "PostgreSQL tables already contain data: "
                        f"{', '.join(already)}. Aborting to prevent "
                        "silent duplication or overwrite."
                    )
                for table, pks in MIGRATION_ORDER:
                    rows = read_mysql_rows(mysql_conn, table)
                    count = len(rows)
                    counts[table] = count

                    if rows:
                        write_pg_rows(pg_trans, table, rows)

                    print(f"  Wrote {count} rows to {table}")

                reset_pg_sequences(pg_trans)
                print("  Reset PostgreSQL identity sequences.")
            except Exception:
                raise

    return counts


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Migrate NovelNexus data from MySQL to PostgreSQL"
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Actually perform the migration (default is dry-run, no writes)",
    )
    args = parser.parse_args()

    try:
        pg_url = get_postgres_url()
    except KeyError as exc:
        print(f"ERROR: Missing required environment variable: {exc}")
        print("Set PG_USER and PG_PASSWORD before running.")
        sys.exit(1)

    # Mask password in display
    pg_url_str = pg_url.render_as_string(hide_password=True)

    print("=== NovelNexus MySQL-to-PostgreSQL Migration ===")
    print(f"Mode: {'EXECUTE' if args.execute else 'DRY RUN (no writes)'}")
    print(f"Target PostgreSQL: {pg_url_str}")
    print()

    print("Step 1: Create PostgreSQL schema via Alembic")
    create_pg_schema(pg_url.render_as_string(hide_password=False), args.execute)
    print()

    print("Step 2: Transfer data (dependency order, parents before children):")
    counts = migrate_data(args.execute)
    print()

    print("Summary:")
    total = 0
    for table, count in counts.items():
        print(f"  {table}: {count} rows")
        total += count
    print(f"  Total: {total} rows")
    print()

    if not args.execute:
        print("This was a dry run. Re-run with --execute to perform the migration.")


if __name__ == "__main__":
    main()
