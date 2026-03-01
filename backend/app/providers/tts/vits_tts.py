"""Facebook MMS-TTS VITS provider (facebook/mms-tts-ben).

The model is loaded synchronously during lifespan startup and cached
as instance attributes. Inference is dispatched to the thread-pool
executor to avoid blocking the async event loop.
"""

import asyncio
import io

import soundfile as sf
import torch

from app.providers.tts.base import AbstractTTSProvider
from app.utils.logger import get_logger

logger = get_logger(__name__)


class VITSTTSProvider(AbstractTTSProvider):
    """Wraps ``facebook/mms-tts-ben`` (VITS architecture) from HuggingFace."""

    def __init__(self, model_name: str, model_cache_dir: str, sample_rate: int) -> None:
        """Load the VITS model and tokenizer at construction time.

        Args:
            model_name: HuggingFace model ID, e.g. ``'facebook/mms-tts-ben'``.
            model_cache_dir: Directory where HuggingFace caches downloaded models.
            sample_rate: Desired output sample rate (the model's native rate is used
                if it differs — no resampling is applied in v1).
        """
        from transformers import AutoTokenizer, VitsModel

        logger.info("Loading TTS model", extra={"model": model_name})
        self._model = VitsModel.from_pretrained(model_name, cache_dir=model_cache_dir)
        self._tokenizer = AutoTokenizer.from_pretrained(model_name, cache_dir=model_cache_dir)
        self._model.eval()
        # Use the model's native sample rate; the client is informed via WS message.
        self._sample_rate: int = self._model.config.sampling_rate
        logger.info("TTS model loaded", extra={"model": model_name, "sample_rate": self._sample_rate})

    async def synthesize(self, text: str, language: str) -> bytes:
        """Synthesise ``text`` to WAV bytes.

        Args:
            text: Input text (Bangla by default).
            language: BCP-47 tag (informational; the model is mono-lingual).

        Returns:
            WAV-formatted audio bytes (16-bit PCM, mono).

        Raises:
            RuntimeError: If inference fails.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._synthesize_sync, text)

    def _synthesize_sync(self, text: str) -> bytes:
        inputs = self._tokenizer(text, return_tensors="pt")
        with torch.no_grad():
            output = self._model(**inputs).waveform
        waveform = output.squeeze().cpu().numpy()

        buffer = io.BytesIO()
        sf.write(buffer, waveform, self._sample_rate, format="wav", subtype="PCM_16")
        wav_bytes = buffer.getvalue()
        logger.info(
            "TTS synthesis complete",
            extra={"text_length": len(text), "audio_bytes": len(wav_bytes)},
        )
        return wav_bytes

    @property
    def sample_rate(self) -> int:
        """The model's native output sample rate in Hz."""
        return self._sample_rate
