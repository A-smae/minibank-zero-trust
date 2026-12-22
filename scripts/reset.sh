#!/usr/bin/env bash
# Arrête les deux versions ET supprime les volumes (soldes remis à A001=1000, A002=500).
set -euo pipefail
cd "$(dirname "$0")/.."
for f in docker-compose.vulnerable.yml docker-compose.secured.yml; do
  JWT_SECRET="${JWT_SECRET:-arret}" docker compose -f "$f" down -v
done
echo "Volumes supprimés : les soldes seront réinitialisés au prochain démarrage."
