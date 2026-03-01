"""Repository for ConversationRecord CRUD operations."""

import json
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.db.repositories.base_repo import BaseRepository
from app.models.db.conversation import ConversationRecord
from app.models.schemas.conversation import ConversationCreate
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ConversationRepository(BaseRepository[ConversationRecord]):
    """Async-compatible repository for Q&A persistence."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        super().__init__(session_factory, ConversationRecord)

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    def _create_sync(self, data: ConversationCreate) -> ConversationRecord:
        with self._factory() as session:
            record = ConversationRecord(
                session_id=data.session_id,
                question_text=data.question_text,
                answer_text=data.answer_text,
                strategies_used=json.dumps(data.strategies_used),
                language_code=data.language_code,
            )
            session.add(record)
            session.commit()
            session.refresh(record)
            return record

    async def create(self, data: ConversationCreate) -> ConversationRecord:
        """Persist a new Q&A record.

        Args:
            data: Validated ``ConversationCreate`` schema.

        Returns:
            The newly created ``ConversationRecord`` ORM instance.
        """
        return await self._run(self._create_sync, data)

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def _list_by_session_sync(self, session_id: str) -> list[dict[str, Any]]:
        with self._factory() as session:
            records = (
                session.query(ConversationRecord)
                .filter(ConversationRecord.session_id == session_id)
                .order_by(ConversationRecord.created_at.asc())
                .all()
            )
            # Detach from session by converting to plain dicts
            return [
                {
                    "id": r.id,
                    "session_id": r.session_id,
                    "question_text": r.question_text,
                    "answer_text": r.answer_text,
                    "strategies_used": r.strategies_used,
                    "language_code": r.language_code,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in records
            ]

    async def list_by_session(self, session_id: str) -> list[dict[str, Any]]:
        """Retrieve all Q&A records for a given session ID.

        Args:
            session_id: UUID string identifying the client session.

        Returns:
            List of record dicts ordered by ``created_at`` ascending.
        """
        return await self._run(self._list_by_session_sync, session_id)
