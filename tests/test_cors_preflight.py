"""CORS preflight behaviour for browser frontends (Phase N1).

The Next.js frontend calls this API cross-origin with an Authorization
header. These tests assert the configured local-dev origins are allowed,
arbitrary origins are not, and normal (non-preflight) responses carry no
credentialed wildcard. Preflight requests are answered by middleware and
never reach a route, so no database access occurs.
"""

from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)

PREFLIGHT_HEADERS = {
    "Origin": "http://localhost:3000",
    "Access-Control-Request-Method": "POST",
    "Access-Control-Request-Headers": "authorization,content-type",
}


def test_cors_preflight_allows_configured_origin():
    response = client.options("/auth/login", headers=PREFLIGHT_HEADERS)
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "authorization" in response.headers["access-control-allow-headers"].lower()


def test_cors_preflight_rejects_unconfigured_origin():
    headers = dict(PREFLIGHT_HEADERS, Origin="https://evil.example.com")
    response = client.options("/auth/login", headers=headers)
    assert response.status_code == 400
    assert response.headers.get("access-control-allow-origin") != "https://evil.example.com"


def test_cors_simple_request_has_no_wildcard_or_credentials():
    response = client.get("/health", headers={"Origin": "http://127.0.0.1:3000"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:3000"
    assert response.headers.get("access-control-allow-credentials") is None
