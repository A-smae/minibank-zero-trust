"""Tests de démonstration AVANT / APRÈS contre une pile MiniBank EN COURS D'EXÉCUTION.

Ces tests détectent automatiquement le mode (vulnérable ou sécurisé) via /health
et vérifient le comportement attendu pour chacun :

| Test                           | Version vulnérable | Version sécurisée |
|--------------------------------|--------------------|-------------------|
| Virement normal                | Réussi             | Réussi            |
| Modification directe sans JWT  | Réussie            | Refusée (401)     |
| Requête avec JWT valide        | Non nécessaire     | Acceptée          |
| Requête avec mauvais rôle      | Non contrôlée      | Refusée (403)     |

Les tests qui forgent un jeton ont besoin du secret (variable JWT_SECRET ou
fichier .env à la racine du projet) : ils représentent le TESTEUR, pas l'attaquant.
Lancement :  python -m pytest attack/test_unauthorized.py -v
"""
import os
import time
import uuid
from pathlib import Path

import httpx
import jwt
import pytest

ACCOUNTS_URL = os.environ.get("ACCOUNTS_URL", "http://localhost:8000").rstrip("/")
PAYMENTS_URL = os.environ.get("PAYMENTS_URL", "http://localhost:8001").rstrip("/")


def _charger_secret() -> str | None:
    secret = os.environ.get("JWT_SECRET")
    if secret:
        return secret
    env_file = Path(__file__).resolve().parent.parent / ".env"
    if env_file.exists():
        for ligne in env_file.read_text(encoding="utf-8").splitlines():
            if ligne.startswith("JWT_SECRET="):
                return ligne.split("=", 1)[1].strip() or None
    return None


SECRET = _charger_secret()


def forger_jeton(secret: str | None = None, role: str = "payments", exp_delta: int = 300) -> str:
    now = int(time.time())
    return jwt.encode(
        {"iss": "minibank", "aud": "accounts-service", "sub": "payments-service",
         "role": role, "iat": now, "exp": now + exp_delta, "jti": uuid.uuid4().hex},
        secret or SECRET, algorithm="HS256",
    )


def bearer(jeton: str) -> dict:
    return {"Authorization": f"Bearer {jeton}"}


@pytest.fixture(scope="module")
def mode() -> str:
    try:
        return httpx.get(f"{ACCOUNTS_URL}/health", timeout=3).json()["mode"]
    except (httpx.HTTPError, KeyError, ValueError):
        pytest.skip(f"ACCOUNTS injoignable sur {ACCOUNTS_URL} : démarrez la pile Docker")


def jeton_de_test(mode: str, **kwargs) -> str:
    """Jeton signé avec le vrai secret. En mode vulnérable le secret n'est jamais
    vérifié : n'importe quelle valeur convient, donc il n'est pas requis."""
    if SECRET is None:
        if mode == "secured":
            pytest.skip("JWT_SECRET introuvable (variable d'environnement ou .env)")
        kwargs.setdefault("secret", "n-importe-quel-secret-" + "x" * 32)
    return forger_jeton(**kwargs)


def solde_a001(mode: str) -> float | None:
    """Lit le solde (avec un jeton légitime en mode sécurisé si le secret est connu)."""
    headers = bearer(forger_jeton()) if mode == "secured" and SECRET else None
    if mode == "secured" and not SECRET:
        return None
    return httpx.get(f"{ACCOUNTS_URL}/accounts/A001", headers=headers).json()["balance"]


# ---------------------------------------------------------------- ligne 1
def test_virement_normal_reussit_dans_les_deux_versions(mode):
    r = httpx.post(
        f"{PAYMENTS_URL}/payments/transfer",
        json={"from_account": "A001", "to_account": "A002", "amount": 10},
        timeout=10,
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "COMPLETED"


# ---------------------------------------------------------------- ligne 2
def test_modification_directe_sans_jwt(mode):
    avant = solde_a001(mode)
    r = httpx.post(f"{ACCOUNTS_URL}/accounts/A001/credit", json={"amount": 500})
    if mode == "vulnerable":
        assert r.status_code == 200  # l'attaque RÉUSSIT
        assert solde_a001(mode) == avant + 500
        httpx.post(f"{ACCOUNTS_URL}/accounts/A001/debit", json={"amount": 500})  # remise en état
    else:
        assert r.status_code == 401  # l'attaque est REFUSÉE
        if avant is not None:
            assert solde_a001(mode) == avant


# ---------------------------------------------------------------- ligne 3
def test_requete_avec_jwt_valide(mode):
    if mode == "vulnerable":
        pytest.skip("Version vulnérable : JWT non nécessaire (jamais vérifié)")
    r = httpx.get(f"{ACCOUNTS_URL}/accounts", headers=bearer(jeton_de_test(mode)))
    assert r.status_code == 200


# ---------------------------------------------------------------- ligne 4
def test_requete_avec_mauvais_role(mode):
    r = httpx.get(f"{ACCOUNTS_URL}/accounts", headers=bearer(jeton_de_test(mode, role="attacker")))
    if mode == "vulnerable":
        assert r.status_code == 200  # rôle non contrôlé
    else:
        assert r.status_code == 403  # rôle refusé


# ------------------------------------------------- complément (version sécurisée)
def test_securise_signature_incorrecte(mode):
    if mode == "vulnerable":
        pytest.skip("Sans objet en version vulnérable")
    faux = forger_jeton(secret="x" * 64)
    assert httpx.get(f"{ACCOUNTS_URL}/accounts", headers=bearer(faux)).status_code == 401


def test_securise_jeton_expire(mode):
    if mode == "vulnerable":
        pytest.skip("Sans objet en version vulnérable")
    r = httpx.get(f"{ACCOUNTS_URL}/accounts", headers=bearer(jeton_de_test(mode, exp_delta=-60)))
    assert r.status_code == 401


def test_securise_aucune_route_bancaire_sans_jwt(mode):
    if mode == "vulnerable":
        pytest.skip("Sans objet en version vulnérable")
    for methode, chemin, corps in [
        ("get", "/accounts", None),
        ("get", "/accounts/A001", None),
        ("post", "/accounts/A001/debit", {"amount": 1}),
        ("post", "/accounts/A001/credit", {"amount": 1}),
    ]:
        r = httpx.request(methode, f"{ACCOUNTS_URL}{chemin}", json=corps)
        assert r.status_code == 401, f"{methode} {chemin} -> {r.status_code}"
