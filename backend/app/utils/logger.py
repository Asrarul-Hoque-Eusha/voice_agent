"""Logger factory for the application.

Single entry point for obtaining loggers. Configures structured JSON output
in production and human-readable output in development, driven by LOG_LEVEL
and APP_ENV environment variables. Call get_logger(__name__) at module level.

Logs are always written to both stdout and a rotating file at
``backend/logs/app.log`` (configurable via LOG_FILE env var).
"""

import logging
import logging.handlers
import json
import os
import sys
from datetime import datetime, timezone

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_DEFAULT_LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "logs")
_DEFAULT_LOG_FILE = "app.log"
_MAX_BYTES = 10 * 1024 * 1024  # 10 MB per file
_BACKUP_COUNT = 5               # keep app.log + 5 rotated copies


class _JsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON for structured log ingestion."""

    # Fields that must never appear in logs (security compliance)
    _REDACTED_KEYS = frozenset({"password", "token", "api_key", "secret", "audio", "authorization"})

    def format(self, record: logging.LogRecord) -> str:
        payload: dict = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Merge structured extra fields, redacting sensitive keys
        for key, value in record.__dict__.items():
            if key in logging.LogRecord.__dict__:
                continue  # skip standard LogRecord attributes
            safe_key = key.lower()
            payload[key] = "[REDACTED]" if any(s in safe_key for s in self._REDACTED_KEYS) else value

        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str)


def _build_file_handler(app_env: str) -> logging.handlers.RotatingFileHandler:
    """Create a rotating file handler writing to logs/app.log."""
    log_dir = os.getenv("LOG_DIR", _DEFAULT_LOG_DIR)
    log_file = os.getenv("LOG_FILE", _DEFAULT_LOG_FILE)
    os.makedirs(log_dir, exist_ok=True)
    path = os.path.join(log_dir, log_file)

    handler = logging.handlers.RotatingFileHandler(
        path,
        maxBytes=_MAX_BYTES,
        backupCount=_BACKUP_COUNT,
        encoding="utf-8",
    )
    if app_env == "production":
        handler.setFormatter(_JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")
        )
    return handler


# Module-level flag so we only add the file handler once across all loggers.
_file_handler: logging.handlers.RotatingFileHandler | None = None


def get_logger(name: str) -> logging.Logger:
    """Returns a configured logger for the given module name.

    Args:
        name: Typically __name__ of the calling module.

    Returns:
        A Logger instance configured with the application-wide handler and level.

    Example:
        logger = get_logger(__name__)
        logger.info("Audio processed", extra={"duration_s": 3.2, "session_id": sid})
    """
    global _file_handler

    logger = logging.getLogger(name)

    if logger.handlers:
        # Already configured — return as-is to avoid duplicate handlers
        return logger

    app_env = os.getenv("APP_ENV", "development").lower()
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, log_level, logging.INFO)

    # --- stdout handler ---
    stream_handler = logging.StreamHandler(sys.stdout)
    if app_env == "production":
        stream_handler.setFormatter(_JsonFormatter())
    else:
        stream_handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")
        )

    # --- file handler (shared, created once) ---
    if _file_handler is None:
        _file_handler = _build_file_handler(app_env)
        _file_handler.setLevel(level)

    logger.addHandler(stream_handler)
    logger.addHandler(_file_handler)
    logger.setLevel(level)
    logger.propagate = False

    return logger
