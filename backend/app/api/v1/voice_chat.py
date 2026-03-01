"""API layer — WebSocket and HTTP endpoints.

Route handlers do exactly three things: validate input, call a service,
return a response. No business logic lives here.

WebSocket endpoint: ``/api/v1/chats/ws/{session_id}``
HTTP endpoints:
  POST  /api/v1/chats/audio           — one-shot audio upload
  GET   /api/v1/conversations         — Q&A history for a session
  POST  /api/v1/documents/index       — trigger FAISS re-index (admin)
"""

import asyncio
import json
import uuid

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect, status
from fastapi.responses import JSONResponse

from app.config import settings
from app.models.error_codes import ErrorCode
from app.models.schemas.conversation import AudioUploadRequest, AudioUploadResponse
from app.services.conversation_service import get_conversation_history
from app.services.document_service import index_documents
from app.services.voice_service import process_voice_input
from app.utils.audio import base64_to_bytes
from app.utils.logger import get_logger
from app.utils.response import error_response, success_response

logger = get_logger(__name__)

router = APIRouter()

# Maximum WebSocket frame payload in bytes. Larger frames are discarded.
_MAX_WS_FRAME_BYTES = settings.max_audio_upload_bytes + 4096


# ---------------------------------------------------------------------------
# Connection manager
# ---------------------------------------------------------------------------

class _ConnectionManager:
    """Thread-safe registry of active WebSocket connections."""

    def __init__(self) -> None:
        self._connections: dict[str, WebSocket] = {}
        self._lock = asyncio.Lock()

    async def connect(self, session_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections[session_id] = websocket

    async def disconnect(self, session_id: str) -> None:
        async with self._lock:
            self._connections.pop(session_id, None)

    def get(self, session_id: str) -> WebSocket | None:
        return self._connections.get(session_id)


_manager = _ConnectionManager()


# ---------------------------------------------------------------------------
# WebSocket
# ---------------------------------------------------------------------------

@router.websocket("/chats/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str) -> None:
    """Real-time voice interaction over WebSocket.

    Validates the ``Origin`` header before accepting the connection.
    The client sends audio chunks and end-of-audio signals; the server
    streams transcription, text chunks, and audio responses back.
    """
    # Origin validation before accept()
    # SECURITY: WebSocket upgrades cannot carry CSRF tokens.
    # Compensated by: Origin header validation here before handshake.
    origin = websocket.headers.get("origin", "")
    if origin and origin not in settings.cors_origins:
        await websocket.close(code=4403, reason="Origin not allowed")
        logger.warning("WS connection rejected: invalid origin", extra={"origin": origin})
        return

    await websocket.accept()
    await _manager.connect(session_id, websocket)
    logger.info("WS connected", extra={"session_id": session_id})

    audio_buffer: list[bytes] = []
    sample_rate: int = settings.tts_sample_rate
    session_started = False

    async def send_ws(data: dict) -> None:
        """Send a JSON message to the connected client."""
        try:
            await websocket.send_text(json.dumps(data, ensure_ascii=False))
        except Exception:
            logger.warning("Failed to send WS message", extra={"session_id": session_id})

    try:
        while True:
            raw = await websocket.receive_text()

            # Enforce frame size limit
            if len(raw.encode()) > _MAX_WS_FRAME_BYTES:
                await send_ws({"type": "error", "code": ErrorCode.WS_MESSAGE_TOO_LARGE, "message": "Message too large."})
                continue

            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await send_ws({"type": "error", "code": ErrorCode.WS_INVALID_MESSAGE, "message": "Invalid JSON."})
                continue

            msg_type = msg.get("type", "")

            if msg_type == "start_session":
                session_started = True
                audio_buffer.clear()
                await send_ws({"type": "ack", "session_id": session_id, "status": "recording"})
                logger.info("WS session started", extra={"session_id": session_id})

            elif msg_type == "audio_chunk":
                if not session_started:
                    await send_ws({"type": "error", "code": ErrorCode.WS_SESSION_NOT_STARTED, "message": "Send start_session first."})
                    continue
                audio_b64 = msg.get("audio", "")
                if audio_b64:
                    try:
                        chunk_bytes = base64_to_bytes(audio_b64)
                        audio_buffer.append(chunk_bytes)
                        if msg.get("sample_rate"):
                            sample_rate = int(msg["sample_rate"])
                    except ValueError:
                        await send_ws({"type": "error", "code": ErrorCode.INVALID_AUDIO_FORMAT, "message": "Invalid base64 audio."})

            elif msg_type == "end_audio":
                if not audio_buffer:
                    await send_ws({"type": "error", "code": ErrorCode.AUDIO_TOO_SHORT, "message": "No audio received."})
                    continue
                full_audio = b"".join(audio_buffer)
                audio_buffer.clear()
                session_started = False

                # Validate size
                if len(full_audio) > settings.max_audio_upload_bytes:
                    await send_ws({"type": "error", "code": ErrorCode.FILE_TOO_LARGE, "message": "Audio too large."})
                    continue

                await process_voice_input(
                    audio_bytes=full_audio,
                    session_id=session_id,
                    send_ws=send_ws,
                )

            elif msg_type == "reset":
                audio_buffer.clear()
                session_started = False
                logger.info("WS session reset", extra={"session_id": session_id})

            else:
                await send_ws({"type": "error", "code": ErrorCode.WS_INVALID_MESSAGE, "message": f"Unknown message type: {msg_type}"})

    except WebSocketDisconnect:
        logger.info("WS disconnected", extra={"session_id": session_id})
    except Exception as exc:
        logger.error("WS unhandled error", extra={"session_id": session_id}, exc_info=True)
        try:
            await send_ws({"type": "error", "code": ErrorCode.INTERNAL_ERROR, "message": "An unexpected error occurred."})
        except Exception:
            pass
    finally:
        await _manager.disconnect(session_id)


# ---------------------------------------------------------------------------
# HTTP: one-shot audio upload
# ---------------------------------------------------------------------------

@router.post("/chats/audio")
async def upload_audio(payload: AudioUploadRequest) -> JSONResponse:
    """One-shot audio upload — returns the full answer and audio in one response.

    Useful for non-streaming clients or testing. The full pipeline runs
    synchronously (from the client's perspective) and returns when complete.
    """
    # Validate size
    raw_bytes = base64_to_bytes(payload.audio_b64)
    if len(raw_bytes) > settings.max_audio_upload_bytes:
        return error_response(ErrorCode.FILE_TOO_LARGE, "Audio file exceeds 5 MB limit.", 413)

    collected: dict = {"answer_text": "", "audio_b64": "", "sample_rate": settings.tts_sample_rate}

    async def capture(data: dict) -> None:
        if data.get("type") == "text_chunk" and not data.get("is_final"):
            collected["answer_text"] += data.get("chunk", "")
        elif data.get("type") == "audio_response":
            collected["audio_b64"] = data.get("audio", "")
            collected["sample_rate"] = data.get("sample_rate", settings.tts_sample_rate)

    session_id = payload.session_id or str(uuid.uuid4())
    await process_voice_input(raw_bytes, session_id, capture)

    response = AudioUploadResponse(
        answer_text=collected["answer_text"],
        audio_b64=collected["audio_b64"],
        sample_rate=collected["sample_rate"],
    )
    return success_response(response.model_dump())


# ---------------------------------------------------------------------------
# HTTP: conversation history
# ---------------------------------------------------------------------------

@router.get("/conversations")
async def get_conversations(session_id: str = Query(..., min_length=1, max_length=36)) -> JSONResponse:
    """Retrieve Q&A history for a session.

    Args:
        session_id: UUID identifying the client session.
    """
    records = await get_conversation_history(session_id)
    return success_response({"session_id": session_id, "records": records})


# ---------------------------------------------------------------------------
# HTTP: trigger document re-index
# ---------------------------------------------------------------------------

@router.post("/documents/index", status_code=status.HTTP_202_ACCEPTED)
async def trigger_index() -> JSONResponse:
    """Trigger a full re-index of documents in ``DOCUMENTS_DIR`` (admin endpoint)."""
    try:
        result = await index_documents()
        return success_response(result, status.HTTP_202_ACCEPTED)
    except RuntimeError as exc:
        return error_response(ErrorCode.INTERNAL_ERROR, str(exc), 503)
