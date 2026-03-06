import React, { useState } from "react";

import { api } from "../api/client";
import type { ChatMessage, ChatSession } from "../pages/Dashboard";

type Props = {
  session: ChatSession;
  thread: { session: ChatSession; messages: ChatMessage[] };
  onNewMessage: () => Promise<void> | void;
};

export function ChatPanel({ thread, onNewMessage }: Props) {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;
    setError(null);
    setLoading(true);
    try {
      await api.post(`/sessions/${thread.session.id}/chat`, {
        question
      });
      setQuestion("");
      await onNewMessage();
    } catch (err) {
      setError("Failed to send message. Please try again.");
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="panel">
      <h2>Follow-up Questions</h2>
      <div className="chat-history">
        {thread.messages
          .filter((m) => m.role !== "system")
          .map((message) => (
            <div
              key={message.id}
              className={
                message.role === "user" ? "chat-message chat-message--user" : "chat-message"
              }
            >
              <div className="chat-message-role">
                {message.role === "user" ? "You" : "AI"}
              </div>
              <div className="chat-message-content">{message.content}</div>
            </div>
          ))}
      </div>
      <form onSubmit={handleSend} className="chat-input-row">
        <input
          type="text"
          placeholder="Ask a follow-up question about the report..."
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button type="submit" disabled={loading}>
          {loading ? "Sending..." : "Send"}
        </button>
      </form>
      {error && <p className="error-text">{error}</p>}
    </section>
  );
}

