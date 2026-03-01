/**
 * WebSocketService — manages the WebSocket lifecycle.
 *
 * Responsibilities:
 *  - Establish and maintain the WS connection with exponential-backoff reconnect.
 *  - Validate all incoming messages via Zod before dispatching them as typed events.
 *  - Provide typed send methods for each client→server message type.
 *  - Enforce an incoming message size limit (discards and logs oversized messages).
 *
 * Communicates exclusively via CustomEvent / EventTarget — no direct
 * component dependencies.
 */

import { config } from "@/config";
import type { ClientMessage, WSMessage } from "@/types/api";
import { WSMessageSchema } from "@/types/api";
import { ConnectionState } from "@/types/app";

const MAX_INCOMING_BYTES = 10 * 1024 * 1024; // 10 MB

export class WebSocketService extends EventTarget {
  private _ws: WebSocket | null = null;
  private _sessionId: string;
  private _reconnectAttempts = 0;
  private _reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private _state: ConnectionState = ConnectionState.Disconnected;
  private _sequence = 0;

  constructor(sessionId: string) {
    super();
    this._sessionId = sessionId;
  }

  get state(): ConnectionState {
    return this._state;
  }

  get sessionId(): string {
    return this._sessionId;
  }

  // ---------------------------------------------------------------------------
  // Connection management
  // ---------------------------------------------------------------------------

  connect(): void {
    if (this._ws && this._ws.readyState === WebSocket.OPEN) return;
    this._setState(ConnectionState.Connecting);

    const url = `${config.wsUrl}/${this._sessionId}`;
    this._ws = new WebSocket(url);

    this._ws.addEventListener("open", () => {
      this._reconnectAttempts = 0;
      this._setState(ConnectionState.Connected);
    });

    this._ws.addEventListener("message", (event: MessageEvent) => {
      this._handleMessage(event);
    });

    this._ws.addEventListener("close", () => {
      this._ws = null;
      this._scheduleReconnect();
    });

    this._ws.addEventListener("error", () => {
      // The 'close' event fires immediately after, so we just log here.
      console.warn("[WebSocketService] WebSocket error");
    });
  }

  disconnect(): void {
    this._clearReconnectTimer();
    this._reconnectAttempts = config.wsReconnectMaxAttempts; // prevent further reconnects
    this._ws?.close();
    this._ws = null;
    this._setState(ConnectionState.Disconnected);
  }

  // ---------------------------------------------------------------------------
  // Typed send methods
  // ---------------------------------------------------------------------------

  sendStartSession(): void {
    this._send({ type: "start_session", session_id: this._sessionId });
  }

  sendAudioChunk(audioBase64: string, sampleRate: number): void {
    this._sequence += 1;
    this._send({
      type: "audio_chunk",
      audio: audioBase64,
      sample_rate: sampleRate,
      sequence: this._sequence,
    });
  }

  sendEndAudio(): void {
    this._send({ type: "end_audio", session_id: this._sessionId });
  }

  sendReset(): void {
    this._sequence = 0;
    this._send({ type: "reset", session_id: this._sessionId });
  }

  // ---------------------------------------------------------------------------
  // Private helpers
  // ---------------------------------------------------------------------------

  private _send(message: ClientMessage): void {
    if (!this._ws || this._ws.readyState !== WebSocket.OPEN) {
      console.warn("[WebSocketService] Cannot send — not connected");
      return;
    }
    this._ws.send(JSON.stringify(message));
  }

  private _handleMessage(event: MessageEvent): void {
    const raw: unknown = event.data;
    if (typeof raw !== "string") return;

    // Enforce maximum incoming message size.
    if (raw.length > MAX_INCOMING_BYTES) {
      console.warn("[WebSocketService] Incoming message exceeds size limit — discarded");
      return;
    }

    let parsed: unknown;
    try {
      parsed = JSON.parse(raw);
    } catch {
      console.warn("[WebSocketService] Received non-JSON message — discarded");
      return;
    }

    const result = WSMessageSchema.safeParse(parsed);
    if (!result.success) {
      console.warn("[WebSocketService] Unknown WS message shape", result.error.flatten());
      return;
    }

    const msg: WSMessage = result.data;
    this.dispatchEvent(new CustomEvent(msg.type, { detail: msg }));
  }

  private _setState(state: ConnectionState): void {
    this._state = state;
    this.dispatchEvent(new CustomEvent("connectionStateChange", { detail: { state } }));
  }

  private _scheduleReconnect(): void {
    if (this._reconnectAttempts >= config.wsReconnectMaxAttempts) {
      this._setState(ConnectionState.Disconnected);
      this.dispatchEvent(new CustomEvent("reconnectFailed"));
      return;
    }

    this._setState(ConnectionState.Reconnecting);
    const delay = config.wsReconnectBaseDelayMs * Math.pow(2, this._reconnectAttempts);
    this._reconnectAttempts += 1;

    this._reconnectTimer = setTimeout(() => {
      this.connect();
    }, delay);
  }

  private _clearReconnectTimer(): void {
    if (this._reconnectTimer !== null) {
      clearTimeout(this._reconnectTimer);
      this._reconnectTimer = null;
    }
  }
}
