/**
 * AudioRecorderService — MediaRecorder wrapper with PCM resampling.
 *
 * Captures microphone audio, resamples to the target sample rate (16 kHz),
 * and emits base64-encoded PCM chunks via CustomEvent.
 *
 * Events emitted:
 *  - ``audioChunk``  { detail: { audioBase64: string, sampleRate: number } }
 *  - ``recordingComplete``
 *  - ``error``       { detail: { message: string } }
 */

import { resample, float32ToBase64Pcm } from "@/utils/audio";

const TARGET_SAMPLE_RATE = 16000; // Google STT expects 16 kHz mono PCM

export class AudioRecorderService extends EventTarget {
  private _stream: MediaStream | null = null;
  private _audioContext: AudioContext | null = null;
  private _processor: ScriptProcessorNode | null = null;
  private _isRecording = false;

  get isRecording(): boolean {
    return this._isRecording;
  }

  /**
   * Request microphone permission and start capturing audio chunks.
   *
   * Emits ``audioChunk`` events with base64-encoded PCM data.
   *
   * @throws If the browser denies microphone access.
   */
  async startRecording(): Promise<void> {
    if (this._isRecording) return;

    try {
      this._stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
    } catch (err) {
      this._emitError("Microphone access denied.");
      throw err;
    }

    // Use AudioContext to get raw PCM samples regardless of MediaRecorder MIME limitations.
    this._audioContext = new AudioContext();
    const sourceNode = this._audioContext.createMediaStreamSource(this._stream);
    const bufferSize = 4096;
    // ScriptProcessorNode is deprecated but universally supported.
    // AudioWorklet would be the modern alternative (out of scope for v1).
    this._processor = this._audioContext.createScriptProcessor(bufferSize, 1, 1);

    const nativeSampleRate = this._audioContext.sampleRate;

    this._processor.onaudioprocess = (e: AudioProcessingEvent) => {
      if (!this._isRecording) return;
      const inputData = e.inputBuffer.getChannelData(0);
      const resampled = resample(inputData, nativeSampleRate, TARGET_SAMPLE_RATE);
      const audioBase64 = float32ToBase64Pcm(resampled);
      this.dispatchEvent(
        new CustomEvent("audioChunk", {
          detail: { audioBase64, sampleRate: TARGET_SAMPLE_RATE },
        })
      );
    };

    sourceNode.connect(this._processor);
    this._processor.connect(this._audioContext.destination);
    this._isRecording = true;
  }

  /**
   * Stop recording and release all audio resources.
   *
   * Emits ``recordingComplete`` after teardown.
   */
  async stopRecording(): Promise<void> {
    if (!this._isRecording) return;
    this._isRecording = false;

    this._processor?.disconnect();
    this._processor = null;

    await this._audioContext?.close();
    this._audioContext = null;

    this._stream?.getTracks().forEach((t) => t.stop());
    this._stream = null;

    this.dispatchEvent(new CustomEvent("recordingComplete"));
  }

  private _emitError(message: string): void {
    this.dispatchEvent(new CustomEvent("error", { detail: { message } }));
  }
}
