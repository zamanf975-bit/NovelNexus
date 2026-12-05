import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.core.http_logging import install_request_logging
from backend.core.logging_config import (
    DEFAULT_BACKUP_COUNT,
    DEFAULT_MAX_BYTES,
    configure_logging,
    redact_sensitive_text,
)
from backend.core.database import engine

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"
if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))

from services import api_client


@pytest.fixture
def isolated_logs(tmp_path):
    configure_logging(tmp_path)
    yield tmp_path
    configure_logging()


def managed_handlers():
    return [
        handler
        for handler in logging.getLogger().handlers
        if getattr(handler, "_novelnexus_managed_handler", False)
    ]


def test_logging_configuration_has_console_and_rotating_file(isolated_logs):
    handlers = managed_handlers()

    assert len(handlers) == 2
    assert any(
        isinstance(handler, logging.StreamHandler)
        and not isinstance(handler, RotatingFileHandler)
        for handler in handlers
    )
    file_handlers = [
        handler for handler in handlers
        if isinstance(handler, RotatingFileHandler)
    ]
    assert len(file_handlers) == 1
    assert Path(file_handlers[0].baseFilename) == (
        isolated_logs / "novelnexus.log"
    ).resolve()
    assert file_handlers[0].maxBytes == DEFAULT_MAX_BYTES
    assert file_handlers[0].backupCount == DEFAULT_BACKUP_COUNT
    assert "%(asctime)s" in file_handlers[0].formatter._fmt
    assert "%(levelname)s" in file_handlers[0].formatter._fmt
    assert "%(name)s" in file_handlers[0].formatter._fmt
    assert engine.hide_parameters is True


def test_sensitive_data_redaction_covers_credentials_and_personal_data():
    value = (
        "password=hidden authorization=Bearer bearer-secret "
        "access_token=token-value reader@example.test "
        "mysql+pymysql://dbuser:dbpassword@dbhost/db "
        "Access denied for user 'dbuser'@'localhost'"
    )
    redacted = redact_sensitive_text(value)

    for secret in (
        "hidden",
        "bearer-secret",
        "token-value",
        "reader@example.test",
        "dbuser",
        "dbpassword",
    ):
        assert secret not in redacted


def test_file_logging_and_rotation(isolated_logs, caplog):
    configure_logging(isolated_logs, max_bytes=180, backup_count=2)
    caplog.set_level(logging.INFO)
    logger = logging.getLogger("novelnexus.test.file")

    for index in range(8):
        logger.info("event=%s payload=%s", index, "x" * 75)

    for handler in managed_handlers():
        handler.flush()

    assert (isolated_logs / "novelnexus.log").is_file()
    assert (isolated_logs / "novelnexus.log.1").is_file()
    assert (isolated_logs / "novelnexus.log.2").is_file()
    logged_files = [
        isolated_logs / "novelnexus.log",
        isolated_logs / "novelnexus.log.1",
        isolated_logs / "novelnexus.log.2",
    ]
    assert any(
        "INFO [novelnexus.test.file]" in path.read_text(encoding="utf-8")
        for path in logged_files
        if path.exists()
    )


def test_reconfiguration_does_not_duplicate_handlers(isolated_logs):
    configure_logging(isolated_logs)
    first_handlers = managed_handlers()

    configure_logging(isolated_logs)
    second_handlers = managed_handlers()

    assert len(second_handlers) == 2
    assert {id(handler) for handler in second_handlers} == {
        id(handler) for handler in first_handlers
    }
    assert logging.getLogger("uvicorn.access").disabled


def test_api_request_logs_endpoint_and_status_without_secrets(
    isolated_logs, monkeypatch, caplog
):
    class ErrorResponse:
        ok = False
        status_code = 503
        text = "Internal Server Error"
        content = text.encode()

        @staticmethod
        def json():
            raise ValueError("not JSON")

    monkeypatch.setattr(
        api_client.requests,
        "request",
        lambda *args, **kwargs: ErrorResponse(),
    )
    caplog.set_level(logging.INFO)

    with pytest.raises(api_client.APIError):
        api_client.request(
            "GET",
            "/books/123?email=reader@example.test",
            token="eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.abc123456789",
        )

    assert "method=GET" in caplog.text
    assert "endpoint=/books/{id}" in caplog.text
    assert "status=503" in caplog.text
    assert "reader@example.test" not in caplog.text
    assert "abc123456789" not in caplog.text
    assert "[REDACTED_EMAIL]" not in caplog.text


def test_api_connection_failure_logs_without_exception_secrets(
    isolated_logs, monkeypatch, caplog
):
    def fail_request(method, url, **kwargs):
        raise api_client.requests.ConnectionError(
            "Bearer test-secret-token password=hidden"
        )

    monkeypatch.setattr(api_client.requests, "request", fail_request)
    caplog.set_level(logging.INFO)

    with pytest.raises(api_client.APIError):
        api_client.request("GET", "/books/", token="test-secret-token")

    assert "API connection failure" in caplog.text
    assert "error_type=ConnectionError" in caplog.text
    assert "test-secret-token" not in caplog.text
    assert "hidden" not in caplog.text


def test_royalroad_import_failure_includes_safe_operation_context(
    isolated_logs, monkeypatch, caplog
):
    class ImportErrorResponse:
        ok = False
        status_code = 502
        text = "Could not retrieve metadata."
        content = text.encode()

        @staticmethod
        def json():
            return {"detail": "Could not retrieve metadata."}

    monkeypatch.setattr(
        api_client.requests,
        "request",
        lambda *args, **kwargs: ImportErrorResponse(),
    )
    caplog.set_level(logging.INFO)

    with pytest.raises(api_client.APIError):
        api_client.request(
            "POST",
            "/books/import/royalroad",
            token="an-auth-token-that-must-not-be-logged",
            json={"url": "https://www.royalroad.com/fiction/private-path"},
        )

    assert "endpoint=/books/import/royalroad" in caplog.text
    assert "status=502" in caplog.text
    assert "operation=royalroad_import" in caplog.text
    assert "an-auth-token-that-must-not-be-logged" not in caplog.text
    assert "private-path" not in caplog.text


def test_http_request_and_unexpected_exception_logging(
    isolated_logs, caplog
):
    app = FastAPI()
    install_request_logging(app)

    @app.get("/health/{probe_id}")
    def healthy(probe_id: int):
        return {"status": "ok"}

    @app.get("/failure")
    def fail():
        raise RuntimeError(
            "unexpected password=do-not-log reader@example.test"
        )

    caplog.set_level(logging.INFO)
    with TestClient(app, raise_server_exceptions=False) as client:
        ok = client.get("/health/12")
        failure = client.get("/failure")

    assert ok.status_code == 200
    assert failure.status_code == 500
    assert "HTTP request completed method=GET endpoint=/health/{probe_id} status=200" in caplog.text
    assert "Unhandled HTTP request method=GET endpoint=/failure status=500" in caplog.text
    assert "Traceback (most recent call last)" in caplog.text
    assert "do-not-log" not in caplog.text
    assert "reader@example.test" not in caplog.text
