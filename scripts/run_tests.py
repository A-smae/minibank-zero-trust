"""Exécute toutes les suites de tests (une par dossier, car chaque service a un package `app`).

Usage :  python scripts/run_tests.py
Prérequis : pip install -r requirements-dev.txt
(Les tests de attack/ nécessitent une pile démarrée : voir README.)
"""
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SUITES = [
    "accounts",
    "payments",
    "versions/vulnerable/accounts",
    "versions/vulnerable/payments",
]

echecs = []
for suite in SUITES:
    print(f"\n===== pytest : {suite} =====", flush=True)
    code = subprocess.call(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=RACINE / suite
    )
    if code != 0:
        echecs.append(suite)

print("\n" + ("TOUS LES TESTS PASSENT" if not echecs else f"ÉCHECS dans : {', '.join(echecs)}"))
sys.exit(1 if echecs else 0)
