"""Global exception handlers for the FastAPI application.

Every unhandled exception that escapes a route handler is caught here
and converted to a standardised error envelope. Stack traces are logged
server-side but never exposed to clients.
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.models.error_codes import ErrorCode
from app.utils.logger import get_logger
from app.utils.response import error_response

logger = get_logger(__name__)


async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "Unhandled exception",
        extra={"path": request.url.path, "method": request.method},
        exc_info=True,
    )
    return error_response(ErrorCode.INTERNAL_ERROR, "An unexpected error occurred.", 500)


async def _validation_exception_handler(request: Request, exc: ValidationError) -> JSONResponse:
    logger.warning(
        "Request validation failed",
        extra={"path": request.url.path, "errors": exc.error_count()},
    )
    return error_response(ErrorCode.INVALID_PAYLOAD, "Request payload validation failed.", 422)


def register_exception_handlers(app: FastAPI) -> None:
    """Attach all global exception handlers to ``app``.

    Args:
        app: The FastAPI application instance.
    """
    app.add_exception_handler(Exception, _unhandled_exception_handler)
    app.add_exception_handler(ValidationError, _validation_exception_handler)
