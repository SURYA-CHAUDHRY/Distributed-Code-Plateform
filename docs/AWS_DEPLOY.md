# AWS EC2 Deployment Guide

Deploy the Distributed Code Execution Platform on a single EC2 instance using Docker Compose.

## Prerequisites

- AWS account
- Domain name (optional, for TLS)
- SSH key pair

## 1. Launch EC2 instance

| Setting | Recommendation |
|---------|----------------|
| AMI | Ubuntu 24.04 LTS |
| Instance type | `t3.large` (2 vCPU, 8 GB RAM) recommended; `t3.medium` (2 vCPU, 4 GB) is a bare minimum for light/demo use |
| Storage | 40 GB gp3 |
| Security group | Inbound: 22 (SSH, your IP only), 80, 443 |

> ⚠️ The stack also publishes ports 8000 (API), 8001 (WebSocket), and 15672
> (RabbitMQ management) on the host for local debugging. **Do not open them
> in the security group** — externally only nginx (80/443) is needed; the
> API/WebSocket are reached through it. Keep 15672 closed in particular.

> Note: deploy on EC2 (or ECS on EC2), not Fargate — `worker-service`
> mounts the host Docker socket (`/var/run/docker.sock`) to spawn sandbox
> containers, which Fargate cannot do.

## 2. Install Docker on EC2

```bash
ssh -i your-key.pem ubuntu@<EC2_PUBLIC_IP>

sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg

sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

sudo usermod -aG docker ubuntu
newgrp docker
```

## 3. Deploy application

```bash
git clone https://github.com/SURYA-CHAUDHRY/Distributed-Code-Plateform.git code-platform
cd code-platform

cp .env.example .env
# Defaults work for single-host compose (service URIs are overridden to
# Docker DNS names in docker-compose.yml).

# Build the per-language sandbox images the worker spawns via the host
# Docker socket (codeplatform-python/node/java/cpp). REQUIRED on a fresh
# host — `docker compose up` alone does not create these.
./scripts/build-images.sh

# Start stack
docker compose up -d --build

# Scale workers (optional)
docker compose up -d --scale worker-service=3
```

Verify: open `http://<EC2_PUBLIC_IP>` and run `print("Hello")`.

## 4. TLS with Let's Encrypt (optional)

Install Certbot on the host and mount certificates into nginx, or use a reverse proxy (Caddy/Traefik).

Example with Certbot standalone (stop nginx briefly):

```bash
sudo apt install certbot
sudo certbot certonly --standalone -d yourdomain.com

# Update nginx to listen 443 with ssl_certificate paths
```

## 5. Security hardening

- Restrict SSH to your IP in the security group
- Keep ports 8000, 8001, and 15672 closed in the security group (see Step 1)
- Only `worker-service` mounts `/var/run/docker.sock`
- Set `EXECUTION_TIMEOUT_SEC` and `MAX_CODE_BYTES` conservatively
- For production, move MongoDB/RabbitMQ/Redis to managed services (DocumentDB, Amazon MQ, ElastiCache)

## 6. Operations

```bash
# View logs
docker compose logs -f api-service worker-service

# Restart after update
git pull
./scripts/build-images.sh   # only needed when execution-images/ changes
docker compose up -d --build

# Health checks
curl http://localhost/api/health
curl http://localhost:8001/health  # internal
```

## Architecture on EC2

```
Internet → :80 Nginx → frontend / api / websocket
                              ↓
                    worker (Docker socket) → sandbox containers
```

All infrastructure containers run on the same host for v1. Scale horizontally by adding more EC2 instances with shared MongoDB, RabbitMQ, and Redis endpoints in `.env`.
