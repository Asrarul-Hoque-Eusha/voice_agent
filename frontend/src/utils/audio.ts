/**
 * Pure stateless audio helpers for PCM ↔ base64 conversion.
 *
 * These utilities run in the browser and produce the exact PCM format
 * expected by the Google STT backend (16-bit, 16 kHz, mono).
 */

/**
 * Encode a Float32Array of audio samples to a base64 PCM string.
 *
 * Converts float samples (-1.0…1.0) to 16-bit signed integer PCM and
 * base64-encodes the result for JSON transport.
 *
 * @param samples - Float32 audio samples from the Web Audio API.
 * @returns Base64-encoded 16-bit PCM string.
 */
export function float32ToBase64Pcm(samples: Float32Array): string {
  const buffer = new ArrayBuffer(samples.length * 2);
  const view = new DataView(buffer);
  for (let i = 0; i < samples.length; i++) {
    const clamped = Math.max(-1, Math.min(1, samples[i] ?? 0));
    view.setInt16(i * 2, clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff, true);
  }
  return arrayBufferToBase64(buffer);
}

/**
 * Convert an ArrayBuffer to a base64 string.
 *
 * @param buffer - Raw binary data.
 * @returns Base64-encoded string.
 */
export function arrayBufferToBase64(buffer: ArrayBuffer): string {
  const bytes = new Uint8Array(buffer);
  let binary = "";
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i]!);
  }
  return btoa(binary);
}

/**
 * Decode a base64 string to an ArrayBuffer.
 *
 * @param base64 - Base64-encoded string.
 * @returns Decoded ArrayBuffer.
 */
export function base64ToArrayBuffer(base64: string): ArrayBuffer {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes.buffer;
}

/**
 * Resample a Float32Array from ``sourceSampleRate`` to ``targetSampleRate``.
 *
 * Uses linear interpolation — sufficient for voice audio downsampling.
 *
 * @param samples - Input audio samples.
 * @param sourceSampleRate - Original sample rate in Hz.
 * @param targetSampleRate - Desired output sample rate in Hz.
 * @returns Resampled Float32Array.
 */
export function resample(
  samples: Float32Array,
  sourceSampleRate: number,
  targetSampleRate: number
): Float32Array {
  if (sourceSampleRate === targetSampleRate) return samples;

  const ratio = sourceSampleRate / targetSampleRate;
  const newLength = Math.ceil(samples.length / ratio);
  const result = new Float32Array(newLength);

  for (let i = 0; i < newLength; i++) {
    const srcIndex = i * ratio;
    const lo = Math.floor(srcIndex);
    const hi = Math.min(lo + 1, samples.length - 1);
    const t = srcIndex - lo;
    result[i] = (samples[lo] ?? 0) * (1 - t) + (samples[hi] ?? 0) * t;
  }

  return result;
}
