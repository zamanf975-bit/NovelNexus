import pytest


def registration_payload(**overrides):
    payload = {
        "username": "story_reader",
        "email": "reader@example.test",
        "password": "a-secure-password",
    }
    payload.update(overrides)
    return payload


def test_user_registration_returns_public_fields(client):
    response = client.post("/auth/register", json=registration_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "story_reader"
    assert body["email"] == "reader@example.test"
    assert body["is_active"] is True
    assert "hashed_password" not in body
    assert "password" not in body


@pytest.mark.parametrize(
    ("first", "second", "expected_detail"),
    [
        (
            registration_payload(),
            registration_payload(email="another@example.test"),
            "Username already exists",
        ),
        (
            registration_payload(),
            registration_payload(username="another_reader"),
            "Email already registered",
        ),
    ],
)
def test_duplicate_registration_returns_conflict(
    client, first, second, expected_detail
):
    assert client.post("/auth/register", json=first).status_code == 201

    response = client.post("/auth/register", json=second)

    assert response.status_code == 409
    assert response.json()["detail"] == expected_detail


def test_successful_login_returns_jwt(client, registered_user):
    response = client.post(
        "/auth/login",
        json={
            "email": registered_user["email"],
            "password": registered_user["password"],
        },
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


@pytest.mark.parametrize(
    ("email", "password"),
    [
        ("reader@example.test", "incorrect-password"),
        ("missing@example.test", "correct-horse-battery"),
    ],
)
def test_invalid_login_credentials_are_rejected(client, registered_user, email, password):
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_jwt_authenticates_current_user(client, registered_user, auth_headers):
    response = client.get("/auth/me", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["id"] == registered_user["id"]
    assert response.json()["email"] == registered_user["email"]


@pytest.mark.parametrize("path", ["/auth/me", "/profile/"])
def test_protected_endpoints_reject_missing_credentials(client, path):
    response = client.get(path)

    # Starlette/FastAPI versions have used both 401 and 403 for a missing
    # HTTPBearer credential; either response must keep the route protected.
    assert response.status_code in {401, 403}


@pytest.mark.parametrize("path", ["/books/"])
def test_public_catalog_allows_missing_credentials(client, path):
    # Public, read-only catalog browsing must not require authentication.
    response = client.get(path)
    assert response.status_code == 200


def test_protected_endpoint_rejects_invalid_jwt(client):
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


# Rate limiting tests
def test_register_rate_limit_per_ip(client):
    """Test that registration is rate limited per IP (5 requests per 5 minutes)."""
    payload = registration_payload()

    # First 5 requests should succeed
    for i in range(5):
        response = client.post("/auth/register", json=payload)
        assert response.status_code in {201, 409}  # 201 first time, 409 for duplicates

    # 6th request should be rate limited
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 429
    assert "Rate limit exceeded" in response.json()["detail"]
    assert "Retry-After" in response.headers
    assert "X-RateLimit-Limit" in response.headers
    assert "X-RateLimit-Remaining" in response.headers
    assert "X-RateLimit-Reset" in response.headers


def test_login_rate_limit_per_ip(client, registered_user):
    """Test that login is rate limited per IP (10 requests per 5 minutes)."""
    payload = {
        "email": registered_user["email"],
        "password": registered_user["password"],
    }

    # First 10 requests should succeed (or fail with 401 if wrong password)
    for i in range(10):
        response = client.post("/auth/login", json=payload)
        assert response.status_code in {200, 401}

    # 11th request should be rate limited
    response = client.post("/auth/login", json=payload)
    assert response.status_code == 429
    assert "Rate limit exceeded" in response.json()["detail"]
    assert "Retry-After" in response.headers


def test_login_rate_limit_separate_from_register(client, registered_user):
    """Test that login and register have separate rate limit buckets."""
    # Exhaust register limit
    for i in range(5):
        client.post("/auth/register", json=registration_payload(username=f"user{i}", email=f"user{i}@test.com"))

    # Login should still work (separate bucket)
    payload = {
        "email": registered_user["email"],
        "password": registered_user["password"],
    }
    response = client.post("/auth/login", json=payload)
    assert response.status_code == 200


def test_rate_limit_headers_on_successful_requests(client, registered_user):
    """Test that rate limit headers are present on successful responses."""
    # Register
    response = client.post("/auth/register", json=registration_payload(username="newuser", email="new@test.com"))
    assert response.status_code == 201
    assert "X-RateLimit-Limit" in response.headers
    assert "X-RateLimit-Remaining" in response.headers
    assert "X-RateLimit-Reset" in response.headers

    # Login
    payload = {"email": registered_user["email"], "password": registered_user["password"]}
    response = client.post("/auth/login", json=payload)
    assert response.status_code == 200
    assert "X-RateLimit-Limit" in response.headers
    assert "X-RateLimit-Remaining" in response.headers
    assert "X-RateLimit-Reset" in response.headers
