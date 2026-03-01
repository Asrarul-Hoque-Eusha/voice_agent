"""FastAPI lifespan context manager.

Handles startup and shutdown in the correct order:
  1. Ensure data directories exist
  2. Create DB engine and test connectivity; run DDL
  3. Load TTS model (heavy — ~400 MB on first run)
  4. Load FAISS embedding model and index
  5. Initialise all providers and store in the provider registry
  6. Initialise conversation repository

All heavy resources are loaded here, never at module import time.
Provider implementation classes are imported lazily inside the lifespan
function so the app can be imported and tested without all ML packages present.
"""

import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI

from app.config import settings
import app.db.repositories as _repos
from app.db.base import Base
from app.db.repositories.conversation_repo import ConversationRepository
from app.db.session import create_session_factory
import app.providers as _reg
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _ensure_data_dirs() -> None:
    """Create data directories if they do not exist."""
    for path in [settings.documents_dir, os.path.dirname(settings.faiss_index_path) or "."]:
        os.makedirs(path, exist_ok=True)


def _run_ddl(session_factory) -> None:
    """Create all ORM tables if they do not exist."""
    try:
        import app.models.db.conversation  # noqa: F401 — registers model metadata

        engine = session_factory.kw["bind"]
        Base.metadata.create_all(engine, checkfirst=True)
        logger.info("DDL complete — all tables verified")
    except Exception:
        logger.warning("DDL skipped — DB unavailable", exc_info=True)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """FastAPI lifespan handler: startup → yield → shutdown."""
    logger.info("Starting up AI Voice Agent")

    _ensure_data_dirs()

    # --- Database ---
    session_factory = create_session_factory(settings.database_url)
    _run_ddl(session_factory)

    # --- Repositories ---
    _repos.conversation_repo = ConversationRepository(session_factory)

    # --- Providers (lazy imports so missing packages cause clear startup errors) ---
    from app.providers.stt.google_stt import GoogleSTTProvider
    from app.providers.search.duckduckgo import DuckDuckGoSearchProvider
    from app.providers.vector_store.faiss_store import FAISSVectorStoreProvider
    from app.providers.tts.vits_tts import VITSTTSProvider

    _reg.stt_provider = GoogleSTTProvider()
    logger.info("STT provider ready", extra={"provider": "google"})

    if settings.llm_provider == "groq":
        from app.providers.llm.groq_llm import GroqLLMProvider
        _reg.llm_provider = GroqLLMProvider(
            api_key=settings.groq_api_key,
            model_name=settings.llm_model,
        )
    else:
        from app.providers.llm.gemini import GeminiLLMProvider
        _reg.llm_provider = GeminiLLMProvider(
            api_key=settings.gemini_api_key,
            model_name=settings.llm_model,
        )
    logger.info("LLM provider ready", extra={"provider": settings.llm_provider, "model": settings.llm_model})

    _reg.search_provider = DuckDuckGoSearchProvider(
        max_results=settings.search_max_results,
    )
    logger.info("Search provider ready", extra={"provider": "duckduckgo"})

    _reg.vector_store_provider = FAISSVectorStoreProvider(
        index_path=settings.faiss_index_path,
        embedding_model_name=settings.embedding_model,
        top_k=settings.vector_top_k,
        model_cache_dir=settings.hf_home,
    )
    logger.info("Vector store provider ready", extra={"provider": "faiss"})

    # TTS is the most expensive: ~400 MB download on first run.
    _reg.tts_provider = VITSTTSProvider(
        model_name=settings.tts_model,
        model_cache_dir=settings.hf_home,
        sample_rate=settings.tts_sample_rate,
    )
    logger.info("TTS provider ready", extra={"model": settings.tts_model})

    logger.info("All providers initialised — server ready")

    yield

    # --- Shutdown ---
    logger.info("Shutting down AI Voice Agent")
