import { useState } from "react";

import AppLayout from "./layouts/AppLayout.jsx";
import ChatPage from "./pages/ChatPage.jsx";
import EvaluationPage from "./pages/EvaluationPage.jsx";
import { useChat } from "./hooks/useChat.js";

export default function App() {
  const [showEvaluation, setShowEvaluation] = useState(false);
  const { clearConversation, busy } = useChat();

  function newChat() {
    if (!busy) {
      clearConversation();
      setShowEvaluation(false);
    }
  }

  return (
    <AppLayout
      onNewChat={newChat}
      onShowEvaluation={() => setShowEvaluation((current) => !current)}
      showEvaluation={showEvaluation}
    >
      {showEvaluation ? <EvaluationPage /> : <ChatPage />}
    </AppLayout>
  );
}
