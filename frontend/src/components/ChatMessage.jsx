import { useState } from "react";

import { submitFeedback } from "../services/api.js";
import SourceList from "./SourceList.jsx";

export default function ChatMessage({ message }) {
  const [feedback, setFeedback] = useState("");
  const isUser = message.role === "user";

  async function rateAnswer(rating) {
    try {
      await submitFeedback(rating);
      setFeedback("Thanks for your feedback.");
    } catch (error) {
      setFeedback(`Feedback could not be saved: ${error.message}`);
    }
  }

  return (
    <article className={`message ${isUser ? "user" : "assistant"}`}>
      <div className="avatar">{isUser ? "Y" : "F"}</div>
      <div className="message-body">
        <div className="message-label">{isUser ? "You" : "FinBase Assistant"}</div>
        <div className="message-text">{message.content || (message.streaming ? "…" : "")}</div>
        {!isUser && !message.streaming && !message.failed && message.content && (
          <>
            <SourceList sources={message.sources} />
            {message.sources?.length > 0 && (
              <div className="answer-meta">
                Confidence {Math.round(message.confidence * 100)}% · retrieval {message.retrieval_ms} ms
                {message.cached ? " · cached" : ""}
              </div>
            )}
            <div className="feedback-row">
              <button type="button" onClick={() => rateAnswer(5)} aria-label="Helpful answer">Helpful</button>
              <button type="button" onClick={() => rateAnswer(1)} aria-label="Unhelpful answer">Not helpful</button>
              {feedback && <span>{feedback}</span>}
            </div>
          </>
        )}
      </div>
    </article>
  );
}
