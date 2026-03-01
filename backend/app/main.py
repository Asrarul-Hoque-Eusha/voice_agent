"""FastAPI application factory.

Creates the ``app`` instance, registers the lifespan context manager,
attaches middleware, registers global exception handlers, and mounts
all API routers.
"""

from fastapi import FastAPI

from app.core.exception_handlers import register_exception_handlers
from app.core.lifespan import lifespan
from app.core.middleware import register_middleware

app = FastAPI(
    title="AI Voice Agent",
    description="Customer support voice agent with Bangla STT, LLM routing, and VITS TTS.",
    version="1.0.0",
    lifespan=lifespan,
    # Disable default 422 handler so our global handler applies to ValidationErrors too.
    docs_url="/docs",
    redoc_url="/redoc",
)

register_middleware(app)
register_exception_handlers(app)

# --- Health check (top-level, no versioning) ---
from fastapi.responses import JSONResponse  # noqa: E402


@app.get("/health", tags=["Health"])
async def health_check() -> JSONResponse:
    """Returns server status and version."""
    return JSONResponse({"status": "ok", "version": "1.0.0"})


# --- Versioned API routers ---
from app.api.v1.voice_chat import router as voice_router  # noqa: E402

app.include_router(voice_router, prefix="/api/v1", tags=["Voice"])
