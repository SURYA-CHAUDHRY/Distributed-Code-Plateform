#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

./scripts/check-docker.sh

docker build -t codeplatform-python:latest ./execution-images/python
docker build -t codeplatform-node:latest ./execution-images/javascript
docker build -t codeplatform-java:latest ./execution-images/java
docker build -t codeplatform-cpp:latest ./execution-images/cpp

echo "All execution images built."
