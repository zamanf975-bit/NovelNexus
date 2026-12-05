"""Public guest catalog browsing tests.

Guests may read the catalog (list/search/genre/details) but must not reach
private data or perform write operations.
"""


def _make_book(client, auth_headers, **overrides):
    payload = {
        "title": "The Glass Archive",
        "author": "A. Reader",
        "description": "A mystery among forgotten books.",
        "source": "manual",
        "genres": ["Academy"],
        "status": "Want to Read",
    }
    payload.update(overrides)
    response = client.post("/books/", headers=auth_headers, json=payload)
    assert response.status_code == 201
    return response.json()


def test_guest_can_list_public_books(client, auth_headers):
    _make_book(client, auth_headers, title="Book One")
    _make_book(client, auth_headers, title="Book Two")

    response = client.get("/books/")
    assert response.status_code == 200
    titles = [book["title"] for book in response.json()]
    assert "Book One" in titles and "Book Two" in titles
    # No personal status is exposed to guests.
    assert all(book["status"] is None for book in response.json())


def test_guest_can_search_books(client, auth_headers):
    _make_book(client, auth_headers, title="Time Loop Academy", author="Zed")
    _make_book(client, auth_headers, title="Unrelated Story", author="Amy")

    response = client.get("/books/", params={"q": "time loop"})
    assert response.status_code == 200
    titles = [book["title"] for book in response.json()]
    assert titles == ["Time Loop Academy"]


def test_guest_can_filter_by_genre(client, auth_headers):
    _make_book(client, auth_headers, title="Academy Book", genres=["Academy"])
    _make_book(client, auth_headers, title="Epic Book", genres=["Epic Fantasy"])

    response = client.get("/books/", params={"genre": "Academy"})
    assert response.status_code == 200
    titles = [book["title"] for book in response.json()]
    assert titles == ["Academy Book"]


def test_guest_can_view_public_book_details(client, auth_headers):
    book = _make_book(client, auth_headers, title="Detail Book")

    response = client.get(f"/books/{book['id']}")
    assert response.status_code == 200
    assert response.json()["title"] == "Detail Book"
    assert response.json()["status"] is None


def test_guest_cannot_access_private_endpoints(client):
    assert client.get("/library/").status_code in {401, 403}
    assert client.get("/profile/").status_code in {401, 403}
    assert client.get("/recommendations/").status_code in {401, 403}


def test_guest_cannot_create_update_or_delete_books(client):
    payload = {
        "title": "Sneaky Guest Book",
        "author": "Nobody",
        "source": "manual",
    }
    assert client.post("/books/", json=payload).status_code in {401, 403}

    # No book exists to modify, but writes must still be rejected as guests.
    assert client.patch("/books/1", json={"tone": "Dark"}).status_code in {401, 403}
    # There is no public delete route; guests must not be able to delete.
    assert client.delete("/books/1").status_code in {401, 403, 405}


def test_authenticated_catalog_browsing_still_works(client, auth_headers):
    book = _make_book(client, auth_headers, title="Auth Visible")

    listing = client.get("/books/", headers=auth_headers)
    assert listing.status_code == 200
    assert any(item["id"] == book["id"] for item in listing.json())

    detail = client.get(f"/books/{book['id']}", headers=auth_headers)
    assert detail.status_code == 200
    # The authenticated caller sees their own personal status.
    assert detail.json()["status"] == "Want to Read"