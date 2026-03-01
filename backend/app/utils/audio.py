"""Audio encode/decode helpers.

All audio passed over the WebSocket is base64-encoded. This module provides
the conversions between raw bytes, WAV containers, and base64 strings.
"""

import base64
import io
import wave


def pcm_bytes_to_wav_bytes(
    pcm_bytes: bytes,
    sample_rate: int,
    n_channels: int = 1,
    sampwidth: int = 2,
) -> bytes:
    """Wrap raw PCM bytes in a WAV container.

    Args:
        pcm_bytes: Raw linear PCM audio data.
        sample_rate: Sample rate in Hz (e.g. 16000).
        n_channels: Number of audio channels. Defaults to 1 (mono).
        sampwidth: Sample width in bytes. 2 = 16-bit PCM (default).

    Returns:
        WAV-formatted bytes including the RIFF header.
    """
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(n_channels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buffer.getvalue()


def wav_bytes_to_base64(wav_bytes: bytes) -> str:
    """Encode WAV bytes as a URL-safe base64 string.

    Args:
        wav_bytes: WAV audio data (RIFF container).

    Returns:
        Base64-encoded string suitable for JSON transport.
    """
    return base64.b64encode(wav_bytes).decode("utf-8")


def base64_to_bytes(b64_str: str) -> bytes:
    """Decode a base64 string to raw bytes.

    Args:
        b64_str: Base64-encoded string (standard or URL-safe).

    Returns:
        Decoded bytes.

    Raises:
        ValueError: If ``b64_str`` is not valid base64.
    """
    try:
        return base64.b64decode(b64_str)
    except Exception as exc:
        raise ValueError(f"Invalid base64 string: {exc}") from exc


def validate_wav_header(data: bytes) -> bool:
    """Return True if ``data`` starts with a valid RIFF/WAV header.

    Args:
        data: Raw bytes to inspect (at least 12 bytes).
    """
    return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE"
