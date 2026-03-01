"""Router node — LLM-based intent classification.

Classifies the user question into one or more retrieval strategies:
``["db"]``, ``["doc"]``, ``["web"]``, or any combination.
Falls back to ``["web"]`` if parsing fails.
"""

import json
import re

from langchain_core.callbacks.manager import adispatch_custom_event
from langchain_core.runnables import RunnableConfig

from app.agent.prompts.router_prompt import build_router_prompt
from app.agent.state import AgentState
from app.config import settings
from app.models.schemas.agent import RouterDecision
import app.providers as _reg
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Maps BCP-47 codes to human-readable language names used in prompts.
_LANGUAGE_NAMES: dict[str, str] = {
    "bn-BD": "Bangla",
    "en-US": "English",
    "en-GB": "English",
    "en-AU": "English",
    "en-IN": "English",
}


def _language_name(code: str) -> str:
    return _LANGUAGE_NAMES.get(code, code)


def _parse_router_decision(raw: str) -> RouterDecision:
    """Extract RouterDecision from raw LLM output.

    The LLM should return a JSON object. If it wraps the JSON in markdown
    code fences we strip them first.
    """
    # Strip ```json ... ``` or ``` ... ``` fences if present.
    cleaned = re.sub(r"```(?:json)?\s*|\s*```", "", raw).strip()
    try:
        data = json.loads(cleaned)
        strategies = [s for s in data.get("strategies", []) if s in ("db", "doc", "web")]
        if not strategies:
            strategies = ["web"]
        return RouterDecision(
            strategies=strategies,
            reasoning=str(data.get("reasoning", "")),
        )
    except (json.JSONDecodeError, KeyError) as exc:
        logger.warning("Router LLM output unparseable — defaulting to web", exc_info=True)
        return RouterDecision(strategies=["web"], reasoning="parse_error")


async def router_node(state: AgentState, config: RunnableConfig) -> dict:
    """LangGraph node: classify the user's question into retrieval strategies.

    Args:
        state: Current agent state; must have ``transcription`` populated.
        config: LangGraph runnable config (used for custom event dispatch).

    Returns:
        State update dict with ``router_decision`` set.
    """
    await adispatch_custom_event(
        "status",
        {"step": "routing", "message": "Classifying query..."},
        config=config,
    )

    prompt = build_router_prompt(
        question=state["transcription"],
        language=_language_name(settings.stt_language),
    )

    try:
        raw = await _reg.llm_provider.generate(prompt)
        decision = _parse_router_decision(raw)
    except Exception as exc:
        logger.error("Router node failed", extra={"session_id": state["session_id"]}, exc_info=True)
        decision = RouterDecision(strategies=["web"], reasoning="error_fallback")

    logger.info(
        "Router decision: strategies=%s reasoning=%s",
        decision.strategies,
        decision.reasoning,
        extra={"session_id": state["session_id"]},
    )

    return {"router_decision": decision}
