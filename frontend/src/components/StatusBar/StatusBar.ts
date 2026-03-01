/**
 * StatusBar component — displays the current pipeline state to the user.
 *
 * Possible states: connected | disconnected | connecting | reconnecting |
 *                  recording | processing | playing | error
 */

const CSS_PATH = "/src/components/StatusBar/StatusBar.css";

const STATE_LABELS: Record<string, string> = {
  connected: "Connected",
  disconnected: "Disconnected",
  connecting: "Connecting...",
  reconnecting: "Reconnecting...",
  recording: "Recording...",
  processing: "Processing...",
  playing: "Playing response...",
  error: "Error",
  stt: "Transcribing...",
  routing: "Routing query...",
  db_query: "Querying database...",
  doc_retrieval: "Searching knowledge base...",
  web_search: "Searching the web...",
  answering: "Generating answer...",
  tts: "Synthesising audio...",
};

export class StatusBar {
  private _container: HTMLElement;
  private _bar: HTMLElement | null = null;
  private _textEl: HTMLElement | null = null;

  constructor(container: HTMLElement) {
    this._container = container;
    this._injectStyles();
    this._render();
  }

  private _injectStyles(): void {
    if (document.querySelector(`link[data-component="StatusBar"]`)) return;
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = CSS_PATH;
    link.dataset["component"] = "StatusBar";
    document.head.appendChild(link);
  }

  private _render(): void {
    this._container.innerHTML = `
      <div class="status-bar" id="status-bar">
        <span class="status-indicator" id="status-indicator"></span>
        <span class="status-text" id="status-text">Connecting...</span>
      </div>`;
    this._bar = this._container.querySelector("#status-bar");
    this._textEl = this._container.querySelector("#status-text");
  }

  /**
   * Update the displayed status.
   *
   * @param state - A state key from STATE_LABELS (e.g. ``'recording'``).
   * @param message - Optional override message; defaults to the label for ``state``.
   */
  update(state: string, message?: string): void {
    if (!this._bar || !this._textEl) return;
    this._bar.dataset["state"] = state;
    this._textEl.textContent = message ?? STATE_LABELS[state] ?? state;
  }
}
