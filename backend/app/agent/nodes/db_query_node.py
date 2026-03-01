"""DB query node — LLM SQL generation + SELECT-only execution.

Safety invariant: only SELECT statements are allowed. Any other statement
is rejected before touching the database.
"""

import asyncio
import re

import sqlparse
from langchain_core.callbacks.manager import adispatch_custom_event
from langchain_core.runnables import RunnableConfig
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from app.agent.prompts.db_query_prompt import build_db_query_prompt
from app.agent.state import AgentState
from app.config import settings
import app.providers as _reg
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Regex to catch any DML/DDL statement even if comments or whitespace precede it.
_UNSAFE_PATTERN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|TRUNCATE|ALTER|CREATE|EXEC|EXECUTE|MERGE)\b",
    re.IGNORECASE,
)


def _is_select_only(sql: str) -> bool:
    """Return True only if ``sql`` is a single SELECT statement.

    Uses both regex and sqlparse to guard against obfuscation.
    """
    if _UNSAFE_PATTERN.search(sql):
        return False
    parsed = sqlparse.parse(sql.strip())
    if not parsed:
        return False
    statement = parsed[0]
    return statement.get_type() == "SELECT"


def _execute_sql_sync(session_factory: sessionmaker, sql: str) -> str:
    """Execute a pre-validated SELECT and return results as a formatted string."""
    with session_factory() as session:
        result = session.execute(text(sql))
        rows = result.fetchall()
        if not rows:
            return "Query returned no results."
        columns = list(result.keys())
        lines = [" | ".join(str(v) for v in row) for row in rows[:50]]
        header = " | ".join(columns)
        return header + "\n" + "\n".join(lines)


async def db_query_node(state: AgentState, config: RunnableConfig) -> dict:
    """LangGraph node: generate SQL, validate it, execute it.

    Args:
        state: Current agent state; must have ``transcription`` populated.
        config: LangGraph runnable config.

    Returns:
        State update dict with ``db_context`` set to the query result or an
        error message.
    """
    await adispatch_custom_event(
        "status",
        {"step": "db_query", "message": "Querying database..."},
        config=config,
    )

    # --- Generate SQL ---
    prompt = build_db_query_prompt(
        question=state["transcription"],
        schema_description=settings.db_schema_description,
    )
    try:
        sql = (await _reg.llm_provider.generate(prompt)).strip()
        # Strip markdown fences if the LLM wraps the SQL
        sql = re.sub(r"```(?:sql)?\s*|\s*```", "", sql).strip()
    except Exception as exc:
        logger.error("DB query: SQL generation failed", extra={"session_id": state["session_id"]}, exc_info=True)
        return {"db_context": "Database query generation failed."}

    logger.info("DB query: generated SQL\n%s", sql, extra={"session_id": state["session_id"]})

    # --- Safety validation ---
    if not _is_select_only(sql):
        logger.error(
            "DB query: unsafe SQL rejected",
            extra={"session_id": state["session_id"], "sql": sql[:200]},
        )
        return {"db_context": "Database query was rejected for safety reasons."}

    # --- Execute ---
    try:
        from app.db import repositories as _repos

        # We need the session factory. Access it via the conversation repo's factory.
        session_factory = _repos.conversation_repo._factory
        loop = asyncio.get_event_loop()
        result_text = await asyncio.wait_for(
            loop.run_in_executor(None, _execute_sql_sync, session_factory, sql),
            timeout=float(settings.db_query_timeout_s),
        )
        logger.info(
            "DB query: execution complete\n%s",
            result_text,
            extra={"session_id": state["session_id"]},
        )
        return {"db_context": result_text}
    except asyncio.TimeoutError:
        logger.error("DB query: execution timed out", extra={"session_id": state["session_id"]})
        return {"db_context": "Database query timed out."}
    except Exception as exc:
        logger.error("DB query: execution failed", extra={"session_id": state["session_id"]}, exc_info=True)
        return {"db_context": "Database query execution failed."}
