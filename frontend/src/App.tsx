import Editor from "@monaco-editor/react";
import { useCallback, useEffect, useRef, useState } from "react";
import { createSubmission, getWebSocketUrl } from "./api";
import { LanguageSelector } from "./components/LanguageSelector";
import { OutputPanel } from "./components/OutputPanel";
import { StatusBadge } from "./components/StatusBadge";
import {
  DEFAULT_LANGUAGE,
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
  const [outputVisible, setOutputVisible] = useState(false);
  const [runCount, setRunCount] = useState(0);
  const wsRef = useRef<WebSocket | null>(null);

  const handleLanguageChange = (next: LanguageId) => {
    setLanguage(next);
    setCode(getLanguage(next).defaultCode);
    setStatus(null);
    setStdout("");
    setStderr("");
    setExecutionError(null);
    setOutputVisible(false);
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
    setOutputVisible(true);
    setRunCount((c) => c + 1);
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
      <header className="flex items-center justify-between px-6 py-4 border-b border-surface-border bg-surface-inset shrink-0">
        <div className="flex items-center gap-4">
          <h1 className="text-lg font-semibold tracking-tight">Code Platform</h1>
          <LanguageSelector
            value={language}
            onChange={handleLanguageChange}
            disabled={running}
          />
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

      <div className="flex flex-1 flex-col gap-4 p-4 min-h-0">
        <div className="flex-1 rounded-lg border border-surface-border overflow-hidden min-h-0">
          <Editor
            height="100%"
            language={langConfig.monacoLanguage}
            theme="codeplatform-dark"
            beforeMount={(monaco) => {
              monaco.editor.defineTheme("codeplatform-dark", {
                base: "vs-dark",
                inherit: true,
                rules: [],
                colors: {
                  "editor.background": "#0d1117",
                  "editor.lineHighlightBackground": "#161b22",
                  "editorLineNumber.foreground": "#484f58",
                  "editorLineNumber.activeForeground": "#7d8590",
                  "editorCursor.foreground": "#2f81f7",
                  "editor.selectionBackground": "#2f81f733",
                  "editor.inactiveSelectionBackground": "#2f81f71f",
                  "editorIndentGuide.background1": "#21262d",
                  "editorIndentGuide.activeBackground1": "#30363d",
                  "editorWidget.background": "#161b22",
                  "editorWidget.border": "#30363d",
                  "editorHoverWidget.background": "#161b22",
                  "editorHoverWidget.border": "#30363d",
                  "editorSuggestWidget.background": "#161b22",
                  "editorSuggestWidget.border": "#30363d",
                  "editorSuggestWidget.selectedBackground": "#2f81f726",
                },
              });
            }}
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
        {outputVisible && (
          <div key={runCount} className="output-enter h-48 shrink-0 min-h-0">
            <OutputPanel
              status={status}
              stdout={stdout}
              stderr={stderr}
              executionError={executionError}
              running={running}
            />
          </div>
        )}
      </div>
    </div>
  );
}
