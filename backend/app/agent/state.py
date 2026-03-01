"""AgentState TypedDict — the single state object threaded through the graph."""

from typing import TypedDict

from app.models.schemas.agent import RouterDecision


class AgentState(TypedDict):
    """Mutable state passed between LangGraph nodes.

    Fields are populated progressively as the graph advances:
      - ``session_id`` and ``transcription`` are set before graph invocation.
      - ``router_decision`` is set by ``router_node``.
      - ``db_context``, ``doc_context``, ``web_context`` are set by the
        corresponding retrieval nodes (empty string when not selected).
      - ``answer_text`` is set by ``answer_node``.
      - ``error`` is set to a non-None string by any node that fails fatally.
    """

    session_id: str
    transcription: str
    router_decision: RouterDecision
    db_context: str
    doc_context: str
    web_context: str
    answer_text: str
    error: str | None
