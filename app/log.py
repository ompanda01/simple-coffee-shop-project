"""Logging setup. Every log line gets the id of the request it belongs to."""
import sys
from contextvars import ContextVar

from loguru import logger

from app.settings import settings


request_id: ContextVar[str] = ContextVar("request_id", default="-")


def setup_logging() -> None:
    logger.remove()  

    logger.configure(patcher=lambda record: record["extra"].update(request_id=request_id.get()))
    if settings.log_json:
        
        logger.add(sys.stdout, level=settings.log_level, serialize=True, diagnose=False)
    else:
        logger.add(sys.stdout, level=settings.log_level, diagnose=False, format=_text_format)


_TEXT = "<green>{time:HH:mm:ss.SSS}</green> | <level>{level: <5}</level> | <cyan>{extra[request_id]}</cyan> | {message}"


def _text_format(record) -> str:

    return _TEXT + ("\n\n" if record["extra"].get("end") else "\n") + "{exception}"
