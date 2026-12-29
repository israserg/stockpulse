#!/usr/bin/env bash
# Install the module from the image alone (no mounted code) on an empty database and check the version it serves.
# Usage: smoke_test.sh IMAGE VERSION
set -euo pipefail
image="$1" version="$2"
net=stockpulse-smoke db=stockpulse-smoke-db app=stockpulse-smoke-app
cleanup() { docker rm -f -v "$app" "$db" >/dev/null 2>&1 || true; docker network rm "$net" >/dev/null 2>&1 || true; }
trap cleanup EXIT
cleanup
docker network create "$net" >/dev/null
docker run -d --name "$db" --network "$net" -e POSTGRES_USER=odoo -e POSTGRES_PASSWORD=odoo -e POSTGRES_DB=postgres \
  postgres:17-alpine >/dev/null
# -h forces TCP: during first start-up PostgreSQL answers on its socket before it accepts connections.
for _ in $(seq 1 30); do docker exec "$db" pg_isready -h 127.0.0.1 -U odoo >/dev/null 2>&1 && break; sleep 1; done
docker run -d --name "$app" --network "$net" -e HOST="$db" -e USER=odoo -e PASSWORD=odoo "$image" \
  odoo -d stockpulse -i stockpulse --db-filter '^stockpulse$' >/dev/null
answer=""
for _ in $(seq 1 60); do
  answer="$(docker exec "$app" curl -fsS http://localhost:8069/stockpulse/version 2>/dev/null)" && break
  sleep 5
done
if ! grep -q "\"$version\"" <<<"$answer"; then
  echo "expected version $version, got: ${answer:-no answer}"
  docker logs --tail 40 "$app"
  exit 1
fi
echo "image serves $answer"
