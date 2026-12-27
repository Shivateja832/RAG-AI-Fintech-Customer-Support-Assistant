import { createContext, useCallback, useMemo, useState } from "react";

import { streamChat } from "../services/api.js";

export const ChatContext = createContext(null);

export function ChatProvider({ children }) {
  const [messages, setMessages] = useState([]);
  const [busy, setBusy] = useState(false);

  const clearConversation = useCallback(() => {
    if (!busy) setMessages([]);
  }, [busy]);

  const sendMessage = useCallback(async (rawQuery) => {
    const query = rawQuery.trim();
    if (!query || busy) return;
    const conversation = messages;
    const answerId = crypto.randomUUID();
    setBusy(true);
    setMessages((current) => [
      ...current,
      { id: crypto.randomUUID(), role: "user", content: query },
      { id: answerId, role: "assistant", content: "", streaming: true },
    ]);
    try {
      const history = conversation.map(({ role, content }) => ({ role, content }));
      const result = await streamChat(query, history, (text) => {
        setMessages((current) =>
          current.map((message) =>
            message.id === answerId ? { ...message, content: message.content + text } : message,
          ),
        );
      });
      setMessages((current) =>
        current.map((message) =>
          message.id === answerId ? { ...message, ...result, streaming: false } : message,
        ),
      );
    } catch (error) {
      setMessages((current) =>
        current.map((message) =>
          message.id === answerId
            ? {
                ...message,
                content: `Sorry, I couldn't complete that request. ${error.message}`,
                streaming: false,
                failed: true,
              }
            : message,
        ),
      );
    } finally {
      setBusy(false);
    }
  }, [busy, messages]);

  const value = useMemo(
    () => ({ messages, busy, sendMessage, clearConversation }),
    [messages, busy, sendMessage, clearConversation],
  );
  return <ChatContext.Provider value={value}>{children}</ChatContext.Provider>;
}
