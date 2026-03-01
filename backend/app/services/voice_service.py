"""Voice service — orchestrates the full STT → Agent → TTS pipeline.

This is the single orchestration point that bridges the WebSocket/HTTP API
layer with the agent graph and provider layer. It:

  1. Calls STT provider to transcribe audio bytes.
  2. Sends the transcription back to the client.
  3. Runs the LangGraph agent with ``astream_events`` to stream text chunks.
  4. After the graph completes, calls TTS to synthesise audio.
  5. Sends the audio response to the client.
  6. Fire-and-forgets a DB save.
"""

import asyncio
import json
from collections.abc import Callable, Awaitable

from app.agent.graph import agent_graph
from app.models.error_codes import ErrorCode
from app.agent.state import AgentState
from app.config import settings
import app.providers as _reg
from app.services.conversation_service import save_conversation
from app.utils.audio import wav_bytes_to_base64
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def process_voice_input(
    audio_bytes: bytes,
    session_id: str,
    send_ws: Callable[[dict], Awaitable[None]],
) -> None:
    """Run the full voice pipeline for one Q&A turn.

    Sends WebSocket messages at each pipeline stage. Never raises — all
    errors are caught, logged, and forwarded as ``{"type": "error"}`` messages.

    Args:
        audio_bytes: Raw PCM audio bytes collected from ``audio_chunk`` messages.
        session_id: Client session UUID.
        send_ws: Async callback that serialises a dict and sends it over the WebSocket.
    """
    # --- 1. STT ---
    try:
        await send_ws({"type": "status", "step": "stt", "message": "Transcribing audio..."})
        transcription = await _reg.stt_provider.transcribe(audio_bytes, settings.stt_language)
        if not transcription:
            await send_ws({"type": "error", "code": "STT_FAILED", "message": "Could not understand audio."})
            return
        await send_ws({"type": "transcription", "text": transcription})
        logger.info("STT complete", extra={"session_id": session_id, "length": len(transcription)})
    except Exception as exc:
        logger.error("STT failed", extra={"session_id": session_id}, exc_info=True)
        await send_ws({"type": "error", "code": "STT_FAILED", "message": "Speech recognition failed."})
        return

    # --- 2. Agent graph (streaming) ---
    initial_state: AgentState = {
        "session_id": session_id,
        "transcription": transcription,
        "router_decision": None,  # type: ignore[assignment]  — populated by router_node
        "db_context": "",
        "doc_context": "",
        "web_context": "",
        "answer_text": "",
        "error": None,
    }

    answer_text = ""
    final_sequence = 0
    strategies_used: list[str] = []

    try:
        async for event in agent_graph.astream_events(initial_state, version="v2"):
            event_name = event.get("name", "")
            event_type = event.get("event", "")

            if event_type == "on_custom_event":
                data = event.get("data", {})
                if event_name == "status":
                    await send_ws({"type": "status", **data})
                elif event_name == "text_chunk":
                    await send_ws({"type": "text_chunk", **data})
                    answer_text += data.get("chunk", "")
                    final_sequence = data.get("sequence", final_sequence)

            # Capture router decision for DB save
            elif event_type == "on_chain_end" and "router_node" in event_name:
                output = event.get("data", {}).get("output", {})
                rd = output.get("router_decision")
                if rd and hasattr(rd, "strategies"):
                    strategies_used = rd.strategies

        # Send the final is_final=true marker
        await send_ws({"type": "text_chunk", "chunk": "", "sequence": final_sequence + 1, "is_final": True})

    except Exception as exc:
        logger.error("Agent graph failed", extra={"session_id": session_id}, exc_info=True)
        await send_ws({"type": "error", "code": "ANSWER_GENERATION_FAILED", "message": "Answer generation failed."})
        return

    # --- 3. TTS ---
    if not answer_text.strip():
        logger.warning("Empty answer text — skipping TTS", extra={"session_id": session_id})
        await send_ws({"type": "error", "code": ErrorCode.INTERNAL_ERROR, "message": "Could not generate an answer."})
        return

    try:
        await send_ws({"type": "status", "step": "tts", "message": "Synthesising audio..."})
        wav_bytes = await _reg.tts_provider.synthesize(answer_text, settings.stt_language)
        audio_b64 = wav_bytes_to_base64(wav_bytes)
        sample_rate = getattr(_reg.tts_provider, "sample_rate", settings.tts_sample_rate)
        await send_ws({
            "type": "audio_response",
            "audio": audio_b64,
            "sample_rate": sample_rate,
            "format": "wav",
        })
        logger.info("TTS complete", extra={"session_id": session_id})
    except Exception as exc:
        logger.error("TTS failed", extra={"session_id": session_id}, exc_info=True)
        await send_ws({"type": "error", "code": "TTS_FAILED", "message": "Audio synthesis failed."})

    # --- 4. Persist Q&A (fire-and-forget) ---
    asyncio.create_task(
        save_conversation(
            session_id=session_id,
            question_text=transcription,
            answer_text=answer_text,
            strategies_used=strategies_used or ["web"],
            language_code=settings.stt_language,
        )
    )
