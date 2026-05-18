# AWS EC2 Deployment Guide

Deploy the Distributed Code Execution Platform on a single EC2 instance using Docker Compose.

## Prerequisites

- AWS account
- Domain name (optional, for TLS)
- SSH key pair

## 1. Launch EC2 instance

| Setting | Recommendation |
|---------|----------------|
| AMI | Ubuntu 22.04 LTS |
| Instance type | `t3.medium` (2 vCPU, 4 GB RAM) minimum |
| Storage | 30 GB gp3 |
| Security group | Inbound: 22 (SSH, your IP only), 80, 443 |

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
git clone <your-repo-url> code-platform
cd code-platform

cp .env.example .env
# Edit .env if needed (defaults work for single-host compose)

# Build Python sandbox image
docker compose --profile build-images build execution-image-builder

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
- Only `worker-service` mounts `/var/run/docker.sock`
- Set `EXECUTION_TIMEOUT_SEC` and `MAX_CODE_BYTES` conservatively
- For production, move MongoDB/RabbitMQ/Redis to managed services (DocumentDB, Amazon MQ, ElastiCache)

## 6. Operations

```bash
# View logs
docker compose logs -f api-service worker-service

# Restart after update
git pull
docker compose --profile build-images build execution-image-builder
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
