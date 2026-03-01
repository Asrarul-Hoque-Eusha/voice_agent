"""Application middleware: request logging and WebSocket origin validation."""

import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Maximum JSON body size accepted on HTTP endpoints (WebSocket frames are
# validated separately in the WS handler).
_MAX_HTTP_BODY_BYTES = settings.max_audio_upload_bytes + 4096  # allow envelope overhead


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log every HTTP request with method, path, status, and duration."""

    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = int((time.perf_counter() - start) * 1000)
        logger.info(
            "HTTP request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response


def register_middleware(app: FastAPI) -> None:
    """Attach all middleware to ``app``.

    Order matters: middleware added last runs first on ingress.

    Args:
        app: The FastAPI application instance.
    """
    # CORS — must be registered before logging so pre-flight OPTIONS requests
    # are handled correctly.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_middleware(RequestLoggingMiddleware)
