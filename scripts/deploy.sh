#!/usr/bin/env bash
# Deploy the latest main on the EC2 server: pull, build, migrate, restart, check.
# Usage (on the server): ./scripts/deploy.sh
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ ! -f .env.prod ]]; then
  echo "Missing .env.prod. Copy .env.prod.example and fill it in." >&2
  exit 1
fi

compose() { docker compose -f docker-compose.prod.yml --env-file .env.prod "$@"; }

echo "==> Pulling latest code"
git pull --ff-only

echo "==> Building image"
compose build app

echo "==> Running migrations"
compose run --rm app alembic upgrade head

echo "==> Starting containers"
compose up -d --remove-orphans

# Old images pile up on an 8 GB disk; drop the dangling ones.
docker image prune -f >/dev/null

site_host=$(grep -E '^SITE_HOST=' .env.prod | cut -d= -f2-)
url="https://${site_host}/health"
echo "==> Checking ${url}"
# First deploy can take a minute while Caddy gets its certificate.
for _ in $(seq 1 30); do
  if curl -fsS "$url" >/dev/null; then
    echo "==> Deployed. ${url} is healthy."
    exit 0
  fi
  sleep 2
done

echo "Health check failed. Logs: docker compose -f docker-compose.prod.yml logs --tail 50" >&2
exit 1
