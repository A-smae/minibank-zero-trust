#!/usr/bin/env bash
# Démarre MiniBank en arrière-plan.  Usage : ./scripts/start.sh [vulnerable|secured] [--fresh]
#   --fresh : repart de soldes neufs (supprime les volumes de ce mode)
set -euo pipefail
cd "$(dirname "$0")/.."
MODE="${1:-secured}"
FRESH="${2:-}"
case "$MODE" in
  vulnerable) FILE=docker-compose.vulnerable.yml ;;
  secured)    FILE=docker-compose.secured.yml ;;
  *) echo "Usage : $0 [vulnerable|secured] [--fresh]"; exit 1 ;;
esac

# Les deux versions utilisent les mêmes ports (8000/8001) : une seule à la fois.
for f in docker-compose.vulnerable.yml docker-compose.secured.yml; do
  JWT_SECRET="${JWT_SECRET:-arret}" docker compose -f "$f" down >/dev/null 2>&1 || true
done

if [ "$MODE" = "secured" ] && [ ! -f .env ]; then
  (python3 scripts/make_env.py || python scripts/make_env.py)
fi
if [ "$FRESH" = "--fresh" ]; then
  JWT_SECRET="${JWT_SECRET:-arret}" docker compose -f "$FILE" down -v >/dev/null 2>&1 || true
fi

docker compose -f "$FILE" up --build -d --wait
echo
echo "MiniBank ($MODE) démarré :"
echo "  ACCOUNTS : http://localhost:8000/docs"
echo "  PAYMENTS : http://localhost:8001/docs"
