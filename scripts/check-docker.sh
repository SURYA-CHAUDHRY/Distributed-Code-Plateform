#!/usr/bin/env bash
set -euo pipefail

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: Docker is not installed or not on your PATH."
  echo ""
  echo "This project runs entirely in Docker (API, workers, MongoDB, RabbitMQ, Redis)."
  echo ""
  echo "Install Docker Desktop for Mac:"
  echo "  https://docs.docker.com/desktop/setup/install/mac-install/"
  echo ""
  echo "After installing:"
  echo "  1. Open Docker Desktop from Applications"
  echo "  2. Wait until it says 'Docker is running'"
  echo "  3. Run: make up"
  exit 1
fi

if ! docker info >/dev/null 2>&1; then
  echo "ERROR: Docker is installed but the daemon is not running."
  echo ""
  echo "Open Docker Desktop and wait until it is fully started, then run: make up"
  exit 1
fi

if ! docker compose version >/dev/null 2>&1; then
  echo "ERROR: 'docker compose' is not available."
  echo "Update Docker Desktop to the latest version."
  exit 1
fi

echo "Docker OK: $(docker --version)"
echo "Compose OK: $(docker compose version --short)"
