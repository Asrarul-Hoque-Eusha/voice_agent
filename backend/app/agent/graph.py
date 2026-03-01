"""LangGraph state machine definition.

Graph topology:
  START
    │
    ▼
  router_node  ─── conditional (1-3 parallel via Send) ───┐
                                                           │
             ┌─────────────────────────────────────────────┤
             ▼             ▼                   ▼           │
        db_query_node  doc_retrieval_node  web_search_node │
             │             │                   │           │
             └─────────────┴───────────────────┘           │
                           │                               │
                           ▼ (fan-in after all selected)   │
                       answer_node ◀──────────────────────-┘
                           │
                          END

When the router selects multiple strategies, all selected nodes run in
parallel via LangGraph's ``Send`` API. The fan-in means ``answer_node``
is only invoked after ALL selected retrieval nodes complete.
"""

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from app.agent.nodes.answer_node import answer_node
from app.agent.nodes.db_query_node import db_query_node
from app.agent.nodes.doc_retrieval_node import doc_retrieval_node
from app.agent.nodes.router_node import router_node
from app.agent.nodes.web_search_node import web_search_node
from app.agent.state import AgentState


def _route_to_retrievals(state: AgentState) -> list[Send] | str:
    """Conditional edge: dispatch to one or more retrieval nodes in parallel.

    Returns a list of ``Send`` objects for parallel execution, or the string
    ``"answer_node"`` directly if the router returned no strategies (safety
    fallback — should not occur in normal operation).
    """
    strategies = state.get("router_decision", {})
    if hasattr(strategies, "strategies"):
        strategies = strategies.strategies
    else:
        strategies = []

    if not strategies:
        return "answer_node"

    sends: list[Send] = []
    if "db" in strategies:
        sends.append(Send("db_query_node", state))
    if "doc" in strategies:
        sends.append(Send("doc_retrieval_node", state))
    if "web" in strategies:
        sends.append(Send("web_search_node", state))

    return sends or "answer_node"


def build_graph() -> StateGraph:
    """Construct and compile the LangGraph StateGraph.

    Returns:
        A compiled graph ready to be invoked or streamed.
    """
    builder = StateGraph(AgentState)

    builder.add_node("router_node", router_node)
    builder.add_node("db_query_node", db_query_node)
    builder.add_node("doc_retrieval_node", doc_retrieval_node)
    builder.add_node("web_search_node", web_search_node)
    builder.add_node("answer_node", answer_node)

    builder.add_edge(START, "router_node")
    builder.add_conditional_edges(
        "router_node",
        _route_to_retrievals,
        ["db_query_node", "doc_retrieval_node", "web_search_node", "answer_node"],
    )
    builder.add_edge("db_query_node", "answer_node")
    builder.add_edge("doc_retrieval_node", "answer_node")
    builder.add_edge("web_search_node", "answer_node")
    builder.add_edge("answer_node", END)

    return builder.compile()


# Module-level compiled graph — import this in voice_service.py.
agent_graph = build_graph()
