"""SQLAlchemy ORM model for the conversation_records table."""

from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ConversationRecord(Base):
    """Persisted Q&A pair from a voice interaction session.

    One row per completed question→answer cycle. The ``strategies_used``
    column stores a JSON array string, e.g. ``'["db","web"]'``.
    """

    __tablename__ = "conversation_records"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)
    strategies_used: Mapped[str] = mapped_column(String(100), nullable=False)
    language_code: Mapped[str] = mapped_column(String(10), nullable=False, default="bn-BD")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
