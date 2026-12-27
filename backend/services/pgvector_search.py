"""PostgreSQL pgvector semantic search helpers."""

from __future__ import annotations

import os
from typing import Sequence

import psycopg


def _conn():
    from dotenv import load_dotenv
    load_dotenv()
    return psycopg.connect(
        host=os.getenv("PG_HOST", "aws-0-ap-southeast-1.pooler.supabase.com"),
        port=int(os.getenv("PG_PORT", "5432")),
        dbname=os.getenv("PG_DBNAME", "postgres"),
        user=os.getenv("PG_USER", "postgres.fmeypwatcbarpselnsed"),
        password=os.getenv("PG_PASSWORD", "").strip(chr(34)),
        sslmode="require",
    )


def search_similar_books(query_vector, limit=50):
    conn = _conn()
    cur = conn.cursor()
    vstr = "[" + ",".join(str(float(x)) for x in query_vector) + "]"
    cur.execute(
        "SELECT id, 1 - (embedding <=> %s::vector) AS similarity FROM books WHERE embedding IS NOT NULL ORDER BY embedding <=> %s::vector LIMIT %s",
        (vstr, vstr, limit),
    )
    result = {row[0]: float(row[1]) for row in cur.fetchall()}
    conn.close()
    return result
