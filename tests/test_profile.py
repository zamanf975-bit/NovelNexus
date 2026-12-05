def test_profile_retrieval_and_update(client, registered_user, auth_headers):
    missing = client.get("/profile/", headers=auth_headers)
    assert missing.status_code == 404

    updated = client.put(
        "/profile/",
        headers=auth_headers,
        json={
            "display_name": "Book Lover",
            "bio": "Enjoys thoughtful fantasy novels.",
            "preferred_language": "en",
        },
    )

    assert updated.status_code == 200
    assert updated.json()["user_id"] == registered_user["id"]
    assert updated.json()["display_name"] == "Book Lover"
    assert updated.json()["bio"] == "Enjoys thoughtful fantasy novels."

    retrieved = client.get("/profile/", headers=auth_headers)
    assert retrieved.status_code == 200
    assert retrieved.json()["display_name"] == "Book Lover"
    assert retrieved.json()["preferred_language"] == "en"


def test_profile_update_rejects_invalid_field_length(client, auth_headers):
    response = client.put(
        "/profile/",
        headers=auth_headers,
        json={"display_name": "x" * 101},
    )

    assert response.status_code == 422


def test_profile_preferences_store_genres_and_structured_reading_preferences(
    client, auth_headers
):
    saved = client.put(
        "/profile/",
        headers=auth_headers,
        json={
            "preferred_genres": ["Fantasy", "Progression Fantasy", " fantasy "],
            "reading_preferences": {
                "preferred_themes": ["found family", "second chances"],
                "preferred_tones": ["hopeful"],
                "pacing": "steady",
                "desired_length": "long series",
                "content_to_avoid": ["graphic violence"],
            },
        },
    )

    assert saved.status_code == 200
    assert saved.json()["preferred_genres"] == [
        "Fantasy",
        "Progression Fantasy",
    ]
    assert saved.json()["reading_preferences"]["preferred_themes"] == [
        "found family",
        "second chances",
    ]

    retrieved = client.get("/profile/", headers=auth_headers)
    assert retrieved.status_code == 200
    assert retrieved.json()["preferred_genres"] == saved.json()["preferred_genres"]
    assert retrieved.json()["reading_preferences"] == saved.json()["reading_preferences"]


def test_profile_preferences_are_private_per_user(client, auth_headers):
    saved = client.put(
        "/profile/",
        headers=auth_headers,
        json={"preferred_genres": ["Mystery"]},
    )
    assert saved.status_code == 200

    registration = client.post(
        "/auth/register",
        json={
            "username": "profile_reader_two",
            "email": "profile.reader.two@example.test",
            "password": "another-secure-password",
        },
    )
    assert registration.status_code == 201
    login = client.post(
        "/auth/login",
        json={
            "email": "profile.reader.two@example.test",
            "password": "another-secure-password",
        },
    )
    other_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    other_profile = client.put(
        "/profile/",
        headers=other_headers,
        json={"preferred_genres": ["Science Fiction"]},
    )
    assert other_profile.status_code == 200
    assert other_profile.json()["preferred_genres"] == ["Science Fiction"]

    owner_profile = client.get("/profile/", headers=auth_headers)
    assert owner_profile.json()["preferred_genres"] == ["Mystery"]
