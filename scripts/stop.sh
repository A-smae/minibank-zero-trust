#!/usr/bin/env bash
# Arrête les deux versions (conserve les données).
set -euo pipefail
cd "$(dirname "$0")/.."
for f in docker-compose.vulnerable.yml docker-compose.secured.yml; do
  JWT_SECRET="${JWT_SECRET:-arret}" docker compose -f "$f" down
done
