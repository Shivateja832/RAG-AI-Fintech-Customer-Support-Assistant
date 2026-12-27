import { useEffect, useRef } from "react";

import ChatInput from "../components/ChatInput.jsx";
import ChatMessage from "../components/ChatMessage.jsx";
import { useChat } from "../hooks/useChat.js";

const SUGGESTIONS = [
  ["How long is the UPI cooling period after resetting my PIN?", "UPI payment limits"],
  ["Does the digital savings account require a minimum balance?", "Savings account balance"],
  ["What cashback does the FinBase Neo credit card provide?", "Credit card rewards"],
  ["How long does minimum KYC remain valid?", "KYC requirements"],
];

export default function ChatPage() {
  const { messages, busy, sendMessage } = useChat();
  const messagesEnd = useRef(null);

  useEffect(() => {
    messagesEnd.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages]);

  return (
    <section className="chat-panel">
      {messages.length === 0 && (
        <div className="welcome">
          <div className="welcome-mark">F</div>
          <p className="eyebrow">FINBASE CUSTOMER CARE</p>
          <h1>How can I help you today?</h1>
          <p className="welcome-subtitle">
            Ask about accounts, cards, payments, loans, deposits, or KYC. Answers are grounded in the
            supplied FinBase documents.
          </p>
          <div className="suggestions">
            {SUGGESTIONS.map(([query, label]) => (
              <button className="suggestion" type="button" key={label} onClick={() => sendMessage(query)}>
                <span>↗</span>{label}
              </button>
            ))}
          </div>
        </div>
      )}
      {messages.length > 0 && (
        <div className="messages" aria-live="polite">
          {messages.map((message) => <ChatMessage key={message.id} message={message} />)}
          <div ref={messagesEnd} />
        </div>
      )}
      <div className="composer-wrap">
        <ChatInput busy={busy} onSend={sendMessage} />
        <p className="disclaimer">
          FinBase Support uses the supplied documents only. Verify important financial decisions with official support.
        </p>
      </div>
    </section>
  );
}
