"""Web search node — DuckDuckGo text search."""

from langchain_core.callbacks.manager import adispatch_custom_event
from langchain_core.runnables import RunnableConfig

from app.agent.state import AgentState
from app.config import settings
import app.providers as _reg
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def web_search_node(state: AgentState, config: RunnableConfig) -> dict:
    """LangGraph node: search the web via DuckDuckGo.

    Args:
        state: Current agent state; must have ``transcription`` populated.
        config: LangGraph runnable config.

    Returns:
        State update dict with ``web_context`` set to the search snippets
        joined as a numbered list, or an error message.
    """
    await adispatch_custom_event(
        "status",
        {"step": "web_search", "message": "Searching the web..."},
        config=config,
    )

    try:
        snippets = await _reg.search_provider.search(
            query=state["transcription"],
            max_results=settings.search_max_results,
        )
        if not snippets:
            logger.info("Web search: no results", extra={"session_id": state["session_id"]})
            return {"web_context": "No web search results found."}

        context = "\n\n".join(f"[Web {i + 1}] {snippet}" for i, snippet in enumerate(snippets))
        logger.info(
            "Web search complete (%d results)\n%s",
            len(snippets),
            context,
            extra={"session_id": state["session_id"]},
        )
        return {"web_context": context}
    except Exception as exc:
        logger.error("Web search failed", extra={"session_id": state["session_id"]}, exc_info=True)
        return {"web_context": "Web search failed."}
