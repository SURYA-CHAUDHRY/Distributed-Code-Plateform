.PHONY: check up down build-images build test logs scale-workers

check:
	@./scripts/check-docker.sh

build-images: check
	./scripts/build-images.sh

build: check
	docker compose build

up: build-images
	docker compose up -d --build
	docker compose restart nginx

down:
	docker compose down

logs:
	docker compose logs -f

test: check
	./scripts/integration_test.sh

scale-workers: check
	docker compose up -d --scale worker-service=3
