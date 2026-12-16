"""Logging setup. Every log line gets the id of the request it belongs to."""
import sys
from contextvars import ContextVar

from loguru import logger

from app.settings import settings

# Set once per request by the middleware in main.py; read by every log line in that request.
request_id: ContextVar[str] = ContextVar("request_id", default="-")


def setup_logging() -> None:
    logger.remove()  # drop loguru's default handler so we control the format
    # diagnose=False: don't print variable values in tracebacks (they can contain passwords).
    logger.configure(patcher=lambda record: record["extra"].update(request_id=request_id.get()))
    if settings.log_json:
        # One JSON object per line: what production log tools (Datadog, Loki, CloudWatch) ingest.
        logger.add(sys.stdout, level=settings.log_level, serialize=True, diagnose=False)
    else:
        logger.add(sys.stdout, level=settings.log_level, diagnose=False, format=_text_format)


_TEXT = "<green>{time:HH:mm:ss.SSS}</green> | <level>{level: <5}</level> | <cyan>{extra[request_id]}</cyan> | {message}"


def _text_format(record) -> str:
    # A blank line after a request's last line (logged with end=True), so each request reads as one block.
    return _TEXT + ("\n\n" if record["extra"].get("end") else "\n") + "{exception}"
