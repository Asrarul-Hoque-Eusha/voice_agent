/**
 * AudioPlayer component — visual indicator for TTS audio playback.
 *
 * Receives base64 WAV via the ``play`` method (called by AppController
 * when an ``audio_response`` WS message arrives) and delegates actual
 * audio decoding/playback to AudioPlayerService.
 *
 * Emits no external events — UI-only feedback component.
 */

const CSS_PATH = "/src/components/AudioPlayer/AudioPlayer.css";

export class AudioPlayer {
  private _container: HTMLElement;
  private _root: HTMLElement | null = null;
  private _label: HTMLElement | null = null;

  constructor(container: HTMLElement) {
    this._container = container;
    this._injectStyles();
    this._render();
  }

  private _injectStyles(): void {
    if (document.querySelector(`link[data-component="AudioPlayer"]`)) return;
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = CSS_PATH;
    link.dataset["component"] = "AudioPlayer";
    document.head.appendChild(link);
  }

  private _render(): void {
    this._container.innerHTML = `
      <div class="audio-player" id="audio-player" data-playing="false">
        <span class="audio-player__label" id="audio-player-label">Ready</span>
        <div class="audio-player__wave" aria-hidden="true">
          <span></span><span></span><span></span><span></span><span></span>
        </div>
      </div>`;
    this._root = this._container.querySelector("#audio-player");
    this._label = this._container.querySelector("#audio-player-label");
  }

  /** Show the playing animation. */
  setPlaying(playing: boolean): void {
    this._root?.setAttribute("data-playing", playing ? "true" : "false");
    if (this._label) {
      this._label.textContent = playing ? "Playing..." : "Ready";
    }
  }
}
