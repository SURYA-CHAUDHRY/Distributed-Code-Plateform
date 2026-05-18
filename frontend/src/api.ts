import type {
  CreateSubmissionResponse,
  SubmissionDetail,
  SubmissionListItem,
} from "./types";

const API_BASE = import.meta.env.VITE_API_URL || "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  return res.json();
}

export function createSubmission(language: string, code: string) {
  return request<CreateSubmissionResponse>("/submissions", {
    method: "POST",
    body: JSON.stringify({ language, code }),
  });
}

export function listSubmissions() {
  return request<SubmissionListItem[]>("/submissions");
}

export function getSubmission(id: string) {
  return request<SubmissionDetail>(`/submissions/${id}`);
}

export function getWebSocketUrl(submissionId: string): string {
  const base = import.meta.env.VITE_WS_URL || "/ws";
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  if (base.startsWith("ws")) {
    return `${base}?submissionId=${submissionId}`;
  }
  const host = window.location.host;
  return `${protocol}//${host}${base}?submissionId=${submissionId}`;
}
