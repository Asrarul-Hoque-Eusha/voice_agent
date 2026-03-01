/**
 * WebSocket message schemas with Zod runtime validation.
 *
 * All incoming WS payloads MUST be validated through these schemas before
 * being passed to components. Components never receive raw unvalidated data.
 */

import { z } from "zod";

// ---------------------------------------------------------------------------
// Server → Client
// ---------------------------------------------------------------------------

const AckMessageSchema = z.object({
  type: z.literal("ack"),
  session_id: z.string(),
  status: z.string(),
});

const TranscriptionMessageSchema = z.object({
  type: z.literal("transcription"),
  text: z.string(),
});

const TextChunkMessageSchema = z.object({
  type: z.literal("text_chunk"),
  chunk: z.string(),
  sequence: z.number().int(),
  is_final: z.boolean(),
});

const AudioResponseMessageSchema = z.object({
  type: z.literal("audio_response"),
  audio: z.string(), // base64 WAV
  sample_rate: z.number().int().positive(),
  format: z.literal("wav"),
});

const StatusMessageSchema = z.object({
  type: z.literal("status"),
  step: z.string(),
  message: z.string(),
});

const ErrorMessageSchema = z.object({
  type: z.literal("error"),
  code: z.string(),
  message: z.string(),
});

export const WSMessageSchema = z.discriminatedUnion("type", [
  AckMessageSchema,
  TranscriptionMessageSchema,
  TextChunkMessageSchema,
  AudioResponseMessageSchema,
  StatusMessageSchema,
  ErrorMessageSchema,
]);

export type WSMessage = z.infer<typeof WSMessageSchema>;
export type AckMessage = z.infer<typeof AckMessageSchema>;
export type TranscriptionMessage = z.infer<typeof TranscriptionMessageSchema>;
export type TextChunkMessage = z.infer<typeof TextChunkMessageSchema>;
export type AudioResponseMessage = z.infer<typeof AudioResponseMessageSchema>;
export type StatusMessage = z.infer<typeof StatusMessageSchema>;
export type ErrorMessage = z.infer<typeof ErrorMessageSchema>;

// ---------------------------------------------------------------------------
// Client → Server
// ---------------------------------------------------------------------------

export interface StartSessionMessage {
  type: "start_session";
  session_id: string;
}

export interface AudioChunkMessage {
  type: "audio_chunk";
  audio: string; // base64 PCM
  sample_rate: number;
  sequence: number;
}

export interface EndAudioMessage {
  type: "end_audio";
  session_id: string;
}

export interface ResetMessage {
  type: "reset";
  session_id: string;
}

export type ClientMessage =
  | StartSessionMessage
  | AudioChunkMessage
  | EndAudioMessage
  | ResetMessage;
