import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
import streamlit as st
import requests

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"
if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))

from components.book_covers import normalize_cover_url, resolve_cover_url
from services import api_client


APP_PATH = FRONTEND_DIR / "app.py"


def test_cover_url_normalization_rejects_missing_and_invalid_values():
    assert normalize_cover_url(None) is None
    assert normalize_cover_url(" ") is None
    assert normalize_cover_url("javascript:alert(1)") is None
    assert normalize_cover_url("https://user:pass@example.test/cover.jpg") is None
    assert normalize_cover_url("http://covers.example.test/cover.jpg") == (
        "https://covers.example.test/cover.jpg"
    )


def test_missing_or_invalid_stored_cover_uses_lookup_then_falls_back():
    lookup_results = []

    def lookup(title, author):
        lookup_results.append((title, author))
        return None

    assert resolve_cover_url(None, "Sample", "Author", lookup) is None
    assert resolve_cover_url("javascript:bad", "Sample", "Author", lookup) is None
    assert lookup_results == [("Sample", "Author"), ("Sample", "Author")]

    assert resolve_cover_url(
        "not a URL",
        "Sample",
        "Author",
        lambda title, author: "http://images.example.test/sample.jpg",
    ) == "https://images.example.test/sample.jpg"


def test_home_renders_catalog_cover_url(monkeypatch):
    cover_url = "https://covers.example.test/sky-pride.webp"
    rendered_images = []
    monkeypatch.setattr(
        api_client,
        "get_books",
        lambda token, limit=50: [
            {
                "title": "Sky Pride",
                "author": "Warby Picus",
                "source": "royalroad",
                "cover_url": cover_url,
            }
        ],
    )
    monkeypatch.setattr(
        st,
        "image",
        lambda image, **kwargs: rendered_images.append(image),
    )

    app = AppTest.from_file(str(APP_PATH))
    app.session_state["access_token"] = "test-token"
    app.session_state["current_user"] = {
        "username": "reader",
        "email": "reader@example.test",
    }
    app.session_state["main_navigation"] = "Home"
    app.run(timeout=30)

    assert not app.exception
    assert rendered_images == [cover_url]


@pytest.mark.parametrize("cover_url", [None, "javascript:alert(1)"])
def test_home_uses_visual_fallback_when_cover_is_missing_or_invalid(
    monkeypatch, cover_url
):
    rendered_images = []
    fallback_cards = []
    original_html = st.html

    class EmptyGoogleBooksResponse:
        def raise_for_status(self):
            return None

        @staticmethod
        def json():
            return {"items": []}

    monkeypatch.setattr(
        api_client,
        "get_books",
        lambda token, limit=50: [
            {
                "title": "Novel With No Cover",
                "author": "Sample Author",
                "source": "manual",
                "cover_url": cover_url,
            }
        ],
    )
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: EmptyGoogleBooksResponse())
    monkeypatch.setattr(st, "image", lambda image, **kwargs: rendered_images.append(image))

    def capture_html(body, *args, **kwargs):
        if "book-cover cover-1" in body:
            fallback_cards.append(body)
        return original_html(body, *args, **kwargs)

    monkeypatch.setattr(st, "html", capture_html)

    app = AppTest.from_file(str(APP_PATH))
    app.session_state["access_token"] = "test-token"
    app.session_state["current_user"] = {
        "username": "reader",
        "email": "reader@example.test",
    }
    app.session_state["main_navigation"] = "Home"
    app.run(timeout=30)

    assert not app.exception
    assert rendered_images == []
    assert len(fallback_cards) == 1
