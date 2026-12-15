# AWS Instance Notes

Everything about the EC2 instance running this platform
(`https://suryacodeplatform.duckdns.org`).

For deployment steps see [AWS_DEPLOY.md](AWS_DEPLOY.md); for the request
execution flow see [execution-flow-notes.md](execution-flow-notes.md).

## What the instance is

The `code-platform` EC2 instance is a virtual computer in an AWS data
center in Mumbai (`ap-south-1`). It runs the app 24/7, independent of any
local machine. EC2 provides the raw machine; Docker on it runs the
application containers.

## Instance specifications

| Item | Value |
|---|---|
| Name | `code-platform` |
| Region | `ap-south-1` (Mumbai) |
| OS | Ubuntu Server 24.04 LTS (64-bit x86) |
| Type | t3.micro-class — 2 vCPU (burstable), 1 GB RAM (free-tier size) |
| Root storage | 30 GB gp3 EBS volume |
| Public address | Elastic IP `15.252.211.171` (permanent across stop/start) |
| Private address | `172.31.6.221` (hostname `ip-172-31-6-221`) |
| Login | SSH as `ubuntu` with key pair `code-platform-key.pem` (passwordless sudo) |
| Extra memory | 3 GB swap file (`/swapfile`, persisted via `/etc/fstab`) |
| Health | Status checks 3/3 passed |

> The 1 GB RAM size is why initial parallel Docker builds stalled
> (load average ~25, no swap). Mitigations in place: a 3 GB swap file and
> building services one at a time. Resizing to `t3.large` (8 GB) is the
> upgrade path if performance becomes a problem.

## Networking

- **VPC:** default VPC (`172.31.0.0/16`), public subnet, Internet Gateway.
- **Elastic IP:** a static public IPv4 associated with the instance.
  Unlike the ephemeral public IP assigned at launch, it survives
  stop/start, so DNS (DuckDNS) and bookmarks stay valid.
- **Containers** talk over Docker's private bridge network using service
  names (`mongodb`, `redis`, …). Only nginx (80/443) is meant to be
  reached from the internet.

### Security group `code-platform-sg`

| Direction | Port | Source | Purpose |
|---|---|---|---|
| Inbound | 22 (SSH) | My IP only | Admin access from your Mac |
| Inbound | 80 (HTTP) | `0.0.0.0/0` | Redirects to HTTPS |
| Inbound | 443 (HTTPS) | `0.0.0.0/0` | The application |
| Outbound | all | all | Default allow |

Docker also publishes host ports 8000 (API), 8001 (WebSocket), and 15672
(RabbitMQ management) for local debugging, but the security group blocks
them from the internet — they are only reachable from inside the server.

## Storage (EBS)

- The 30 GB root volume persists across stop/start and reboots.
- MongoDB data lives in the `mongodb_data` Docker volume on this disk.
- The root volume has *delete on termination* enabled: terminating the
  instance destroys the disk and its data.
- No EBS snapshots/backups are configured yet — take snapshots if the
  stored submissions start to matter.

## Access

- AWS stores the public half of the key pair; the private `.pem` file on
  your Mac is your only SSH credential. Keep it safe and backed up — if
  it is lost, SSH access is lost (recoverable only via console tricks
  such as Instance Connect with a replacement key injected, or SSM).
- SSH key permissions must be `chmod 400`.
- There is **no IAM role** attached to the instance: processes on the VM
  have no AWS API permissions. The `worker-service` container mounts the
  host Docker socket, which is effectively root-equivalent on the host —
  acceptable for this single-tenant demo, but it is the reason the
  sandbox containers (no network, resource-limited, ephemeral) are the
  security boundary for user code, and why this must run on EC2 rather
  than Fargate.

## What's running on it

| Component | Role |
|---|---|
| `nginx` | Public entry point: HTTP→HTTPS redirect, TLS termination, routing |
| `frontend` | Static React app |
| `api-service` | REST API (`POST/GET /submissions`) |
| `websocket-service` | Live status/output stream to browsers |
| `worker-service` | Consumes jobs, spawns sandbox containers via the Docker socket |
| `mongodb` | Submission store (source of truth) |
| `rabbitmq` | Durable `code_jobs` queue |
| `redis` | Pub/sub status events |
| Sandbox containers | Short-lived per-run code execution (256 MB, no network, 10 s timeout) |
| `certbot.timer` | Twice-daily certificate renewal check (hooks stop/start nginx) |

## Lifecycle

| State | Meaning | Billing notes |
|---|---|---|
| Running | VM powered on, site up | Hourly instance charge (t3.micro is free-tier eligible for new accounts, 750 hrs/month for 12 months); small public-IPv4 hourly charge may apply beyond allowances |
| Stopped | VM powered off, site down | Only storage (and an unassociated Elastic IP, if any) is billed — a few dollars/month |
| Reboot | OS restarted in place | Same as running; same IPs/disk, RAM cleared |
| Terminated | VM destroyed | Storage ends too — permanent data loss unless snapshotted |

## Day-to-day operations

```bash
# Connect
ssh -i "<path-to>/code-platform-key.pem" ubuntu@15.252.211.171

# Status
cd ~/code-platform && docker compose ps

# Logs
docker compose logs -f <service>

# Update after pushing code changes
git pull            # or rsync local files
docker compose up -d --build

# Certificate renewal is automatic (certbot.timer + renewal hooks);
# manual check anytime:
sudo certbot renew --dry-run
```

## Limitations & production upgrade path

- **Single point of failure:** one instance in one Availability Zone —
  if the host dies, the site is down.
- **No high availability or autoscaling:** load is handled by one
  1 GB host; heavy traffic will saturate it.
- **Managed-service equivalents** (when traffic/budget grows): Amazon
  DocumentDB for MongoDB, Amazon MQ for RabbitMQ, ElastiCache for Redis,
  behind an Application Load Balancer and an Auto Scaling group across
  multiple AZs — see the security/production notes in
  [AWS_DEPLOY.md](AWS_DEPLOY.md).
