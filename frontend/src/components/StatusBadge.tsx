import type { SubmissionStatus } from "../types";

const config: Record<
  SubmissionStatus,
  { label: string; className: string }
> = {
  QUEUED: { label: "Queued", className: "bg-slate-500/20 text-slate-300" },
  RUNNING: { label: "Running…", className: "bg-amber-500/20 text-amber-300 animate-pulse" },
  COMPLETED: { label: "Completed", className: "bg-emerald-500/20 text-emerald-300" },
  FAILED: { label: "Failed", className: "bg-red-500/20 text-red-300" },
  TIMEOUT: { label: "Timeout", className: "bg-orange-500/20 text-orange-300" },
};

export function StatusBadge({ status }: { status: SubmissionStatus }) {
  const { label, className } = config[status] ?? config.QUEUED;
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${className}`}>
      {label}
    </span>
  );
}
