"""Central logging setup for NovelNexus application processes."""

import logging
import os
import re
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path
from threading import RLock


DEFAULT_MAX_BYTES = 5 * 1024 * 1024
DEFAULT_BACKUP_COUNT = 5
_MANAGED_ATTRIBUTE = "_novelnexus_managed_handler"
_CONFIG_ATTRIBUTE = "_novelnexus_logging_config"
_CONFIG_LOCK = RLock()

_SENSITIVE_VALUE = re.compile(
    r"(?i)(\b(?:password|passwd|pwd|secret|jwt_secret_key|access_token|"
    r"refresh_token|token|authorization|api_key)\b\s*[:=]\s*)"
    r"(?:(?:Bearer|Basic)\s+)?(?:\"[^\"]*\"|'[^']*'|[^\s,;&]+)"
)
_BEARER_VALUE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
_JWT_VALUE = re.compile(
    r"\b[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"
)
_EMAIL_VALUE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
_URL_CREDENTIALS = re.compile(
    r"([a-z][a-z0-9+.-]*://)[^/@\s:]+:[^/@\s]+@", re.I
)
_DATABASE_USER = re.compile(r"(?i)(access denied for user\s+)[^@\s]+")


def redact_sensitive_text(value: str) -> str:
    """Remove common credentials and email addresses from emitted log text."""
    value = _URL_CREDENTIALS.sub(r"\1[REDACTED]@", value)
    value = _DATABASE_USER.sub(r"\1[REDACTED]", value)
    value = _SENSITIVE_VALUE.sub(r"\1[REDACTED]", value)
    value = _BEARER_VALUE.sub("Bearer [REDACTED]", value)
    value = _JWT_VALUE.sub("[REDACTED_JWT]", value)
    return _EMAIL_VALUE.sub("[REDACTED_EMAIL]", value)


class SensitiveDataFilter(logging.Filter):
    """Sanitize messages and exception text before any handler sees them."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact_sensitive_text(record.getMessage())
        record.args = ()

        if record.exc_info and not record.exc_text:
            record.exc_text = redact_sensitive_text(
                "".join(traceback.format_exception(*record.exc_info))
            )
        return True


class SensitiveDataFormatter(logging.Formatter):
    def formatException(self, exc_info) -> str:  # noqa: N802 - logging API name
        return redact_sensitive_text(super().formatException(exc_info))


def get_logger(name: str) -> logging.Logger:
    """Get an application logger with redaction before propagation."""
    logger = logging.getLogger(name)
    if not any(isinstance(item, SensitiveDataFilter) for item in logger.filters):
        logger.addFilter(SensitiveDataFilter())
    return logger


def _default_log_directory() -> Path:
    configured_directory = os.getenv("NOVELNEXUS_LOG_DIR")
    if configured_directory:
        return Path(configured_directory)
    return Path(__file__).resolve().parents[2] / "logs"


def configure_logging(
    log_dir: str | Path | None = None,
    *,
    level: int = logging.INFO,
    max_bytes: int = DEFAULT_MAX_BYTES,
    backup_count: int = DEFAULT_BACKUP_COUNT,
) -> Path:
    """Configure console and rotating file logs once per process.

    Repeated calls with the same options are idempotent. Reconfiguration only
    replaces handlers installed by this module, leaving unrelated handlers
    intact.
    """
    directory = Path(log_dir) if log_dir is not None else _default_log_directory()
    directory = directory.expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=True)
    configuration = (str(directory), level, max_bytes, backup_count)
    root_logger = logging.getLogger()

    with _CONFIG_LOCK:
        managed = [
            handler
            for handler in root_logger.handlers
            if getattr(handler, _MANAGED_ATTRIBUTE, False)
        ]
        if (
            getattr(root_logger, _CONFIG_ATTRIBUTE, None) == configuration
            and len(managed) == 2
        ):
            return directory

        for handler in managed:
            root_logger.removeHandler(handler)
            handler.close()

        formatter = SensitiveDataFormatter(
            "%(asctime)s %(levelname)s [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        redactor = SensitiveDataFilter()
        console_handler = logging.StreamHandler()
        file_handler = RotatingFileHandler(
            directory / "novelnexus.log",
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8",
        )

        for handler in (console_handler, file_handler):
            setattr(handler, _MANAGED_ATTRIBUTE, True)
            handler.setLevel(level)
            handler.setFormatter(formatter)
            handler.addFilter(redactor)
            root_logger.addHandler(handler)

        root_logger.setLevel(level)
        setattr(root_logger, _CONFIG_ATTRIBUTE, configuration)

        for name in ("uvicorn", "uvicorn.error"):
            server_logger = get_logger(name)
            for handler in list(server_logger.handlers):
                server_logger.removeHandler(handler)
                handler.close()
            server_logger.propagate = True
            server_logger.disabled = False

        # Request middleware emits the sanitized access record. Disabling
        # Uvicorn's default access logger avoids a second, differently
        # formatted entry for each request.
        logging.getLogger("uvicorn.access").disabled = True

    return directory
