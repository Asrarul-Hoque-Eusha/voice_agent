"""Application settings — single source of truth for all environment variables.

Loaded once at startup via the module-level ``settings`` singleton.
Import and use ``settings`` everywhere; never call ``os.getenv()`` directly.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # LLM
    gemini_api_key: str = Field("", description="Google Gemini API key (required when llm_provider=gemini)")
    groq_api_key: str = Field("", description="Groq API key (required when llm_provider=groq)")
    llm_provider: str = Field("groq", description="LLM provider: gemini | groq")
    llm_model: str = Field("moonshotai/kimi-k2-instruct-0905", description="LLM model name")

    # STT
    stt_provider: str = Field("google", description="STT provider: google")
    stt_language: str = Field("en-US", description="BCP-47 language tag for STT")

    # TTS
    tts_provider: str = Field("vits", description="TTS provider: vits")
    tts_model: str = Field("facebook/mms-tts-ben", description="HuggingFace TTS model ID")
    tts_sample_rate: int = Field(16000, description="TTS output sample rate in Hz")

    # Vector Store
    vector_store_provider: str = Field("faiss", description="Vector store: faiss")
    faiss_index_path: str = Field("./data/faiss_index", description="Path to FAISS index file")
    documents_dir: str = Field("./data/documents", description="Directory of documents to index")
    vector_top_k: int = Field(5, gt=0, description="Number of top results to return from vector store")
    embedding_model: str = Field(
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        description="Sentence transformer model for embeddings",
    )

    # Web Search
    search_provider: str = Field("duckduckgo", description="Search provider: duckduckgo")
    search_max_results: int = Field(5, gt=0, description="Max web search results")

    # Database
    database_url: str = Field(
        "mssql+pyodbc://localhost/voice_agent?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes",
        description="SQLAlchemy connection string",
    )
    db_schema_description: str = Field(
        "No schema provided. Use general SQL knowledge.",
        description="Database schema description injected into the SQL generation prompt",
    )

    # Server
    app_env: str = Field("development", description="'development' or 'production'")
    log_level: str = Field("INFO", description="Python logging level")
    cors_origins: list[str] = Field(
        default=["http://localhost:5173"],
        description="Allowed CORS origins. Never use ['*'] in production.",
    )

    # Audio limits
    max_audio_upload_bytes: int = Field(
        5 * 1024 * 1024, description="Max audio upload size in bytes (default 5 MB)"
    )
    max_audio_duration_s: int = Field(30, description="Max audio recording duration in seconds")

    # Agent tuning
    answer_max_words: int = Field(150, description="Max words in LLM-generated answer")
    db_query_timeout_s: int = Field(10, description="SQL execution timeout in seconds")

    # Model cache
    hf_home: str = Field("./model_cache", description="HuggingFace model cache directory")
    transformers_cache: str = Field("./model_cache", description="Transformers model cache directory")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Returns the cached Settings singleton.

    Use as a FastAPI dependency in route handlers:
        ``settings: Settings = Depends(get_settings)``

    Or import directly for non-request contexts (agents, providers):
        ``from app.config import settings``
    """
    return Settings()


# Module-level singleton for direct imports outside FastAPI's DI context.
settings: Settings = get_settings()
