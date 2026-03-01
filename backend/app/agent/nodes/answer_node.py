"""Answer synthesis node — streaming LLM response.

Streams answer chunks via ``adispatch_custom_event`` so the voice service
can forward them to the WebSocket client in real time.
"""

from langchain_core.callbacks.manager import adispatch_custom_event
from langchain_core.runnables import RunnableConfig

from app.agent.prompts.answer_prompt import build_answer_prompt
from app.agent.state import AgentState
from app.config import settings
import app.providers as _reg
from app.utils.logger import get_logger

logger = get_logger(__name__)

_LANGUAGE_NAMES: dict[str, str] = {
    "bn-BD": "Bangla",
    "en-US": "English",
    "en-GB": "English",
}


def _build_context(state: AgentState) -> str:
    """Merge all retrieval context fields into a single string."""
    parts = []
    if state.get("db_context"):
        parts.append(f"=== Database Results ===\n{state['db_context']}")
    if state.get("doc_context"):
        parts.append(f"=== Knowledge Base ===\n{state['doc_context']}")
    if state.get("web_context"):
        parts.append(f"=== Web Search ===\n{state['web_context']}")
    return "\n\n".join(parts)


async def answer_node(state: AgentState, config: RunnableConfig) -> dict:
    """LangGraph node: synthesise a streaming answer from retrieved context.

    Each LLM text chunk is dispatched as a ``text_chunk`` custom event so
    the voice service can stream it to the WebSocket without waiting for
    the full answer.

    Args:
        state: Current agent state; must have ``transcription`` and all
               retrieval context fields populated.
        config: LangGraph runnable config (required for event dispatch).

    Returns:
        State update dict with ``answer_text`` set to the complete answer.
    """
    await adispatch_custom_event(
        "status",
        {"step": "answering", "message": "Generating answer..."},
        config=config,
    )

    language = _LANGUAGE_NAMES.get(settings.stt_language, settings.stt_language)
    context = _build_context(state)
    prompt = build_answer_prompt(
        question=state["transcription"],
        context=context,
        language=language,
        max_words=settings.answer_max_words,
    )

    full_answer = ""
    sequence = 0

    try:
        async for chunk in _reg.llm_provider.stream(prompt):
            full_answer += chunk
            sequence += 1
            await adispatch_custom_event(
                "text_chunk",
                {"chunk": chunk, "sequence": sequence, "is_final": False},
                config=config,
            )
    except Exception as exc:
        logger.error("Answer node streaming failed", extra={"session_id": state["session_id"]}, exc_info=True)
        # Provide a graceful fallback answer rather than leaving the client hanging.
        fallback = "দুঃখিত, উত্তর তৈরি করতে সমস্যা হয়েছে।"  # "Sorry, there was a problem generating the answer."
        await adispatch_custom_event(
            "text_chunk",
            {"chunk": fallback, "sequence": sequence + 1, "is_final": False},
            config=config,
        )
        full_answer = fallback

    logger.info(
        "Answer generation complete",
        extra={"session_id": state["session_id"], "answer_len": len(full_answer)},
    )

    return {"answer_text": full_answer}
