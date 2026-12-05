"""Focused tests for widget-safe genre navigation (guest + authenticated).

These use Streamlit's AppTest to click a Home genre button and assert that
navigation state changes without raising StreamlitWidgetAlreadyInstantiatedError.
"""

import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"
if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))

from services import api_client  # noqa: E402

APP_PATH = FRONTEND_DIR / "app.py"


def _click_by_key(app, key):
    for element in app.button:
        if getattr(element, "key", None) == key:
            element.click()
            return True
    return False


def test_guest_genre_navigation(monkeypatch):
    monkeypatch.setattr(api_client, "get_books", lambda token=None, limit=50, **kwargs: [])

    app = AppTest.from_file(str(APP_PATH))
    app.session_state["main_navigation"] = "Home"
    app.run(timeout=30)
    assert not app.exception

    assert _click_by_key(app, "genre_Academy") is True
    app.run(timeout=30)

    assert not app.exception
    assert app.session_state["main_navigation"] == "Discover"
    assert app.session_state["discover_genre"] == "Academy"


def test_authenticated_genre_navigation(monkeypatch):
    monkeypatch.setattr(api_client, "get_books", lambda token=None, limit=50, **kwargs: [])

    app = AppTest.from_file(str(APP_PATH))
    app.session_state["access_token"] = "test-token"
    app.session_state["current_user"] = {
        "id": 1,
        "username": "reader",
        "email": "reader@example.test",
    }
    app.session_state["main_navigation"] = "Home"
    app.run(timeout=30)
    assert not app.exception

    assert _click_by_key(app, "genre_Progression Fantasy") is True
    app.run(timeout=30)

    assert not app.exception
    assert app.session_state["main_navigation"] == "Discover"
    assert app.session_state["discover_genre"] == "Progression Fantasy"


def test_genre_filter_reflects_selected_genre(monkeypatch):
    monkeypatch.setattr(
        api_client,
        "get_books",
        lambda token=None, limit=50, **kwargs: [
            {"id": 1, "title": "A", "author": "X", "source": "manual", "genres": ["Academy"]},
            {"id": 2, "title": "B", "author": "Y", "source": "manual", "genres": ["Fantasy"]},
        ],
    )

    app = AppTest.from_file(str(APP_PATH))
    app.session_state["access_token"] = "test-token"
    app.session_state["current_user"] = {
        "id": 1,
        "username": "reader",
        "email": "reader@example.test",
    }
    app.session_state["main_navigation"] = "Home"
    app.run(timeout=30)

    assert _click_by_key(app, "genre_Academy") is True
    app.run(timeout=30)

    assert not app.exception
    # The Discover genre filter selectbox should reflect the chosen genre.
    filter_values = [
        el.value for el in app.selectbox if getattr(el, "key", None) == "discover_genre_filter"
    ]
    assert filter_values == ["Academy"]
