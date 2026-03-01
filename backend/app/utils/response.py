"""Standardised API response helpers.

All route handlers must use these helpers to build responses. This enforces a
consistent envelope shape across every endpoint and prevents accidental data
leakage by requiring explicit payload construction.

Envelope shape:
    Success:  {"success": true,  "data": <payload>,  "error": null}
    Failure:  {"success": false, "data": null,        "error": {"code": "...", "message": "..."}}
"""

from __future__ import annotations

from typing import Any

from fastapi import status
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class _ErrorDetail(BaseModel):
    code: str
    message: str


class _Envelope(BaseModel):
    success: bool
    data: Any
    error: _ErrorDetail | None


def success_response(
    data: Any,
    status_code: int = status.HTTP_200_OK,
) -> JSONResponse:
    """Wraps a successful payload in the standard envelope.

    Args:
        data: Serialisable payload. Must be a Pydantic model, dict, or primitive.
              Never pass raw ORM objects — serialise them first.
        status_code: HTTP status code. Defaults to 200.

    Returns:
        JSONResponse with Content-Type application/json and the standard envelope.

    Example:
        return success_response(AudioResponseSchema.model_validate(result), status.HTTP_202_ACCEPTED)
    """
    body = _Envelope(success=True, data=data, error=None)
    return JSONResponse(content=body.model_dump(), status_code=status_code)


def error_response(
    code: str,
    message: str,
    status_code: int = status.HTTP_400_BAD_REQUEST,
) -> JSONResponse:
    """Builds a standardised error response.

    Args:
        code: Machine-readable error code in UPPER_SNAKE_CASE (e.g. "AUDIO_TOO_SHORT").
              Must match a value defined in app/models/error_codes.py.
        message: Human-readable explanation safe to expose to clients.
                 Must NOT contain stack traces, file paths, or internal identifiers.
        status_code: HTTP status code. Defaults to 400.

    Returns:
        JSONResponse with Content-Type application/json and the standard envelope.

    Example:
        return error_response("FILE_TOO_LARGE", "Maximum file size is 5 MB.", status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
    """
    body = _Envelope(success=False, data=None, error=_ErrorDetail(code=code, message=message))
    return JSONResponse(content=body.model_dump(), status_code=status_code)
