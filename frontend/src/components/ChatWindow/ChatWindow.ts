/**
 * ChatWindow component — renders the scrollable conversation history.
 *
 * Supports streaming: ``appendBotChunk`` appends text to the current bot
 * bubble and shows a blinking cursor until ``finaliseBotMessage`` is called.
 */

const CSS_PATH = "/src/components/ChatWindow/ChatWindow.css";

export class ChatWindow {
  private _container: HTMLElement;
  private _list: HTMLElement | null = null;
  private _currentBotBubble: HTMLElement | null = null;

  constructor(container: HTMLElement) {
    this._container = container;
    this._injectStyles();
    this._render();
  }

  private _injectStyles(): void {
    if (document.querySelector(`link[data-component="ChatWindow"]`)) return;
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = CSS_PATH;
    link.dataset["component"] = "ChatWindow";
    document.head.appendChild(link);
  }

  private _render(): void {
    this._container.innerHTML = `
      <div class="chat-window">
        <div class="message-list" id="message-list"></div>
      </div>`;
    this._list = this._container.querySelector("#message-list");
  }

  /**
   * Append a user message bubble (the transcribed question).
   *
   * Uses textContent to prevent XSS — never sets innerHTML with user data.
   *
   * @param text - Transcribed question text.
   */
  appendUserMessage(text: string): void {
    const msg = this._createMessageEl("user");
    msg.bubble.textContent = text;
    this._list?.appendChild(msg.el);
    this._scrollToBottom();
  }

  /**
   * Start a new bot bubble ready to receive streaming chunks.
   */
  startBotMessage(): void {
    const msg = this._createMessageEl("bot");
    msg.bubble.classList.add("message__bubble--streaming");
    this._currentBotBubble = msg.bubble;
    this._list?.appendChild(msg.el);
    this._scrollToBottom();
  }

  /**
   * Append a streaming text chunk to the current bot bubble.
   *
   * @param chunk - Text chunk from a ``text_chunk`` WebSocket message.
   */
  appendBotChunk(chunk: string): void {
    if (!this._currentBotBubble) {
      this.startBotMessage();
    }
    // Safe: textContent append never triggers HTML parsing.
    this._currentBotBubble!.textContent =
      (this._currentBotBubble!.textContent ?? "") + chunk;
    this._scrollToBottom();
  }

  /**
   * Remove the streaming cursor from the current bot bubble.
   */
  finaliseBotMessage(): void {
    this._currentBotBubble?.classList.remove("message__bubble--streaming");
    this._currentBotBubble = null;
  }

  private _createMessageEl(role: "user" | "bot"): {
    el: HTMLElement;
    bubble: HTMLElement;
  } {
    const el = document.createElement("div");
    el.className = `message message--${role}`;

    const label = document.createElement("span");
    label.className = "message__label";
    label.textContent = role === "user" ? "You" : "Assistant";

    const bubble = document.createElement("div");
    bubble.className = "message__bubble";

    el.appendChild(label);
    el.appendChild(bubble);
    return { el, bubble };
  }

  private _scrollToBottom(): void {
    if (this._list) {
      this._list.scrollTop = this._list.scrollHeight;
    }
  }
}
