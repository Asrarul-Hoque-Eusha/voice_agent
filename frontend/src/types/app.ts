/**
 * Application-level enums shared across components and services.
 */

export enum ConnectionState {
  Disconnected = "disconnected",
  Connecting = "connecting",
  Connected = "connected",
  Reconnecting = "reconnecting",
}

export enum RecordingState {
  Idle = "idle",
  Recording = "recording",
  Processing = "processing",
}

export enum PlaybackState {
  Idle = "idle",
  Playing = "playing",
}

export enum PipelineStep {
  Stt = "stt",
  Routing = "routing",
  DbQuery = "db_query",
  DocRetrieval = "doc_retrieval",
  WebSearch = "web_search",
  Answering = "answering",
  Tts = "tts",
}
