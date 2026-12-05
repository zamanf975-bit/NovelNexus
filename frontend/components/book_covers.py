from urllib.parse import urlsplit, urlunsplit
from collections.abc import Callable


def normalize_cover_url(value: str | None) -> str | None:
    """Accept usable HTTP(S) cover URLs and upgrade plain HTTP to HTTPS."""
    if not isinstance(value, str) or not value.strip():
        return None

    try:
        parsed = urlsplit(value.strip())
        if (
            parsed.scheme.lower() not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            return None
        return urlunsplit(
            ("https", parsed.netloc, parsed.path, parsed.query, parsed.fragment)
        )
    except ValueError:
        return None


def resolve_cover_url(
    stored_url: str | None,
    title: str,
    author: str,
    fallback_lookup: Callable[[str, str], str | None],
) -> str | None:
    """Prefer a stored URL, then use the existing external cover lookup."""
    cover_url = normalize_cover_url(stored_url)
    if cover_url:
        return cover_url
    return normalize_cover_url(fallback_lookup(title, author))
