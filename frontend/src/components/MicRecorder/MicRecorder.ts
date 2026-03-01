/**
 * MicRecorder component — microphone button with recording indicator.
 *
 * Does NOT interact with any service directly. Emits custom events:
 *  - ``recordingStart``  — when the user presses the button to begin
 *  - ``recordingStop``   — when the user presses the button to end
 *
 * AppController listens to these events and calls AudioRecorderService.
 */

const CSS_PATH = "/src/components/MicRecorder/MicRecorder.css";

export interface MicRecorderConfig {
  /** Disable the button when true (e.g. while processing). */
  disabled?: boolean;
}

export class MicRecorder extends EventTarget {
  private _container: HTMLElement;
  private _btn: HTMLButtonElement | null = null;
  private _isRecording = false;
  private _disabled = false;

  constructor(container: HTMLElement, config: MicRecorderConfig = {}) {
    super();
    this._container = container;
    this._disabled = config.disabled ?? false;
    this._injectStyles();
    this._render();
  }

  private _injectStyles(): void {
    if (document.querySelector(`link[data-component="MicRecorder"]`)) return;
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = CSS_PATH;
    link.dataset["component"] = "MicRecorder";
    document.head.appendChild(link);
  }

  private _render(): void {
    this._container.innerHTML = `
      <div class="mic-recorder">
        <button class="mic-btn" id="mic-btn" type="button"
          aria-label="Start recording" aria-pressed="false"
          ${this._disabled ? "disabled" : ""}>
          <svg class="mic-icon" viewBox="0 0 24 24" fill="none"
            stroke="currentColor" stroke-width="2"
            stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/>
            <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
            <line x1="12" y1="19" x2="12" y2="22"/>
          </svg>
        </button>
        <div class="mic-pulse" id="mic-pulse"></div>
      </div>`;

    this._btn = this._container.querySelector("#mic-btn");
    this._btn?.addEventListener("click", () => this._handleClick());
  }

  private _handleClick(): void {
    if (this._disabled) return;

    if (!this._isRecording) {
      this._isRecording = true;
      this._btn?.setAttribute("aria-pressed", "true");
      this._btn?.setAttribute("aria-label", "Stop recording");
      this.dispatchEvent(new CustomEvent("recordingStart"));
    } else {
      this._isRecording = false;
      this._btn?.setAttribute("aria-pressed", "false");
      this._btn?.setAttribute("aria-label", "Start recording");
      this.dispatchEvent(new CustomEvent("recordingStop"));
    }
  }

  /** Enable or disable the button programmatically. */
  setDisabled(disabled: boolean): void {
    this._disabled = disabled;
    if (this._btn) {
      this._btn.disabled = disabled;
    }
  }

  /** Force-reset to non-recording state (e.g. after an error). */
  reset(): void {
    this._isRecording = false;
    this._btn?.setAttribute("aria-pressed", "false");
    this._btn?.setAttribute("aria-label", "Start recording");
  }
}
