import { useState } from "react";

export default function ChatInput({ busy, onSend }) {
  const [value, setValue] = useState("");

  function submit(event) {
    event.preventDefault();
    const query = value.trim();
    if (!query || busy) return;
    setValue("");
    onSend(query);
  }

  return (
    <form className="composer" onSubmit={submit}>
      <label className="sr-only" htmlFor="question">Ask your question</label>
      <textarea
        id="question"
        rows="1"
        maxLength="2000"
        placeholder="Ask a question about FinBase…"
        value={value}
        required
        onChange={(event) => {
          setValue(event.target.value);
          event.target.style.height = "auto";
          event.target.style.height = `${Math.min(event.target.scrollHeight, 120)}px`;
        }}
        onKeyDown={(event) => {
          if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            submit(event);
          }
        }}
      />
      <button id="send-button" type="submit" aria-label="Send question" disabled={busy}>
        {busy ? "…" : "↑"}
      </button>
    </form>
  );
}
