"""Groq LLM provider.

Uses the official ``groq`` SDK with async generation and streaming.
Compatible with any model served by Groq (LLaMA, Kimi, Mixtral, etc.).
"""

from typing import AsyncIterator

from groq import AsyncGroq

from app.providers.llm.base import AbstractLLMProvider
from app.utils.logger import get_logger

logger = get_logger(__name__)


class GroqLLMProvider(AbstractLLMProvider):
    """Wraps ``groq.AsyncGroq`` for async generation and streaming."""

    def __init__(self, api_key: str, model_name: str) -> None:
        """Initialise the Groq async client.

        Args:
            api_key: Groq API key (from console.groq.com).
            model_name: Groq model ID (e.g. ``'moonshotai/kimi-k2-instruct-0905'``).
        """
        self._client = AsyncGroq(api_key=api_key)
        self._model_name = model_name
        logger.info("Groq LLM configured", extra={"model": model_name})

    async def generate(self, prompt: str) -> str:
        """Generate a complete response (non-streaming).

        Args:
            prompt: Full prompt string.

        Returns:
            Model response text.

        Raises:
            RuntimeError: If the API call fails.
        """
        try:
            response = await self._client.chat.completions.create(
                model=self._model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.6,
                max_completion_tokens=4096,
                top_p=1,
                stream=False,
            )
            text = response.choices[0].message.content or ""
            logger.info("Groq generate complete", extra={"response_len": len(text)})
            return text
        except Exception as exc:
            logger.error("Groq generate failed", exc_info=True)
            raise RuntimeError("Groq LLM unavailable") from exc

    async def stream(self, prompt: str) -> AsyncIterator[str]:
        """Stream a response chunk by chunk.

        Args:
            prompt: Full prompt string.

        Yields:
            Text chunks as they arrive from the API.

        Raises:
            RuntimeError: If the streaming API call fails.
        """
        try:
            response = await self._client.chat.completions.create(
                model=self._model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.6,
                max_completion_tokens=4096,
                top_p=1,
                stream=True,
            )
            async for chunk in response:
                text = chunk.choices[0].delta.content
                if text:
                    yield text
        except Exception as exc:
            logger.error("Groq stream failed", exc_info=True)
            raise RuntimeError("Groq LLM streaming unavailable") from exc
