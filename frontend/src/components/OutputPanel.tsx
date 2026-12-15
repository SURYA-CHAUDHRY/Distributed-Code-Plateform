import type { SubmissionStatus } from "../types";

interface OutputPanelProps {
  status: SubmissionStatus | null;
  stdout: string;
  stderr: string;
  executionError: string | null;
  running: boolean;
}

function buildErrorMessage(
  stderr: string,
  executionError: string | null,
  status: SubmissionStatus | null
): string {
  if (executionError) return executionError;
  if (stderr.trim()) return stderr;
  if (status === "TIMEOUT") return "Execution timed out.";
  if (status === "FAILED") return "Program exited with an error.";
  return "Something went wrong.";
}

export function OutputPanel({
  status,
  stdout,
  stderr,
  executionError,
  running,
}: OutputPanelProps) {
  const isSuccess = status === "COMPLETED";
  const isFailure =
    status === "FAILED" || status === "TIMEOUT" || Boolean(executionError);

  let title = "Output";
  let content = "";
  let panelClass =
    "border-surface-border bg-surface-elevated text-slate-400";

  if (running) {
    title = "Running…";
    content = "Executing your code…";
    panelClass = "border-amber-500/30 bg-amber-500/5 text-amber-200/80";
  } else if (isSuccess) {
    title = "Output";
    content = stdout.trim() || "(no output)";
    panelClass = "border-emerald-500/30 bg-emerald-500/5 text-emerald-100";
  } else if (isFailure) {
    title = "Error";
    content = buildErrorMessage(stderr, executionError, status);
    panelClass = "border-red-500/30 bg-red-500/5 text-red-200";
  } else {
    content = "Run your code to see output here.";
  }

  return (
    <div className={`flex flex-col h-full rounded-lg border overflow-hidden ${panelClass}`}>
      <div className="px-4 py-2 border-b border-inherit bg-surface/50">
        <h2 className="text-xs font-semibold uppercase tracking-wide opacity-80">
          {title}
        </h2>
      </div>
      <pre className="flex-1 p-4 overflow-auto font-mono text-sm whitespace-pre-wrap">
        {content}
      </pre>
    </div>
  );
}
