from sqlalchemy.orm import sessionmaker

from database.models import Genre, Tag, Theme


def test_create_book_with_normalized_metadata_and_serialized_response(
    client, auth_headers, test_engine
):
    response = client.post(
        "/books/",
        headers=auth_headers,
        json={
            "title": "Structured Catalog Entry",
            "source": "manual",
            "genres": ["Fantasy", " fantasy ", "LitRPG"],
            "themes": ["Found Family", "found  family", "Survival"],
            "tags": ["Progression", " progression "],
            "tone": " Hopeful ",
            "pacing": "Fast",
            "length_category": "Epic",
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["genres"] == ["Fantasy", "LitRPG"]
    assert payload["themes"] == ["Found Family", "Survival"]
    assert payload["tags"] == ["Progression"]
    assert payload["tone"] == "Hopeful"
    assert payload["pacing"] == "Fast"
    assert payload["length_category"] == "Epic"
    assert client.get(
        f"/books/{payload['id']}", headers=auth_headers
    ).json()["themes"] == ["Found Family", "Survival"]

    second = client.post(
        "/books/",
        headers=auth_headers,
        json={
            "title": "Another Structured Entry",
            "source": "manual",
            "genres": ["FANTASY"],
            "themes": ["found-family"],
            "tags": ["PROGRESSION"],
        },
    )
    assert second.status_code == 201
    assert second.json()["genres"] == ["Fantasy"]
    assert second.json()["themes"] == ["Found Family"]
    assert second.json()["tags"] == ["Progression"]

    TestingSessionLocal = sessionmaker(bind=test_engine)
    with TestingSessionLocal() as db:
        assert db.query(Genre).filter(Genre.slug == "fantasy").count() == 1
        assert db.query(Theme).filter(Theme.slug == "found-family").count() == 1
        assert db.query(Tag).filter(Tag.slug == "progression").count() == 1


def test_book_metadata_can_be_updated_and_cleared(client, auth_headers):
    created = client.post(
        "/books/",
        headers=auth_headers,
        json={
            "title": "Metadata Update Target",
            "source": "manual",
            "genres": ["Fantasy"],
            "themes": ["Friendship"],
            "tags": ["Slow Burn"],
            "tone": "Hopeful",
            "pacing": "Moderate",
            "length_category": "Long",
        },
    )
    book_id = created.json()["id"]

    partial = client.patch(
        f"/books/{book_id}", headers=auth_headers, json={"pacing": "Fast"}
    )
    assert partial.status_code == 200
    assert partial.json()["pacing"] == "Fast"
    assert partial.json()["genres"] == ["Fantasy"]

    cleared = client.patch(
        f"/books/{book_id}",
        headers=auth_headers,
        json={
            "genres": [],
            "themes": [],
            "tags": [],
            "tone": None,
            "pacing": None,
            "length_category": None,
        },
    )
    assert cleared.status_code == 200
    assert cleared.json()["genres"] == []
    assert cleared.json()["themes"] == []
    assert cleared.json()["tags"] == []
    assert cleared.json()["tone"] is None
    assert cleared.json()["pacing"] is None
    assert cleared.json()["length_category"] is None

    assert client.patch("/books/99999", headers=auth_headers, json={}).status_code == 404


def test_old_book_requests_and_empty_metadata_remain_compatible(client, auth_headers):
    response = client.post(
        "/books/",
        headers=auth_headers,
        json={"title": "Legacy Client Book", "source": "manual"},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["genres"] == []
    assert payload["themes"] == []
    assert payload["tags"] == []
    assert payload["tone"] is None
    assert payload["pacing"] is None
    assert payload["length_category"] is None
    assert client.get(f"/books/{payload['id']}", headers=auth_headers).json() == payload


def test_metadata_validation_rejects_invalid_values(client, auth_headers):
    invalid_payloads = [
        {"genres": [" "]},
        {"genres": ["x" * 81]},
        {"themes": ["x" * 81]},
        {"tags": ["x" * 81]},
        {"tone": "x" * 61},
        {"pacing": "Very Fast"},
        {"length_category": "Massive"},
    ]
    for index, metadata in enumerate(invalid_payloads):
        response = client.post(
            "/books/",
            headers=auth_headers,
            json={"title": f"Invalid Metadata {index}", "source": "manual", **metadata},
        )
        assert response.status_code == 422


def test_royal_road_import_leaves_unavailable_structured_metadata_empty(
    client, auth_headers, monkeypatch
):
    from backend.api import books as books_api

    monkeypatch.setattr(
        books_api,
        "fetch_royalroad_metadata",
        lambda url: {
            "title": "Imported Without Guessed Metadata",
            "author": "Import Author",
            "description": "An imported description without reliable genre labels.",
            "cover_url": None,
            "source": "royalroad",
            "external_id": "metadata-test-9001",
            "status": "Want to Read",
        },
    )

    response = client.post(
        "/books/import/royalroad",
        headers=auth_headers,
        json={"url": "https://www.royalroad.com/fiction/9001/test"},
    )

    assert response.status_code == 201
    assert response.json()["genres"] == []
    assert response.json()["themes"] == []
    assert response.json()["tags"] == []
    assert response.json()["tone"] is None
