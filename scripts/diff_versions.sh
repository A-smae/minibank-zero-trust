#!/usr/bin/env bash
# Affiche les différences de code entre la version vulnérable et la version sécurisée.
cd "$(dirname "$0")/.."
echo "################ ACCOUNTS ################"
diff -ru versions/vulnerable/accounts/app accounts/app --exclude=__pycache__ || true
echo; echo "################ PAYMENTS ################"
diff -ru versions/vulnerable/payments/app payments/app --exclude=__pycache__ || true
