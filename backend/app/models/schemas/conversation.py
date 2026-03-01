"""Pydantic schemas for conversation HTTP request/response payloads."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    """Data required to persist a Q&A record."""

    model_config = ConfigDict(frozen=True)

    session_id: str = Field(min_length=1, max_length=36)
    question_text: str = Field(min_length=1)
    answer_text: str = Field(min_length=1)
    strategies_used: list[Literal["db", "doc", "web"]]
    language_code: str = Field(default="bn-BD", max_length=10)


class ConversationRead(BaseModel):
    """Full conversation record returned from the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: str
    question_text: str
    answer_text: str
    strategies_used: str  # stored as JSON string in DB
    language_code: str
    created_at: datetime


class AudioUploadRequest(BaseModel):
    """One-shot audio upload request body."""

    model_config = ConfigDict(frozen=True)

    audio_b64: str = Field(min_length=1, description="Base64-encoded PCM WAV audio")
    sample_rate: int = Field(default=16000, gt=0, le=48000)
    language: str = Field(default="bn-BD", max_length=10)
    session_id: str = Field(min_length=1, max_length=36)


class AudioUploadResponse(BaseModel):
    """Response from one-shot audio upload."""

    model_config = ConfigDict(frozen=True)

    answer_text: str
    audio_b64: str
    sample_rate: int
