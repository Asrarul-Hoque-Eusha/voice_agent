"""Abstract base class for LLM providers."""

from abc import ABC, abstractmethod
from typing import AsyncIterator


class AbstractLLMProvider(ABC):
    """Contract that all LLM provider implementations must satisfy."""

    @abstractmethod
    async def generate(self, prompt: str) -> str:
        """Generate a complete response for the given prompt.

        Args:
            prompt: The full prompt string.

        Returns:
            The model's response as a single string.

        Raises:
            RuntimeError: If the LLM API is unreachable or returns an error.
        """

    @abstractmethod
    async def stream(self, prompt: str) -> AsyncIterator[str]:
        """Stream a response for the given prompt chunk by chunk.

        Args:
            prompt: The full prompt string.

        Yields:
            Successive text chunks as they are generated.

        Raises:
            RuntimeError: If the LLM API is unreachable.
        """
