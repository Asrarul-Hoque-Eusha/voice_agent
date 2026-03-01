/**
 * AppController — the application entry point.
 *
 * Responsibilities (and ONLY these):
 *  - Instantiate all services and components.
 *  - Wire services to components via event listeners.
 *  - Route WebSocket events to the correct component methods.
 *
 * No business logic lives here. Components communicate via events; this
 * controller connects those events to service calls and vice-versa.
 */

import { AudioPlayer } from "@/components/AudioPlayer/AudioPlayer";
import { ChatWindow } from "@/components/ChatWindow/ChatWindow";
import { MicRecorder } from "@/components/MicRecorder/MicRecorder";
import { StatusBar } from "@/components/StatusBar/StatusBar";
import { AudioPlayerService } from "@/services/AudioPlayerService";
import { AudioRecorderService } from "@/services/AudioRecorderService";
import { WebSocketService } from "@/services/WebSocketService";
import type {
  AudioResponseMessage,
  ErrorMessage,
  StatusMessage,
  TextChunkMessage,
  TranscriptionMessage,
} from "@/types/api";

// Generate a stable session ID for this browser session.
const SESSION_ID =
  sessionStorage.getItem("voice_agent_session_id") ??
  (() => {
    const id = crypto.randomUUID();
    sessionStorage.setItem("voice_agent_session_id", id);
    return id;
  })();

// ---------------------------------------------------------------------------
// Instantiate services
// ---------------------------------------------------------------------------

const wsService = new WebSocketService(SESSION_ID);
const recorderService = new AudioRecorderService();
const playerService = new AudioPlayerService();

// ---------------------------------------------------------------------------
// Mount components
// ---------------------------------------------------------------------------

const statusBar = new StatusBar(
  document.getElementById("status-bar-container") as HTMLElement
);
const chatWindow = new ChatWindow(
  document.getElementById("chat-window-container") as HTMLElement
);
const micRecorder = new MicRecorder(
  document.getElementById("mic-recorder-container") as HTMLElement
);
const audioPlayer = new AudioPlayer(
  document.getElementById("audio-player-container") as HTMLElement
);

// ---------------------------------------------------------------------------
// Wire WebSocket → components
// ---------------------------------------------------------------------------

wsService.addEventListener("connectionStateChange", (e: Event) => {
  const { state } = (e as CustomEvent<{ state: string }>).detail;
  statusBar.update(state);
  if (state === "connected" || state === "reconnecting") {
    micRecorder.setDisabled(state !== "connected");
  }
});

wsService.addEventListener("reconnectFailed", () => {
  statusBar.update("disconnected", "Connection lost — please reload");
  micRecorder.setDisabled(true);
});

wsService.addEventListener("transcription", (e: Event) => {
  const msg = (e as CustomEvent<TranscriptionMessage>).detail;
  chatWindow.appendUserMessage(msg.text);
  chatWindow.startBotMessage();
});

wsService.addEventListener("text_chunk", (e: Event) => {
  const msg = (e as CustomEvent<TextChunkMessage>).detail;
  if (msg.is_final) {
    chatWindow.finaliseBotMessage();
  } else {
    chatWindow.appendBotChunk(msg.chunk);
  }
});

wsService.addEventListener("audio_response", (e: Event) => {
  const msg = (e as CustomEvent<AudioResponseMessage>).detail;
  audioPlayer.setPlaying(true);
  statusBar.update("playing");
  micRecorder.setDisabled(true);

  playerService
    .playFromBase64(msg.audio, msg.sample_rate)
    .catch((err: unknown) => {
      const message = err instanceof Error ? err.message : "Playback failed";
      statusBar.update("error", message);
    });
});

wsService.addEventListener("status", (e: Event) => {
  const msg = (e as CustomEvent<StatusMessage>).detail;
  statusBar.update(msg.step, msg.message);
});

wsService.addEventListener("error", (e: Event) => {
  const msg = (e as CustomEvent<ErrorMessage>).detail;
  statusBar.update("error", msg.message);
  micRecorder.reset();
  micRecorder.setDisabled(false);
});

// ---------------------------------------------------------------------------
// Wire playback events → components
// ---------------------------------------------------------------------------

playerService.addEventListener("playbackEnd", () => {
  audioPlayer.setPlaying(false);
  statusBar.update("connected");
  micRecorder.setDisabled(false);
});

playerService.addEventListener("error", (e: Event) => {
  const { message } = (e as CustomEvent<{ message: string }>).detail;
  statusBar.update("error", `Playback error: ${message}`);
  audioPlayer.setPlaying(false);
  micRecorder.setDisabled(false);
});

// ---------------------------------------------------------------------------
// Wire MicRecorder → AudioRecorderService → WebSocketService
// ---------------------------------------------------------------------------

micRecorder.addEventListener("recordingStart", async () => {
  statusBar.update("recording");
  wsService.sendStartSession();

  try {
    await recorderService.startRecording();
  } catch {
    statusBar.update("error", "Microphone access denied.");
    micRecorder.reset();
  }
});

recorderService.addEventListener("audioChunk", (e: Event) => {
  const { audioBase64, sampleRate } = (
    e as CustomEvent<{ audioBase64: string; sampleRate: number }>
  ).detail;
  wsService.sendAudioChunk(audioBase64, sampleRate);
});

micRecorder.addEventListener("recordingStop", async () => {
  statusBar.update("processing");
  micRecorder.setDisabled(true);
  await recorderService.stopRecording();
  wsService.sendEndAudio();
});

recorderService.addEventListener("error", (e: Event) => {
  const { message } = (e as CustomEvent<{ message: string }>).detail;
  statusBar.update("error", message);
  micRecorder.reset();
});

// ---------------------------------------------------------------------------
// Start
// ---------------------------------------------------------------------------

wsService.connect();
