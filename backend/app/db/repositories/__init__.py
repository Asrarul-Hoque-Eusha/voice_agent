"""Repository registry — populated by lifespan.py at startup."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.db.repositories.conversation_repo import ConversationRepository

# Populated by app/core/lifespan.py at startup.
conversation_repo: "ConversationRepository | None" = None
