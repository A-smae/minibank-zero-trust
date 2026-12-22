"""Tests de sécurité Zero Trust d'ACCOUNTS : tout jeton non conforme est refusé."""
import base64
import json
import time
import uuid

import jwt
import pytest

ROUTES_PROTEGEES = [
    ("get", "/accounts", None),
    ("get", "/accounts/A001", None),
    ("post", "/accounts/A001/debit", {"amount": 10}),
    ("post", "/accounts/A001/credit", {"amount": 10}),
]


def appeler(client, methode, chemin, corps, headers=None):
    if methode == "get":
        return client.get(chemin, headers=headers)
    return client.post(chemin, json=corps, headers=headers)


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def solde_a001(client, auth) -> float:
    return client.get("/accounts/A001", headers=auth).json()["balance"]


# ---------------------------------------------------------------- 401
@pytest.mark.parametrize("methode,chemin,corps", ROUTES_PROTEGEES)
def test_requete_sans_jwt_refusee_401(client, methode, chemin, corps):
    r = appeler(client, methode, chemin, corps)
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"


def test_attaque_sans_jwt_ne_modifie_pas_le_solde(client, auth):
    avant = solde_a001(client, auth)
    r = client.post("/accounts/A001/credit", json={"amount": 500})
    assert r.status_code == 401
    assert solde_a001(client, auth) == avant


@pytest.mark.parametrize("jeton", ["", "n-importe-quoi", "a.b.c", "Bearer"])
def test_jwt_incorrect_401(client, jeton):
    r = client.get("/accounts", headers=bearer(jeton))
    assert r.status_code == 401


def test_schema_non_bearer_401(client):
    r = client.get("/accounts", headers={"Authorization": "Basic YWRtaW46YWRtaW4="})
    assert r.status_code == 401


def test_jwt_expire_401(client, make_token):
    r = client.get("/accounts", headers=bearer(make_token(exp_delta=-60)))
    assert r.status_code == 401


def test_jwt_signature_incorrecte_401(client, make_token):
    faux = make_token(secret="un-autre-secret-de-plus-de-trente-deux-caracteres-xxxx")
    assert client.get("/accounts", headers=bearer(faux)).status_code == 401


def test_jwt_modifie_apres_signature_401(client, make_token):
    """On change le rôle dans la charge utile sans re-signer : signature invalide."""
    en_tete, charge, signature = make_token().split(".")
    donnees = json.loads(base64.urlsafe_b64decode(charge + "=" * (-len(charge) % 4)))
    donnees["role"] = "admin"
    nouvelle = base64.urlsafe_b64encode(json.dumps(donnees).encode()).rstrip(b"=").decode()
    r = client.get("/accounts", headers=bearer(f"{en_tete}.{nouvelle}.{signature}"))
    assert r.status_code == 401


def test_jwt_mauvais_issuer_401(client, make_token):
    r = client.get("/accounts", headers=bearer(make_token(iss="pirate-bank")))
    assert r.status_code == 401


def test_jwt_mauvaise_audience_401(client, make_token):
    r = client.get("/accounts", headers=bearer(make_token(aud="autre-service")))
    assert r.status_code == 401


def test_jwt_algorithme_none_401(client):
    """Attaque classique 'alg=none' : un jeton non signé doit être refusé."""
    now = int(time.time())
    jeton = jwt.encode(
        {"iss": "minibank", "aud": "accounts-service", "sub": "payments-service",
         "role": "payments", "iat": now, "exp": now + 300, "jti": uuid.uuid4().hex},
        key="", algorithm="none",
    )
    assert client.get("/accounts", headers=bearer(jeton)).status_code == 401


def test_jwt_autre_algorithme_401(client, make_token):
    """Même avec le bon secret, seul HS256 est accepté (liste blanche)."""
    secret = "secret-de-test-uniquement-0123456789abcdef0123456789abcdef"
    r = client.get("/accounts", headers=bearer(make_token(secret=secret, algorithm="HS512")))
    assert r.status_code == 401


@pytest.mark.parametrize("claim", ["exp", "iat", "iss", "aud", "sub"])
def test_jwt_sans_claim_obligatoire_401(client, make_token, claim):
    r = client.get("/accounts", headers=bearer(make_token(remove=(claim,))))
    assert r.status_code == 401


# ---------------------------------------------------------------- 403
@pytest.mark.parametrize("role", ["auditor", "admin", "attacker", ""])
@pytest.mark.parametrize("methode,chemin,corps", ROUTES_PROTEGEES)
def test_mauvais_role_refuse_403(client, make_token, methode, chemin, corps, role):
    r = appeler(client, methode, chemin, corps, bearer(make_token(role=role)))
    assert r.status_code == 403


def test_jwt_sans_role_403(client, make_token):
    assert client.get("/accounts", headers=bearer(make_token(remove=("role",)))).status_code == 403


def test_mauvaise_identite_de_service_403(client, make_token):
    """Signature valide + rôle 'payments' mais identité différente : refusé."""
    r = client.get("/accounts", headers=bearer(make_token(sub="intrus-service")))
    assert r.status_code == 403


def test_mauvais_role_ne_modifie_pas_le_solde(client, auth, make_token):
    avant = solde_a001(client, auth)
    r = client.post(
        "/accounts/A001/credit", json={"amount": 500}, headers=bearer(make_token(role="attacker"))
    )
    assert r.status_code == 403
    assert solde_a001(client, auth) == avant


# ---------------------------------------------------------------- 2xx
@pytest.mark.parametrize("methode,chemin,corps", ROUTES_PROTEGEES)
def test_jwt_valide_role_payments_accepte(client, auth, methode, chemin, corps):
    r = appeler(client, methode, chemin, corps, auth)
    assert r.status_code == 200


def test_jwt_valide_credit_modifie_le_solde(client, auth):
    avant = solde_a001(client, auth)
    r = client.post("/accounts/A001/credit", json={"amount": 500}, headers=auth)
    assert r.status_code == 200
    assert solde_a001(client, auth) == avant + 500


def test_health_reste_public(client):
    assert client.get("/health").status_code == 200


def test_le_service_refuse_de_demarrer_sans_secret(monkeypatch):
    from app.config import ConfigurationError, get_settings

    monkeypatch.setenv("JWT_SECRET", "trop-court")
    get_settings.cache_clear()
    with pytest.raises(ConfigurationError):
        get_settings()
    monkeypatch.delenv("JWT_SECRET")
    get_settings.cache_clear()
    with pytest.raises(ConfigurationError):
        get_settings()
    get_settings.cache_clear()
