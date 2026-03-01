"""Pydantic schemas used by the agent layer."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class RouterDecision(BaseModel):
    """Output of the LLM intent router node.

    ``strategies`` contains one or more retrieval strategies to execute.
    ``reasoning`` is the LLM's brief explanation (logged server-side only).
    """

    model_config = ConfigDict(frozen=True)

    strategies: list[Literal["db", "doc", "web"]]
    reasoning: str
