"""Deterministic work-level deduplication for recommendation results.

Two records are the same *work* when their normalized titles are identical
and their authors do not conflict (equal when both present; one missing is
allowed so a local record can dedupe against an external candidate lacking
an author). Conflicting authors, or identical titles with both authors
missing, are never merged. The representative edition is the most complete
record (description evidence, structured metadata, external reference),
tie-broken by score then stable id. Records are never modified or deleted;
deduplication only controls which record occupies a result slot.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable


def _words(value: object) -> list[str]:
    if not isinstance(value, str):
        return []
    return re.findall(r"[\w]+", value.casefold(), flags=re.UNICODE)


def normalize_title(value: object) -> str:
    tokens = _words(value)
    if len(tokens) > 1 and tokens[0] in {"the", "a", "an"}:
        tokens = tokens[1:]
    return " ".join(tokens)


def normalize_author(value: object) -> str:
    tokens = _words(value)
    if tokens and tokens[0] == "by":
        tokens = tokens[1:]
    return " ".join(tokens)


def same_work(
    title_a: object, author_a: object, title_b: object, author_b: object
) -> bool:
    title_a_n = normalize_title(title_a)
    if not title_a_n or title_a_n != normalize_title(title_b):
        return False
    author_a_n = normalize_author(author_a)
    author_b_n = normalize_author(author_b)
    if author_a_n and author_b_n:
        return author_a_n == author_b_n
    if not author_a_n and not author_b_n:
        # No author evidence on either side: identical titles alone are not
        # enough to merge potentially unrelated books.
        return False
    return True


def completeness_key(
    *,
    description: object,
    metadata_count: int = 0,
    has_external_ref: bool = False,
) -> tuple[int, int, int, int]:
    desc_len = len(description) if isinstance(description, str) else 0
    return (
        1 if desc_len >= 80 else 0,
        desc_len,
        int(metadata_count or 0),
        1 if has_external_ref else 0,
    )


def _get(record: object, name: str):
    if isinstance(record, dict):
        return record.get(name)
    return getattr(record, name, None)


def record_identity(record: object) -> tuple[str, str, tuple, str]:
    """(title, author, completeness, stable_id) for a book-like record."""
    genres = _get(record, "genres") or []
    tags = _get(record, "tags") or []
    themes = _get(record, "themes") or []
    completeness = completeness_key(
        description=_get(record, "description"),
        metadata_count=len(genres) + len(tags) + len(themes),
        has_external_ref=bool(
            _get(record, "external_id")
            or _get(record, "cover_url")
            or _get(record, "source_url")
        ),
    )
    stable_id = _get(record, "candidate_id") or _get(record, "id")
    return (
        _get(record, "title") or "",
        _get(record, "author") or "",
        completeness,
        str(stable_id if stable_id is not None else ""),
    )


def _representative_key(item_identity: tuple, score: float) -> tuple:
    _title, _author, completeness, stable_id = item_identity
    # Ascending sort key: most complete first, then highest score, then
    # lowest stable id, so selection is fully deterministic.
    return (
        tuple(-part for part in completeness),
        -float(score or 0.0),
        stable_id,
    )


def dedupe_by_work(
    items: Iterable,
    identity_fn: Callable[[object], tuple[str, str, tuple, str]],
    score_fn: Callable[[object], float] = lambda item: float(
        item.get("score", 0.0) if isinstance(item, dict) else 0.0
    ),
) -> list:
    """Keep one representative per work, preserving score order (stable)."""
    items = list(items)
    groups: list[list[int]] = []
    title_buckets: dict[str, list[int]] = {}
    for idx, item in enumerate(items):
        title, author, _comp, _sid = identity_fn(item)
        bucket = title_buckets.setdefault(normalize_title(title), [])
        placed = False
        for group_idx in bucket:
            first_title, first_author, _c, _s = identity_fn(items[groups[group_idx][0]])
            if same_work(first_title, first_author, title, author):
                groups[group_idx].append(idx)
                placed = True
                break
        if not placed:
            bucket.append(len(groups))
            groups.append([idx])

    representatives: list[int] = []
    for group in groups:
        best = min(group, key=lambda i: _representative_key(identity_fn(items[i]), score_fn(items[i])))
        representatives.append(best)
    # Stable sort by score desc keeps the caller's ordering for ties.
    representatives.sort(key=lambda i: -score_fn(items[i]))
    return [items[i] for i in representatives]


def ranked_item_identity(item: object) -> tuple[str, str, tuple, str]:
    """Identity for a ranked result dict carrying 'book' or 'external_book'."""
    if isinstance(item, dict) and isinstance(item.get("external_book"), dict):
        return record_identity(item["external_book"])
    if isinstance(item, dict) and "book" in item:
        return record_identity(item["book"])
    return record_identity(item)


def dedupe_ranked_items(items: list) -> list:
    """Deduplicate ranked recommendation dicts before top-N selection."""
    return dedupe_by_work(items, ranked_item_identity)


def dedupe_similarities(similarities: dict, books_by_id: dict) -> dict:
    """Collapse retrieval similarities to one id per work (best edition)."""
    def _identity_for(book_id):
        book = books_by_id.get(book_id)
        if book is None:
            return (f"__missing_{book_id}", "", (0, 0, 0, 0), str(book_id))
        title, author, completeness, _sid = record_identity(book)
        return (title, author, completeness, str(book_id))

    ids = list(similarities)
    representatives = dedupe_by_work(
        ids,
        _identity_for,
        score_fn=lambda book_id: float(similarities.get(book_id, 0.0)),
    )
    return {book_id: similarities[book_id] for book_id in representatives}
