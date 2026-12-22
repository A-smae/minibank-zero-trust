#!/usr/bin/env bash
# DÉMO AVANT : version vulnérable (confiance implicite). Nécessite docker, curl.
set -euo pipefail
cd "$(dirname "$0")/.."
COMPOSE="docker compose -f docker-compose.vulnerable.yml"
./scripts/start.sh vulnerable --fresh

echo; echo "=== 1. Soldes initiaux (A001=1000, A002=500) ==="
curl -s http://localhost:8000/accounts; echo

echo; echo "=== 2. Virement NORMAL via PAYMENTS : 200 DH de A001 vers A002 ==="
curl -s -X POST http://localhost:8001/payments/transfer \
  -H "Content-Type: application/json" \
  -d '{"from_account":"A001","to_account":"A002","amount":200}'; echo

echo; echo "=== 3. ATTAQUE depuis le conteneur 'attacker' (aucun JWT) ==="
$COMPOSE exec -T attacker python attack.py

echo; echo "=== 4. Soldes finaux ==="
curl -s http://localhost:8000/accounts; echo
echo; echo "Constat : le solde de A001 a augmenté de 500 DH sans aucune autorisation."
