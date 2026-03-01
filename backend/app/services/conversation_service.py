"""Conversation service — save and retrieve Q&A records.

This is the only layer that touches ``ConversationRepository``. The API
and agent layers must go through this service.
"""

from app.db import repositories as _repos
from app.models.schemas.conversation import ConversationCreate, ConversationRead
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def save_conversation(
    session_id: str,
    question_text: str,
    answer_text: str,
    strategies_used: list[str],
    language_code: str,
) -> None:
    """Persist a completed Q&A pair.

    Designed for fire-and-forget use via ``asyncio.create_task()``.
    Failures are logged but never propagated.

    Args:
        session_id: Client session UUID.
        question_text: Transcribed question from STT.
        answer_text: Full answer text from the LLM.
        strategies_used: List of retrieval strategies used.
        language_code: BCP-47 language tag.
    """
    if _repos.conversation_repo is None:
        logger.warning("Conversation repo not initialised — skipping save")
        return
    try:
        data = ConversationCreate(
            session_id=session_id,
            question_text=question_text,
            answer_text=answer_text,
            strategies_used=strategies_used,  # type: ignore[arg-type]
            language_code=language_code,
        )
        record = await _repos.conversation_repo.create(data)
        logger.info("Conversation saved", extra={"session_id": session_id, "record_id": record.id})
    except Exception as exc:
        logger.error("Failed to save conversation", extra={"session_id": session_id}, exc_info=True)


async def get_conversation_history(session_id: str) -> list[dict]:
    """Retrieve all Q&A records for a session.

    Args:
        session_id: Client session UUID.

    Returns:
        List of record dicts ordered by ``created_at`` ascending.
    """
    if _repos.conversation_repo is None:
        logger.warning("Conversation repo not initialised")
        return []
    try:
        return await _repos.conversation_repo.list_by_session(session_id)
    except Exception as exc:
        logger.error("Failed to fetch conversation history", extra={"session_id": session_id}, exc_info=True)
        return []
