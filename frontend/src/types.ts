export type SubmissionStatus =
  | "QUEUED"
  | "RUNNING"
  | "COMPLETED"
  | "FAILED"
  | "TIMEOUT";

export interface SubmissionEvent {
  submissionId?: string;
  status: SubmissionStatus;
  stdout?: string | null;
  stderr?: string | null;
  exitCode?: number | null;
  error?: string | null;
  type?: "ping";
}

export type { LanguageId } from "./languages";

export interface CreateSubmissionResponse {
  submissionId: string;
  status: SubmissionStatus;
}

export interface SubmissionListItem {
  submissionId: string;
  language: string;
  status: SubmissionStatus;
  createdAt: string;
  updatedAt: string;
}

export interface SubmissionDetail {
  submissionId: string;
  language: string;
  code: string;
  status: SubmissionStatus;
  stdout?: string | null;
  stderr?: string | null;
  exitCode?: number | null;
  error?: string | null;
  createdAt: string;
  updatedAt: string;
}
