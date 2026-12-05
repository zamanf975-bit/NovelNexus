def book_payload(**overrides):
    payload = {
        "title": "The Glass Archive",
        "author": "A. Reader",
        "description": "A mystery among forgotten books.",
        "source": "manual",
        "external_id": None,
        "cover_url": None,
        "status": "Want to Read",
    }
    payload.update(overrides)
    return payload


def test_book_creation_listing_and_retrieval(client, auth_headers):
    cover_url = "https://covers.example.test/the-glass-archive.webp"
    first = client.post(
        "/books/",
        headers=auth_headers,
        json=book_payload(cover_url=cover_url),
    )
    second = client.post(
        "/books/",
        headers=auth_headers,
        json=book_payload(title="The Copper Garden"),
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["title"] == "The Glass Archive"
    assert first.json()["cover_url"] == cover_url

    listing = client.get("/books/", headers=auth_headers)
    assert listing.status_code == 200
    assert [book["id"] for book in listing.json()] == [
        second.json()["id"],
        first.json()["id"],
    ]
    assert listing.json()[1]["cover_url"] == cover_url

    retrieved = client.get(
        f"/books/{first.json()['id']}", headers=auth_headers
    )
    assert retrieved.status_code == 200
    assert retrieved.json()["description"] == "A mystery among forgotten books."
    assert retrieved.json()["cover_url"] == cover_url


def test_duplicate_book_returns_conflict(client, auth_headers):
    original = client.post(
        "/books/", headers=auth_headers, json=book_payload()
    )
    duplicate = client.post(
        "/books/",
        headers=auth_headers,
        json=book_payload(title=" the glass archive "),
    )

    assert original.status_code == 201
    assert duplicate.status_code == 409


def test_invalid_book_payload_returns_validation_error(client, auth_headers):
    response = client.post(
        "/books/",
        headers=auth_headers,
        json=book_payload(title=""),
    )

    assert response.status_code == 422


def test_retrieving_missing_book_returns_not_found(client, auth_headers):
    response = client.get("/books/999999", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Book not found"
