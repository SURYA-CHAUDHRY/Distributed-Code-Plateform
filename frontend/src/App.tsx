import Editor from "@monaco-editor/react";
import { useCallback, useEffect, useRef, useState } from "react";
import { createSubmission, getWebSocketUrl } from "./api";
import { OutputPanel } from "./components/OutputPanel";
import { StatusBadge } from "./components/StatusBadge";
import {
  DEFAULT_LANGUAGE,
  LANGUAGES,
  getLanguage,
  type LanguageId,
} from "./languages";
import type { SubmissionEvent, SubmissionStatus } from "./types";

export default function App() {
  const [language, setLanguage] = useState<LanguageId>(DEFAULT_LANGUAGE);
  const [code, setCode] = useState(getLanguage(DEFAULT_LANGUAGE).defaultCode);
  const [status, setStatus] = useState<SubmissionStatus | null>(null);
  const [stdout, setStdout] = useState("");
  const [stderr, setStderr] = useState("");
  const [executionError, setExecutionError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  const handleLanguageChange = (next: LanguageId) => {
    setLanguage(next);
    setCode(getLanguage(next).defaultCode);
    setStatus(null);
    setStdout("");
    setStderr("");
    setExecutionError(null);
  };

  const applyEvent = useCallback((event: SubmissionEvent) => {
    if (event.type === "ping") return;
    setStatus(event.status);
    if (event.stdout != null) setStdout(event.stdout);
    if (event.stderr != null) setStderr(event.stderr);
    if (event.error != null) setExecutionError(event.error);
    if (
      event.status === "COMPLETED" ||
      event.status === "FAILED" ||
      event.status === "TIMEOUT"
    ) {
      setRunning(false);
    }
  }, []);

  const connectWebSocket = useCallback(
    (submissionId: string) => {
      wsRef.current?.close();
      const ws = new WebSocket(getWebSocketUrl(submissionId));
      wsRef.current = ws;

      ws.onmessage = (e) => {
        const event = JSON.parse(e.data) as SubmissionEvent;
        applyEvent(event);
      };

      ws.onerror = () => {
        setError("WebSocket connection failed");
        setRunning(false);
      };

      ws.onclose = () => {
        setRunning(false);
      };
    },
    [applyEvent]
  );

  const handleRun = async () => {
    setError(null);
    setStdout("");
    setStderr("");
    setExecutionError(null);
    setRunning(true);
    setStatus("QUEUED");

    try {
      const { submissionId, status: initialStatus } = await createSubmission(
        language,
        code
      );
      setStatus(initialStatus);
      connectWebSocket(submissionId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run code");
      setRunning(false);
      setStatus(null);
    }
  };

  useEffect(() => {
    return () => wsRef.current?.close();
  }, []);

  const langConfig = getLanguage(language);

  return (
    <div className="flex h-screen flex-col overflow-hidden">
      <header className="flex items-center justify-between px-6 py-4 border-b border-surface-border bg-surface-elevated shrink-0">
        <div className="flex items-center gap-4">
          <h1 className="text-lg font-semibold tracking-tight">Code Platform</h1>
          <select
            value={language}
            onChange={(e) => handleLanguageChange(e.target.value as LanguageId)}
            disabled={running}
            className="text-sm bg-surface border border-surface-border rounded-lg px-3 py-1.5 text-gray-200 focus:outline-none focus:ring-2 focus:ring-accent disabled:opacity-50"
          >
            {LANGUAGES.map((lang) => (
              <option key={lang.id} value={lang.id}>
                {lang.label}
              </option>
            ))}
          </select>
          {status && <StatusBadge status={status} />}
        </div>
        <button
          type="button"
          onClick={handleRun}
          disabled={running}
          className="px-5 py-2 rounded-lg bg-accent hover:bg-accent-hover disabled:opacity-50 disabled:cursor-not-allowed text-sm font-semibold transition-colors"
        >
          {running ? "Running…" : "Run Code"}
        </button>
      </header>

      {error && (
        <div className="mx-6 mt-4 px-4 py-2 rounded-lg bg-red-500/10 border border-red-500/30 text-red-300 text-sm shrink-0">
          {error}
        </div>
      )}

      <div className="flex-1 grid grid-rows-2 gap-4 p-4 min-h-0">
        <div className="rounded-lg border border-surface-border overflow-hidden min-h-0">
          <Editor
            height="100%"
            language={langConfig.monacoLanguage}
            theme="vs-dark"
            value={code}
            onChange={(v) => setCode(v ?? "")}
            options={{
              minimap: { enabled: false },
              fontSize: 14,
              fontFamily: "JetBrains Mono, monospace",
              padding: { top: 12 },
              scrollBeyondLastLine: false,
            }}
          />
        </div>
        <div className="min-h-0">
          <OutputPanel
            status={status}
            stdout={stdout}
            stderr={stderr}
            executionError={executionError}
            running={running}
          />
        </div>
      </div>
    </div>
  );
}
