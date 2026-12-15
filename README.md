# Distributed Code Execution Platform

A distributed code runner: React frontend, FastAPI API, RabbitMQ job queue, Python workers with Docker sandboxing, Redis pub/sub, and WebSocket realtime updates.

## Architecture

```
Frontend → Nginx → API (FastAPI) → RabbitMQ → Worker → Docker
                              ↓                    ↓
                           MongoDB            Redis pub/sub → WebSocket → Frontend
```

## Prerequisites

**Docker Desktop** is required (the whole stack runs in containers, including code execution).

1. Install [Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/) (Apple Silicon or Intel, matching your Mac).
2. Open **Docker Desktop** from Applications and wait until it shows **Docker is running**.
3. Verify in Terminal:

```bash
docker --version
docker compose version
```

Or run: `make check`

## Quick start

Run these commands **one at a time** (do not paste comment lines starting with `#`):

```bash
cp .env.example .env
make check
make up
```

Wait until all containers are healthy (~1–2 minutes on first run), then open the app:

```bash
open http://localhost
```

Alternative without Make:

```bash
./scripts/build-images.sh   # per-language sandbox images used by the worker
docker compose up -d --build
```

RabbitMQ management UI: http://localhost:15672 (guest/guest)

## API

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/submissions` | Submit code `{ "language": "python", "code": "..." }` |
| GET | `/api/submissions` | List recent submissions |
| GET | `/api/submissions/{id}` | Get submission by ID |
| GET | `/api/health` | Health check |

## WebSocket

Connect to `/ws?submissionId=<id>` after creating a submission. Receives status updates: `QUEUED`, `RUNNING`, `COMPLETED`, `FAILED`, `TIMEOUT`.

## Supported languages

Python, JavaScript, Java, C++

After pulling updates, rebuild execution images:

```bash
make build-images
docker compose up -d --build
```

## Scale workers

```bash
docker compose up -d --scale worker-service=3
```

## Project layout

```
frontend/           React + Vite + Tailwind + Monaco
api-service/        FastAPI REST API
worker-service/     Queue consumer + Docker execution
websocket-service/  Redis → WebSocket bridge
execution-images/   Sandbox Docker images
nginx/              Reverse proxy
```

See [docs/AWS_DEPLOY.md](docs/AWS_DEPLOY.md) for EC2 deployment.

## HTTPS certificate renewal (EC2)

Certbot's systemd timer checks twice a day and renews the certificate when it is within 30 days of expiry. Because the certificate is issued with the standalone authenticator (which needs port 80) while nginx occupies port 80, add renewal hooks once on the server so unattended renewals succeed:

```bash
sudo mkdir -p /etc/letsencrypt/renewal-hooks/pre /etc/letsencrypt/renewal-hooks/post /etc/letsencrypt/renewal-hooks/deploy
sudo tee /etc/letsencrypt/renewal-hooks/pre/stop-nginx.sh >/dev/null <<'EOF'
#!/bin/sh
cd /home/ubuntu/code-platform && docker compose stop nginx
EOF
sudo tee /etc/letsencrypt/renewal-hooks/post/start-nginx.sh >/dev/null <<'EOF'
#!/bin/sh
cd /home/ubuntu/code-platform && docker compose start nginx
EOF
sudo tee /etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh >/dev/null <<'EOF'
#!/bin/sh
cd /home/ubuntu/code-platform && docker compose exec nginx nginx -s reload
EOF
sudo chmod +x /etc/letsencrypt/renewal-hooks/pre/stop-nginx.sh /etc/letsencrypt/renewal-hooks/post/start-nginx.sh /etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh
```

Hooks run at renewal time: `pre` stops nginx (freeing port 80 for the challenge), `post` starts it again, and `deploy` reloads nginx so it picks up the renewed certificate.

Test the renewal flow safely (simulated renewal; nginx pauses for a few seconds):

```bash
sudo certbot renew --dry-run
```

Manual renewal at any time: `sudo certbot renew`

## Contracts

### Submission document (MongoDB)

- `language`, `code`, `status`, `stdout`, `stderr`, `exitCode`, `createdAt`, `updatedAt`

### Queue message (RabbitMQ)

```json
{ "submissionId": "...", "language": "python", "code": "..." }
```

### Redis event

Channel: `submission:{submissionId}`

```json
{ "submissionId": "...", "status": "RUNNING", "stdout": null, "stderr": null, "exitCode": null, "error": null }
```
