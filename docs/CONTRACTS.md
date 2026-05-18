# Data Contracts

Shared schemas used across api-service, worker-service, and websocket-service.

## SubmissionStatus

`QUEUED` | `RUNNING` | `COMPLETED` | `FAILED` | `TIMEOUT`

## MongoDB — `submissions`

| Field | Type |
|-------|------|
| `_id` | ObjectId |
| `language` | string (`python` in v1) |
| `code` | string |
| `status` | SubmissionStatus |
| `stdout` | string \| null |
| `stderr` | string \| null |
| `exitCode` | int \| null |
| `error` | string \| null |
| `createdAt` | datetime (UTC) |
| `updatedAt` | datetime (UTC) |

## RabbitMQ — `code_jobs` queue message

```json
{
  "submissionId": "674a1b2c3d4e5f6789012345",
  "language": "python",
  "code": "print('Hello')"
}
```

## Redis — channel `submission:{submissionId}`

```json
{
  "submissionId": "674a1b2c3d4e5f6789012345",
  "status": "RUNNING",
  "stdout": null,
  "stderr": null,
  "exitCode": null,
  "error": null
}
```

Terminal events include `stdout`, `stderr`, and `exitCode` when available.
