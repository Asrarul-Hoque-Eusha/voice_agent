"""Abstract base class for Speech-to-Text providers."""

from abc import ABC, abstractmethod


class AbstractSTTProvider(ABC):
    """Contract that all STT provider implementations must satisfy."""

    @abstractmethod
    async def transcribe(self, audio_bytes: bytes, language: str) -> str:
        """Convert audio bytes to text.

        Args:
            audio_bytes: Raw PCM WAV audio data.
            language: BCP-47 language tag (e.g. ``'bn-BD'``).

        Returns:
            Transcribed text, or an empty string if speech is unintelligible.

        Raises:
            RuntimeError: If the STT service is unreachable or returns an error.
        """
