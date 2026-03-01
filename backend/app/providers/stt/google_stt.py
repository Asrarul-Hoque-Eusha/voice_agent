"""Google Web Speech API STT provider.

Uses the free ``SpeechRecognition`` library's ``recognize_google`` backend.
All blocking I/O is dispatched to the thread-pool executor.
"""

import asyncio

import speech_recognition as sr

from app.providers.stt.base import AbstractSTTProvider
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Google STT requires 16-bit (2-byte) PCM samples.
_SAMPLE_WIDTH = 2


class GoogleSTTProvider(AbstractSTTProvider):
    """Wraps ``speech_recognition.Recognizer.recognize_google``."""

    def __init__(self) -> None:
        self._recognizer = sr.Recognizer()

    async def transcribe(self, audio_bytes: bytes, language: str) -> str:
        """Transcribe audio using the Google Web Speech API.

        Args:
            audio_bytes: Raw 16-bit PCM audio data.
            language: BCP-47 tag forwarded to the API (e.g. ``'bn-BD'``).

        Returns:
            Transcribed text, or an empty string if unintelligible.

        Raises:
            RuntimeError: If the Google Speech API is unreachable.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._transcribe_sync, audio_bytes, language
        )

    def _transcribe_sync(self, audio_bytes: bytes, language: str) -> str:
        from app.config import settings

        # SpeechRecognition expects AudioData with (raw_data, sample_rate, sample_width)
        audio_data = sr.AudioData(audio_bytes, settings.tts_sample_rate, _SAMPLE_WIDTH)
        try:
            text = self._recognizer.recognize_google(audio_data, language=language)
            logger.info("STT transcription complete", extra={"language": language, "length": len(text)})
            return text
        except sr.UnknownValueError:
            logger.warning("STT: speech unintelligible")
            return ""
        except sr.RequestError as exc:
            logger.error("STT: Google API request failed", exc_info=True)
            raise RuntimeError("Google STT service unavailable") from exc
