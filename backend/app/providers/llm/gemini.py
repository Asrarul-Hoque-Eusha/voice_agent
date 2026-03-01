"""Google Gemini LLM provider.

Uses ``google-generativeai`` SDK with async generation and streaming.
"""

from typing import AsyncIterator

import google.generativeai as genai

from app.providers.llm.base import AbstractLLMProvider
from app.utils.logger import get_logger

logger = get_logger(__name__)


class GeminiLLMProvider(AbstractLLMProvider):
    """Wraps ``google.generativeai.GenerativeModel`` for async use."""

    def __init__(self, api_key: str, model_name: str) -> None:
        """Configure the Gemini SDK and create the model instance.

        Args:
            api_key: Google Gemini API key.
            model_name: Gemini model ID (e.g. ``'gemini-2.5-flash-lite'``).
        """
        genai.configure(api_key=api_key)
        self._model = genai.GenerativeModel(model_name=model_name)
        self._model_name = model_name
        logger.info("Gemini LLM configured", extra={"model": model_name})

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
            response = await self._model.generate_content_async(prompt)
            text = response.text or ""
            logger.info("Gemini generate complete", extra={"response_len": len(text)})
            return text
        except Exception as exc:
            logger.error("Gemini generate failed", exc_info=True)
            raise RuntimeError("Gemini LLM unavailable") from exc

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
            response = await self._model.generate_content_async(prompt, stream=True)
            async for chunk in response:
                if chunk.text:
                    yield chunk.text
        except Exception as exc:
            logger.error("Gemini stream failed", exc_info=True)
            raise RuntimeError("Gemini LLM streaming unavailable") from exc
