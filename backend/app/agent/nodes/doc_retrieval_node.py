"""Document retrieval node — FAISS vector store search."""

from langchain_core.callbacks.manager import adispatch_custom_event
from langchain_core.runnables import RunnableConfig

from app.agent.state import AgentState
from app.config import settings
import app.providers as _reg
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def doc_retrieval_node(state: AgentState, config: RunnableConfig) -> dict:
    """LangGraph node: embed the query and search the FAISS vector store.

    Args:
        state: Current agent state; must have ``transcription`` populated.
        config: LangGraph runnable config.

    Returns:
        State update dict with ``doc_context`` set to the retrieved chunks
        joined as a numbered list, or an error message.
    """
    await adispatch_custom_event(
        "status",
        {"step": "doc_retrieval", "message": "Searching knowledge base..."},
        config=config,
    )

    try:
        chunks = await _reg.vector_store_provider.search(
            query=state["transcription"],
            top_k=settings.vector_top_k,
        )
        if not chunks:
            logger.info("Doc retrieval: no results", extra={"session_id": state["session_id"]})
            return {"doc_context": "No relevant documents found."}

        context = "\n\n".join(f"[Doc {i + 1}] {chunk}" for i, chunk in enumerate(chunks))
        logger.info(
            "Doc retrieval complete (%d chunks)\n%s",
            len(chunks),
            context,
            extra={"session_id": state["session_id"]},
        )
        return {"doc_context": context}
    except Exception as exc:
        logger.error("Doc retrieval failed", extra={"session_id": state["session_id"]}, exc_info=True)
        return {"doc_context": "Document retrieval failed."}
