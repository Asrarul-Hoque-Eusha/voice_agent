"""Provider and repository registries.

Populated during the FastAPI lifespan startup. All agent nodes and services
import from here rather than instantiating providers themselves.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.providers.llm.base import AbstractLLMProvider
    from app.providers.search.base import AbstractSearchProvider
    from app.providers.stt.base import AbstractSTTProvider
    from app.providers.tts.base import AbstractTTSProvider
    from app.providers.vector_store.base import AbstractVectorStoreProvider

# Populated by app/core/lifespan.py at startup.
# Type checkers use the TYPE_CHECKING annotations above.
stt_provider: "AbstractSTTProvider | None" = None
tts_provider: "AbstractTTSProvider | None" = None
llm_provider: "AbstractLLMProvider | None" = None
vector_store_provider: "AbstractVectorStoreProvider | None" = None
search_provider: "AbstractSearchProvider | None" = None

