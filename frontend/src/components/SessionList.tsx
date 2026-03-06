import React from "react";

import type { ChatSession } from "../pages/Dashboard";
import { api } from "../api/client";

type Props = {
  sessions: ChatSession[];
  selectedId: string | null;
  onSelect: (session: ChatSession) => void;
  onDeleted: () => void;
};

export function SessionList({ sessions, selectedId, onSelect, onDeleted }: Props) {
  const handleDelete = async (sessionId: string) => {
    await api.delete(`/sessions/${sessionId}`);
    onDeleted();
  };

  return (
    <div className="session-list">
      {sessions.length === 0 ? (
        <p className="muted">No previous sessions.</p>
      ) : (
        sessions.map((session) => (
          <div
            key={session.id}
            className={
              session.id === selectedId ? "session-item session-item--active" : "session-item"
            }
          >
            <button
              type="button"
              className="session-title"
              onClick={() => onSelect(session)}
            >
              📝 {session.title}
            </button>
            <button
              type="button"
              className="session-delete"
              onClick={() => handleDelete(session.id)}
            >
              🗑️
            </button>
          </div>
        ))
      )}
    </div>
  );
}

