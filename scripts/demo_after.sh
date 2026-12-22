#!/usr/bin/env bash
# DÉMO APRÈS : version sécurisée Zero Trust. Nécessite docker, curl.
# Les tests avec jetons forgés (JWT valide / mauvais rôle) utilisent le secret du .env :
#   python -m pytest attack/test_unauthorized.py -v   (depuis la racine, pip install -r requirements-dev.txt)
set -euo pipefail
cd "$(dirname "$0")/.."
COMPOSE="docker compose -f docker-compose.secured.yml"
./scripts/start.sh secured --fresh

echo; echo "=== 1. Virement NORMAL via PAYMENTS (PAYMENTS envoie un JWT à ACCOUNTS) ==="
curl -s -X POST http://localhost:8001/payments/transfer \
  -H "Content-Type: application/json" \
  -d '{"from_account":"A001","to_account":"A002","amount":200}'; echo

echo; echo "=== 2. Même ATTAQUE, sans JWT, depuis le conteneur 'attacker' ==="
$COMPOSE exec -T attacker python attack.py

echo; echo "=== 3. Accès direct sans jeton depuis l'hôte (attendu : HTTP 401) ==="
curl -s -o /dev/null -w "HTTP %{http_code}\n" -X POST http://localhost:8000/accounts/A001/credit \
  -H "Content-Type: application/json" -d '{"amount":500}'

echo; echo "=== 4. Jeton à signature invalide (attendu : HTTP 401) ==="
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://localhost:8000/accounts \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.e30.signature-invalide"

echo; echo "Constat : sans JWT valide du service 'payments', ACCOUNTS refuse toute opération."
echo "Pour la matrice complète (JWT valide, mauvais rôle, expiré...) :"
echo "  python -m pytest attack/test_unauthorized.py -v"
