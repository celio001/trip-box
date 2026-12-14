"""JSON logger with ECS field names."""

import json
import logging
import sys
from collections.abc import Mapping
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any, NoReturn

APP_LOGGER = "app"
LEVEL_NAMES = {"WARNING": "WARN", "CRITICAL": "FATAL"}

_logger = logging.getLogger(APP_LOGGER)
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)


class ECSFormatter(logging.Formatter):
    def __init__(self, service_name: str, service_version: str, environment: str):
        super().__init__()
        self._service = {
            "service.name": service_name,
            "service.version": service_version,
            "labels": {"environment": environment},
        }

    def format(self, record: logging.LogRecord) -> str:
        timestamp = datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds")
        entry = {
            "@timestamp": timestamp.replace("+00:00", "Z"),
            "log.level": LEVEL_NAMES.get(record.levelname, record.levelname),
            "message": record.getMessage(),
            **self._service,
        }
        if request_id := request_id_var.get():
            entry["http.request.id"] = request_id
        entry.update(getattr(record, "fields", {}))
        if record.name != APP_LOGGER:
            entry["log.logger"] = record.name
        # only set by libraries, e.g. uvicorn on an unhandled exception
        if record.exc_info:
            entry["error.type"] = record.exc_info[0].__name__
            entry["error.message"] = str(record.exc_info[1])
            entry["error.stack_trace"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str, ensure_ascii=False)


class Logger:
    """Immutable: every with_* returns a new logger carrying the extra fields."""

    def __init__(self, fields: Mapping[str, Any] | None = None):
        self._fields = dict(fields or {})

    def with_field(self, key: str, value: Any) -> "Logger":
        return Logger({**self._fields, key: value})

    def with_request_id(self, request_id: str) -> "Logger":
        return self.with_field("http.request.id", request_id)

    def with_http_request(self, method: str, path: str, client_ip: str) -> "Logger":
        return Logger(
            {
                **self._fields,
                "http.request.method": method,
                "url.path": path,
                "client.ip": client_ip,
            }
        )

    def with_error(
        self, error: BaseException, error_type: str = "", error_code: str = ""
    ) -> "Logger":
        fields = {
            **self._fields,
            "error.type": error_type or type(error).__name__,
            "error.message": str(error),
        }
        if error_code:
            fields["error.code"] = error_code
        return Logger(fields)

    def with_event(self, action: str, outcome: str = "") -> "Logger":
        logger = self.with_field("event.action", action)
        return logger.with_field("event.outcome", outcome) if outcome else logger

    def debug(self, message: str) -> None:
        self._log(logging.DEBUG, message)

    def info(self, message: str) -> None:
        self._log(logging.INFO, message)

    def warn(self, message: str) -> None:
        self._log(logging.WARNING, message)

    def error(self, message: str) -> None:
        self._log(logging.ERROR, message)

    def fatal(self, message: str) -> NoReturn:
        self._log(logging.CRITICAL, message)
        sys.exit(1)

    def _log(self, level: int, message: str) -> None:
        _logger.log(level, message, extra={"fields": self._fields})


log = Logger()


def init_logger(
    service_name: str, service_version: str, environment: str, *, log_sql: bool = False
) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(ECSFormatter(service_name, service_version, environment))

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)
    _logger.setLevel(logging.INFO if environment in ("production", "staging") else logging.DEBUG)

    # the uvicorn CLI installs its own plain text handlers before importing the app
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers = []
        uvicorn_logger.propagate = True

    logging.getLogger("sqlalchemy.engine").setLevel(logging.INFO if log_sql else logging.WARNING)


def sanitize_for_log(value: str) -> str:
    return value.replace("\r", " ").replace("\n", " ")
