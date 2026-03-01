/**
 * Frontend configuration — the ONLY place import.meta.env is read.
 *
 * All other modules must import from this file; they must never call
 * import.meta.env directly.
 */
export const config = {
  wsUrl: (import.meta.env["VITE_WS_URL"] as string | undefined) ?? "ws://localhost:8000/api/v1/chats/ws",
  apiBaseUrl: (import.meta.env["VITE_API_BASE_URL"] as string | undefined) ?? "http://localhost:8000",
  audioSampleRate: Number((import.meta.env["VITE_AUDIO_SAMPLE_RATE"] as string | undefined) ?? 16000),
  wsReconnectMaxAttempts: 3,
  wsReconnectBaseDelayMs: 1000,
} as const;
