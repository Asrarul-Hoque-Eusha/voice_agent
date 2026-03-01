/**
 * AudioPlayerService — decodes base64 WAV and plays it via the Web Audio API.
 *
 * Events emitted:
 *  - ``playbackStart``
 *  - ``playbackEnd``
 *  - ``error`` { detail: { message: string } }
 */

import { base64ToArrayBuffer } from "@/utils/audio";

export class AudioPlayerService extends EventTarget {
  private _audioContext: AudioContext | null = null;
  private _currentSource: AudioBufferSourceNode | null = null;
  private _isPlaying = false;

  get isPlaying(): boolean {
    return this._isPlaying;
  }

  /**
   * Decode a base64 WAV string and play it via the Web Audio API.
   *
   * @param base64Wav - Base64-encoded WAV audio data.
   * @param sampleRate - Sample rate hint (informational; decoding uses embedded WAV header).
   */
  async playFromBase64(base64Wav: string, _sampleRate: number): Promise<void> {
    this.stop(); // stop any currently playing audio

    try {
      const arrayBuffer = base64ToArrayBuffer(base64Wav);

      if (!this._audioContext || this._audioContext.state === "closed") {
        this._audioContext = new AudioContext();
      }

      const audioBuffer = await this._audioContext.decodeAudioData(arrayBuffer);

      this._currentSource = this._audioContext.createBufferSource();
      this._currentSource.buffer = audioBuffer;
      this._currentSource.connect(this._audioContext.destination);

      this._isPlaying = true;
      this.dispatchEvent(new CustomEvent("playbackStart"));

      this._currentSource.onended = () => {
        this._isPlaying = false;
        this._currentSource = null;
        this.dispatchEvent(new CustomEvent("playbackEnd"));
      };

      this._currentSource.start(0);
    } catch (err) {
      this._isPlaying = false;
      const message = err instanceof Error ? err.message : "Unknown playback error";
      this.dispatchEvent(new CustomEvent("error", { detail: { message } }));
      console.error("[AudioPlayerService]", err);
    }
  }

  /**
   * Stop any currently playing audio immediately.
   */
  stop(): void {
    if (this._currentSource) {
      this._currentSource.onended = null;
      try {
        this._currentSource.stop();
      } catch {
        // Ignore — already stopped
      }
      this._currentSource = null;
    }
    this._isPlaying = false;
  }
}
