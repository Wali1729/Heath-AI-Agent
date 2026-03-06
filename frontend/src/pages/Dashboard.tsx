import React, { useEffect, useState } from "react";

import { api } from "../api/client";
import { useAuth } from "../hooks/useAuth";
import { AnalysisForm } from "../components/AnalysisForm";
import { ChatPanel } from "../components/ChatPanel";
import { SessionList } from "../components/SessionList";

export type ChatSession = {
  id: string;
  title: string;
  created_at: string;
};

export type ChatMessage = {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  created_at: string;
};

type ChatThread = {
  session: ChatSession;
  messages: ChatMessage[];
};

export function Dashboard() {
  const { user, logout } = useAuth();
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [selectedSession, setSelectedSession] = useState<ChatSession | null>(null);
  const [thread, setThread] = useState<ChatThread | null>(null);
  const [loading, setLoading] = useState(false);
  const [creating, setCreating] = useState(false);

  const loadSessions = async () => {
    const res = await api.get<ChatSession[]>("/sessions");
    setSessions(res.data);
  };

  const loadThread = async (sessionId: string) => {
    setLoading(true);
    try {
      const res = await api.get<ChatThread>(`/sessions/${sessionId}`);
      setThread(res.data);
      setSelectedSession(res.data.session);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateSession = async () => {
    setCreating(true);
    try {
      const res = await api.post<ChatSession>("/sessions", {});
      await loadSessions();
      await loadThread(res.data.id);
    } finally {
      setCreating(false);
    }
  };

  const handleRefreshThread = async () => {
    if (!selectedSession) return;
    await loadThread(selectedSession.id);
  };

  useEffect(() => {
    loadSessions().catch(console.error);
  }, []);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-header">
          <h2>💬 Chat Sessions</h2>
          <button onClick={handleCreateSession} disabled={creating}>
            {creating ? "Creating..." : "+ New Analysis Session"}
          </button>
        </div>
        <SessionList
          sessions={sessions}
          selectedId={selectedSession?.id ?? null}
          onSelect={(session) => loadThread(session.id)}
          onDeleted={async () => {
            await loadSessions();
            setThread(null);
            setSelectedSession(null);
          }}
        />
        <div className="sidebar-footer">
          <p className="user-label">Signed in as {user?.email}</p>
          <button onClick={logout}>Logout</button>
        </div>
      </aside>
      <main className="main-content">
        {selectedSession ? (
          <>
            <header className="main-header">
              <h1>📊 {selectedSession.title}</h1>
            </header>
            {loading && <p>Loading conversation...</p>}
            {thread && (
              <>
                <AnalysisForm
                  session={selectedSession}
                  onAnalyzed={handleRefreshThread}
                />
                <ChatPanel
                  session={selectedSession}
                  thread={thread}
                  onNewMessage={handleRefreshThread}
                />
              </>
            )}
          </>
        ) : (
          <div className="welcome-panel">
            <h1>🩺 Health Insights Agent</h1>
            <p>
              Start by creating a new analysis session to upload a report and get
              AI-powered insights.
            </p>
            <button onClick={handleCreateSession}>Create New Analysis Session</button>
          </div>
        )}
      </main>
    </div>
  );
}

