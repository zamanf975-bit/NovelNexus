from sqlalchemy.orm import sessionmaker

from database.models import Book


def create_second_user(client):
    registration = client.post(
        "/auth/register",
        json={
            "username": "reader_two",
            "email": "reader.two@example.test",
            "password": "another-secure-password",
        },
    )
    assert registration.status_code == 201
    login = client.post(
        "/auth/login",
        json={
            "email": "reader.two@example.test",
            "password": "another-secure-password",
        },
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_shared_book_has_independent_user_status_and_ratings(
    client, auth_headers
):
    created = client.post(
        "/books/",
        headers=auth_headers,
        json={
            "title": "The Shared Chronicle",
            "author": "A. Reader",
            "source": "manual",
            "status": "Reading",
        },
    )
    assert created.status_code == 201
    book_id = created.json()["id"]

    first_update = client.patch(
        f"/library/{book_id}",
        headers=auth_headers,
        json={"rating": 3, "chapters_read": 12},
    )
    assert first_update.status_code == 200

    second_headers = create_second_user(client)
    second_add = client.post(
        f"/library/{book_id}",
        headers=second_headers,
        json={"status": "Completed", "rating": 5, "chapters_read": 40},
    )
    assert second_add.status_code == 201

    first_entry = client.get(f"/library/{book_id}", headers=auth_headers)
    second_entry = client.get(f"/library/{book_id}", headers=second_headers)
    assert first_entry.json()["status"] == "Reading"
    assert first_entry.json()["rating"] == 3
    assert second_entry.json()["status"] == "Completed"
    assert second_entry.json()["rating"] == 5

    first_catalog_view = client.get(
        f"/books/{book_id}", headers=auth_headers
    )
    second_catalog_view = client.get(
        f"/books/{book_id}", headers=second_headers
    )
    assert first_catalog_view.json()["status"] == "Reading"
    assert second_catalog_view.json()["status"] == "Completed"
    assert [book["id"] for book in client.get(
        "/books/", headers=second_headers
    ).json()] == [book_id]

    first_library = client.get("/library/", headers=auth_headers)
    second_library = client.get("/library/", headers=second_headers)
    assert [entry["book_id"] for entry in first_library.json()] == [book_id]
    assert [entry["book_id"] for entry in second_library.json()] == [book_id]


def test_add_existing_catalog_book_and_remove_library_entry(
    client, auth_headers
):
    created = client.post(
        "/books/",
        headers=auth_headers,
        json={"title": "The Kept Book", "source": "manual"},
    )
    assert created.status_code == 201
    book_id = created.json()["id"]

    added = client.post(f"/library/{book_id}", headers=auth_headers, json={})
    assert added.status_code == 201
    duplicate = client.post(
        f"/library/{book_id}", headers=auth_headers, json={}
    )
    assert duplicate.status_code == 409
    catalog = client.get("/books/", headers=auth_headers)
    assert len(catalog.json()) == 1
    assert catalog.json()[0]["id"] == book_id

    updated = client.patch(
        f"/library/{book_id}",
        headers=auth_headers,
        json={
            "status": "On Hold",
            "rating": 4,
            "chapters_read": 7,
            "personal_notes": "Resume after the next release.",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "On Hold"
    assert updated.json()["rating"] == 4
    assert updated.json()["chapters_read"] == 7
    assert updated.json()["personal_notes"] == "Resume after the next release."

    removed = client.delete(f"/library/{book_id}", headers=auth_headers)
    assert removed.status_code == 204
    assert client.get(f"/library/{book_id}", headers=auth_headers).status_code == 404
    assert client.get(f"/books/{book_id}", headers=auth_headers).status_code == 200


def test_legacy_currently_reading_input_maps_to_supported_status(client, auth_headers):
    response = client.post(
        "/books/",
        headers=auth_headers,
        json={
            "title": "Legacy Client Status",
            "source": "manual",
            "status": "Currently Reading",
        },
    )

    assert response.status_code == 201
    assert response.json()["status"] == "Reading"


def test_legacy_catalog_status_is_not_exposed_as_personal_status(
    client, auth_headers, test_engine
):
    created = client.post(
        "/books/",
        headers=auth_headers,
        json={"title": "Legacy Status Book", "source": "manual"},
    )
    book_id = created.json()["id"]

    TestingSessionLocal = sessionmaker(bind=test_engine)
    with TestingSessionLocal() as db:
        book = db.get(Book, book_id)
        book.legacy_status = "Completed"
        db.commit()

    other_headers = create_second_user(client)
    owner_view = client.get(f"/books/{book_id}", headers=auth_headers)
    other_view = client.get(f"/books/{book_id}", headers=other_headers)

    assert owner_view.json()["status"] is None
    assert other_view.json()["status"] is None


def test_library_crud_and_user_isolation(client, auth_headers):
    created = client.post(
        "/books/",
        headers=auth_headers,
        json={"title": "Private Reading Notes", "source": "manual"},
    )
    book_id = created.json()["id"]
    second_headers = create_second_user(client)

    assert client.post(
        f"/library/{book_id}", headers=auth_headers, json={}
    ).status_code == 201

    for method, payload in (
        ("get", None),
        ("patch", {"status": "Dropped", "rating": 1}),
        ("delete", None),
    ):
        response = getattr(client, method)(
            f"/library/{book_id}",
            headers=second_headers,
            **({"json": payload} if payload is not None else {}),
        )
        assert response.status_code == 404

    owner_entry = client.get(f"/library/{book_id}", headers=auth_headers)
    assert owner_entry.status_code == 200
    assert owner_entry.json()["status"] == "Want to Read"


def test_library_rejects_invalid_status_rating_and_progress(client, auth_headers):
    created = client.post(
        "/books/",
        headers=auth_headers,
        json={"title": "Validation Test Book", "source": "manual"},
    )
    book_id = created.json()["id"]
    assert client.post(
        f"/library/{book_id}", headers=auth_headers, json={}
    ).status_code == 201

    for payload in (
        {"status": "Currently Reading"},
        {"rating": 0},
        {"rating": 6},
        {"chapters_read": -1},
        {"status": None},
    ):
        response = client.patch(
            f"/library/{book_id}", headers=auth_headers, json=payload
        )
        assert response.status_code == 422
