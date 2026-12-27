"""Generate Supabase SQL seed script from catalog_seed_expansion_importable.json.

Run: python scripts/generate_catalog_sql.py
Output: supabase/sql/catalog_seed_expansion.sql

The generated script is read-only preparation for the Supabase Dashboard SQL
Editor. It is idempotent (every INSERT uses ON CONFLICT DO NOTHING) and safe
to re-run. It does NOT overwrite existing rows.
"""
import json
import re
from pathlib import Path

SOURCE = "open_library"
SEED_FILE = Path("data/catalog_seed_expansion_importable.json")
OUT_FILE = Path("supabase/sql/catalog_seed_expansion.sql")


def sql_str(val):
    if val is None:
        return "NULL"
    return "'" + str(val).replace("'", "''") + "'"


def sql_date(val):
    if val is None:
        return "NULL"
    return sql_str(str(val))


def slug(name):
    value = re.sub(r"[^\w-]+", "-", name.casefold(), flags=re.UNICODE)
    return re.sub(r"-+", "-", value).strip("-")


def external_id_of(rec):
    """Open Library work key: final path segment of source_id/work_id."""
    sid = rec.get("source_id") or rec.get("work_id") or ""
    sid = str(sid).strip().rstrip("/")
    return sid.split("/")[-1] or None


def load_records():
    with SEED_FILE.open(encoding="utf-8") as fh:
        return json.load(fh)


def collect_vocab(records):
    genres, themes, tags = set(), set(), set()
    for b in records:
        for g in b.get("genres", []) or []:
            genres.add(g)
        for t in b.get("themes", []) or []:
            themes.add(t)
        for t in b.get("tags", []) or []:
            tags.add(t)
    return genres, themes, tags


def build_lines(records):
    genres, themes, tags = collect_vocab(records)
    lines = []
    lines.append("-- ====================================================================")
    lines.append("-- NovelNexus Catalog Expansion Seed — Supabase SQL")
    lines.append("-- Read-only preparation: do not execute without explicit approval.")
    lines.append("-- Idempotent: safe to re-run (every INSERT uses ON CONFLICT DO NOTHING).")
    lines.append("-- Does not overwrite existing rows.")
    lines.append("-- Target: 49 existing + 76 new books (125 total).")
    lines.append("-- ====================================================================")
    lines.append("")
    lines.append("BEGIN;")
    lines.append("")

    def section(title):
        lines.append("-- ====================================================================")
        lines.append(f"-- {title}")
        lines.append("-- ====================================================================")
        lines.append("")

    section("1. Insert genres (reuse existing)")
    for g in sorted(genres):
        lines.append(
            f"INSERT INTO public.genres (name, slug) VALUES ({sql_str(g)}, {sql_str(slug(g))}) ON CONFLICT (slug) DO NOTHING;"
        )
    lines.append("")

    section("2. Insert themes (reuse existing)")
    for t in sorted(themes):
        lines.append(
            f"INSERT INTO public.themes (name, slug) VALUES ({sql_str(t)}, {sql_str(slug(t))}) ON CONFLICT (slug) DO NOTHING;"
        )
    lines.append("")

    section("3. Insert tags (reuse existing)")
    for t in sorted(tags):
        lines.append(
            f"INSERT INTO public.tags (name, slug) VALUES ({sql_str(t)}, {sql_str(slug(t))}) ON CONFLICT (slug) DO NOTHING;"
        )
    lines.append("")

    section("4. Insert books + junctions + book_details (reuse existing)")
    # Advance the books.id serial past existing rows so new inserts do not
    # collide with pre-existing primary keys. ON CONFLICT (source, external_id)
    # then only skips genuinely duplicate seed records.
    lines.append(
        "SELECT setval('books_id_seq', COALESCE((SELECT max(id) FROM public.books), 1), true);"
    )
    lines.append("")
    for b in records:
        title = (b.get("canonical_title") or "").strip()
        author = (b.get("author") or "").strip() or None
        description = b.get("synopsis")
        cover_url = b.get("cover_url")
        tone = b.get("tone")
        pacing = b.get("pacing")
        length_category = b.get("length_category")
        ext_id = external_id_of(b)
        work_id = b.get("work_id")

        lines.append(f"-- {title} by {author}")
        lines.append(
            "INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)"
        )
        lines.append(
            f"VALUES ({sql_str(title)}, {sql_str(author)}, {sql_str(description)}, {sql_str(SOURCE)}, {sql_str(ext_id)}, {sql_str(cover_url)}, {sql_str(tone)}, {sql_str(pacing)}, {sql_str(length_category)})"
        )
        lines.append(f"ON CONFLICT (source, external_id) DO NOTHING;")
        lines.append("")

        for g in b.get("genres", []) or []:
            lines.append(f"INSERT INTO public.book_genres (book_id, genre_id)")
            lines.append(
                f"SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g"
            )
            lines.append(
                f"WHERE b.source = {sql_str(SOURCE)} AND b.external_id = {sql_str(ext_id)} AND g.slug = {sql_str(slug(g))}"
            )
            lines.append(f"ON CONFLICT (book_id, genre_id) DO NOTHING;")
        for t in b.get("themes", []) or []:
            lines.append(f"INSERT INTO public.book_themes (book_id, theme_id)")
            lines.append(
                f"SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t"
            )
            lines.append(
                f"WHERE b.source = {sql_str(SOURCE)} AND b.external_id = {sql_str(ext_id)} AND t.slug = {sql_str(slug(t))}"
            )
            lines.append(f"ON CONFLICT (book_id, theme_id) DO NOTHING;")
        for t in b.get("tags", []) or []:
            lines.append(f"INSERT INTO public.book_tags (book_id, tag_id)")
            lines.append(
                f"SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t"
            )
            lines.append(
                f"WHERE b.source = {sql_str(SOURCE)} AND b.external_id = {sql_str(ext_id)} AND t.slug = {sql_str(slug(t))}"
            )
            lines.append(f"ON CONFLICT (book_id, tag_id) DO NOTHING;")

        # book_details — keyed by seed_work_id so re-runs never overwrite.
        lines.append(
            "INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,"
        )
        lines.append(
            "protagonist_characteristics, power_system, publication_status, original_language, platform,"
        )
        lines.append(
            "alternative_titles, seed_work_id, verification_status, confidence, verified_at)"
        )
        lines.append(
            "SELECT b.id,"
            f" {sql_str(b.get('canonical_url'))}, {sql_str(b.get('metadata_url'))}, {sql_str(b.get('protagonist_gender'))},"
            f" {sql_str(b.get('protagonist_characteristics'))}, {sql_str(b.get('power_system'))}, {sql_str(b.get('publication_status'))},"
            f" {sql_str(b.get('original_language'))}, {sql_str(b.get('platform'))}, {sql_str(json.dumps(b.get('alternative_titles') or [], ensure_ascii=False))},"
            f" {sql_str(work_id)}, {sql_str(b.get('verification_status'))}, {sql_str(b.get('confidence'))}, {sql_date(b.get('verified_at'))}"
            f" FROM public.books b WHERE b.source = {sql_str(SOURCE)} AND b.external_id = {sql_str(ext_id)}"
        )
        lines.append(f"ON CONFLICT (seed_work_id) DO NOTHING;")
        lines.append("")

    lines.append("COMMIT;")
    lines.append("")
    lines.append("-- ====================================================================")
    lines.append("-- End of catalog seed expansion (read-only preparation)")
    lines.append("-- ====================================================================")
    return "\n".join(lines) + "\n"


def main():
    records = load_records()
    sql = build_lines(records)
    OUT_FILE.write_text(sql, encoding="utf-8")
    print(f"Generated SQL with {len(records)} books -> {OUT_FILE}")
    print(f"Genres: {len(collect_vocab(records)[0])}, Themes: {len(collect_vocab(records)[1])}, Tags: {len(collect_vocab(records)[2])}")


if __name__ == "__main__":
    main()
