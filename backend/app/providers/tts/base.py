"""Abstract base class for Text-to-Speech providers."""

from abc import ABC, abstractmethod


class AbstractTTSProvider(ABC):
    """Contract that all TTS provider implementations must satisfy."""

    @abstractmethod
    async def synthesize(self, text: str, language: str) -> bytes:
        """Convert text to audio.

        Args:
            text: The text to synthesise.
            language: BCP-47 language tag (e.g. ``'bn-BD'``).

        Returns:
            WAV-formatted audio bytes (RIFF container, 16-bit PCM).

        Raises:
            RuntimeError: If the TTS model fails to generate audio.
        """
