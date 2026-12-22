"""Génère le fichier .env avec un secret JWT aléatoire (compatible Windows/Linux).

Usage :  python scripts/make_env.py [--force]
"""
import secrets
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
exemple, cible = RACINE / ".env.example", RACINE / ".env"

if cible.exists() and "--force" not in sys.argv:
    print(f"{cible} existe déjà (utilisez --force pour le régénérer).")
    sys.exit(0)

contenu = exemple.read_text(encoding="utf-8").replace(
    "JWT_SECRET=CHANGE_ME", f"JWT_SECRET={secrets.token_hex(32)}"
)
cible.write_text(contenu, encoding="utf-8")
print(f"{cible} créé avec un secret aléatoire de 64 caractères.")
