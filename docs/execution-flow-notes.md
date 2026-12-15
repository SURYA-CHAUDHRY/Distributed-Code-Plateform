# Execution Flow Notes

How a "Run Code" click travels through the system — from the browser, through
the queue, into a sandbox — and how the result gets back to the screen.

![Code Execution Flow](process-flow.png)

## Overview

The system is **asynchronous**: the API accepts a submission, stores it, and
puts it on a queue, then returns immediately. A worker picks the job up
later, runs it in an isolated Docker container, stores the result, and pushes
real-time updates to the browser over WebSocket.

In one line: **API accepts and remembers, RabbitMQ queues, Worker executes
in Docker, MongoDB stores, Redis notifies, WebSocket delivers.**

## Step by step (follows the diagram, 1–10)

### 1 · Browser UI — send the code

- User writes code in the Monaco editor and clicks **Run Code**.
- Frontend sets status `QUEUED`, pops up the (initially empty) output panel,
  and sends `POST /api/submissions {language, code}`.
- As soon as the API responds with a `submissionId`, the frontend opens a
  WebSocket connection for that submission and waits for live updates.

### 2 · nginx — route the request

- Single public entry point (port 80).
- `/api/*` → API service (prefix `/api` stripped), `/ws` → WebSocket service
  (with upgrade headers), everything else → frontend.

### 3 · API Service — validate, save, return

- Validates the language (`python`, `javascript`, `java`, `cpp`) and code
  size (non-empty, ≤ 32 KB).
- Inserts a submission document into **MongoDB** with status `QUEUED`.
- Returns `{submissionId, status: QUEUED}` immediately — it never executes
  code itself.

### 4 · RabbitMQ — publish the job to the queue

- Publishes a persistent JSON message `{submissionId, language, code}` to
  the durable `code_jobs` queue.
- The queue decouples the API from execution: jobs survive restarts and load
  spikes simply wait in the queue instead of overloading the API.

### 5 · Worker Service — consume one job

- Consumes with `prefetch_count=1`: one job at a time per worker process.
  The message is only acknowledged after processing finishes, so a crash
  causes redelivery.
- Marks the submission `RUNNING` in MongoDB and publishes a `RUNNING` event
  to Redis.

### 6 · Docker Sandbox — execute the code

- Creates a **new ephemeral container per submission** from the language
  image (Python slim, Node alpine, Temurin JDK, GCC).
- Sandbox limits: no network, 256 MB memory, 0.5 CPU, 64 PIDs, read-only
  filesystem, 10-second execution timeout.
- Python/JavaScript: source is streamed to the interpreter via stdin
  (`python -u -`, `node -`). Java/C++: source files are written into the
  container, compiled (`javac`, `g++ -std=c++17`), then run.
- Output is truncated at 64 KB; the container is force-removed afterwards.

### 7 · Worker → MongoDB — save the final result

- Maps the outcome to a terminal status: exit code 0 → `COMPLETED`,
  error/non-zero → `FAILED`, timeout → `TIMEOUT`.
- Stores `stdout`, `stderr`, `exitCode`, and `error` on the submission
  document. MongoDB is the source of truth / permanent history.

### 8 · Worker → Redis — publish the event

- Publishes the status event to the pub/sub channel `submission:<id>`.
- Redis is only the notification layer — events are fire-and-forget and
  nothing is retained.

### 9 · WebSocket Service — forward to the browser

- On connect, first sends the current MongoDB state (snapshot) so no update
  is missed, then subscribes to the submission's Redis channel and forwards
  every event.
- Sends a `ping` heartbeat every 30 seconds; closes the connection after a
  terminal status.

### 10 · Browser — update the UI

- Updates the status badge (Queued → Running → Completed/Failed/Timeout)
  and the output panel contents as events arrive.
- Terminal status ends the "running" state; the WebSocket connection closes.

## Status lifecycle

```
QUEUED ──▶ RUNNING ──▶ COMPLETED   (exit code 0)
                      ──▶ FAILED     (non-zero exit / execution error)
                      ──▶ TIMEOUT    (exceeded 10s)
```

## Services and APIs

### API Service — `api-service` (FastAPI, port 8000)

The only REST API. Accepts submissions and reads them back; never executes.

| Endpoint | Description |
|---|---|
| `GET /health` | Liveness check |
| `POST /submissions` | Validate → save `QUEUED` to MongoDB → publish job to RabbitMQ → return `submissionId` |
| `GET /submissions/{id}` | Fetch one submission with code, status, and result |
| `GET /submissions` | List latest 50 submissions (id, language, status, timestamps) |

### WebSocket Service — `websocket-service` (port 8001)

| Endpoint | Description |
|---|---|
| `GET /health` | Liveness check |
| `WS /ws?submissionId=<id>` | Live status/output stream for one submission |

### nginx (port 80)

| Route | Destination |
|---|---|
| `/api/*` | `api-service:8000` (prefix stripped) |
| `/ws` | `websocket-service:8001` (upgrade) |
| `/*` | `frontend:80` (static UI) |

### Internal connections (no HTTP API)

| Connection | Role |
|---|---|
| API → MongoDB | Insert submissions (`QUEUED`) |
| API → RabbitMQ | Publish jobs to `code_jobs` |
| Worker → RabbitMQ | Consume jobs, one at a time |
| Worker → Docker Engine (`/var/run/docker.sock`) | Create/run/remove sandbox containers |
| Worker → MongoDB | Update status + result |
| Worker → Redis | Publish status events |
| WebSocket → MongoDB | Read snapshot on connect |
| WebSocket ↔ Redis | Subscribe to `submission:<id>`, forward events |
| Browser ↔ WebSocket | Live updates after `POST /submissions` |

## Data stores — who owns what

| Store | Role | Lifespan |
|---|---|---|
| MongoDB | Source of truth: every submission's code, status, output, timestamps | Permanent history |
| RabbitMQ (`code_jobs`) | Durable job queue between API and Worker | Until consumed; survives restarts (durable queue + persistent messages) |
| Redis pub/sub | Real-time notification fan-out (`submission:<id>` channels) | Ephemeral — missed events are recovered from the MongoDB snapshot |

## Sandbox limits

| Limit | Value |
|---|---|
| Network | none |
| Memory | 256 MB |
| CPU | 0.5 cores |
| PIDs | 64 |
| Filesystem | read-only (+ tmpfs `/tmp` where applicable) |
| Execution timeout | 10 s |
| Max code size | 32 KB |
| Max output size | 64 KB (truncated) |

## Language execution modes

| Language | Image | How it runs |
|---|---|---|
| Python | `codeplatform-python` | Source piped to `python -u -` stdin |
| JavaScript | `codeplatform-node` | Source piped to `node -` stdin |
| Java | `codeplatform-java` | `javac Main.java`, then `java Main` |
| C++ | `codeplatform-cpp` | `g++ -std=c++17`, then `./main` |

> Note: programs currently receive **no user stdin input** — for Python/JS
> the stdin stream carries the program source itself. Adding an input box
> would require running those languages from files instead (see
> "Possible improvements").

## Key files

| Area | Files |
|---|---|
| Frontend run flow | `frontend/src/App.tsx`, `frontend/src/api.ts`, `frontend/src/components/LanguageSelector.tsx`, `frontend/src/components/OutputPanel.tsx` |
| Routing | `nginx/nginx.conf` |
| API service | `api-service/app/main.py`, `schemas.py`, `database.py`, `queue.py`, `languages.py` |
| Worker service | `worker-service/app/main.py`, `executor.py`, `languages.py`, `redis_pub.py`, `database.py` |
| WebSocket service | `websocket-service/app/main.py`, `database.py`, `schemas.py` |
| Execution images | `execution-images/{python,javascript,java,cpp}/Dockerfile` |
| Shared contracts | `docs/CONTRACTS.md` |

## Possible improvements

- **Scale workers**: run multiple worker replicas; RabbitMQ load-balances
  and each worker still processes one job at a time safely.
- **Stream output live**: today only `RUNNING` and the final result are
  sent; streaming stdout line-by-line would feel more responsive.
- **Warm sandbox pool**: per-run container creation adds cold-start latency;
  pre-started sandboxes (or gVisor/Firecracker at larger scale) would help.
- **Smaller queue messages**: send only `submissionId` and let the worker
  fetch the code from MongoDB instead of duplicating it in the queue.
- **User stdin input**: switch Python/JS to file-based execution and feed
  user input via a redirected file (previously implemented and reverted).
- **Before public deploy**: add authentication and per-user rate limiting —
  currently anyone who can reach the API can submit code.
