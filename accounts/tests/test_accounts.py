"""Tests fonctionnels d'ACCOUNTS (appels légitimes avec un JWT valide)."""
import pytest


def test_health_est_public(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["mode"] == "secured"


def test_liste_des_comptes(client, auth):
    r = client.get("/accounts", headers=auth)
    assert r.status_code == 200
    soldes = {a["id"]: a["balance"] for a in r.json()}
    assert soldes == {"A001": 1000.0, "A002": 500.0}


def test_consultation_d_un_solde(client, auth):
    r = client.get("/accounts/A001", headers=auth)
    assert r.status_code == 200
    assert r.json()["balance"] == 1000.0
    assert r.json()["currency"] == "DH"


def test_debit_valide(client, auth):
    r = client.post("/accounts/A001/debit", json={"amount": 200}, headers=auth)
    assert r.status_code == 200
    assert r.json()["balance"] == 800.0
    assert client.get("/accounts/A001", headers=auth).json()["balance"] == 800.0


def test_credit_valide(client, auth):
    r = client.post("/accounts/A002/credit", json={"amount": 150.50}, headers=auth)
    assert r.status_code == 200
    assert r.json()["balance"] == 650.5


def test_debit_du_solde_exact_est_accepte(client, auth):
    r = client.post("/accounts/A002/debit", json={"amount": 500}, headers=auth)
    assert r.status_code == 200
    assert r.json()["balance"] == 0.0


def test_solde_insuffisant(client, auth):
    r = client.post("/accounts/A002/debit", json={"amount": 500.01}, headers=auth)
    assert r.status_code == 409
    assert client.get("/accounts/A002", headers=auth).json()["balance"] == 500.0


@pytest.mark.parametrize("operation", ["debit", "credit"])
def test_compte_inexistant(client, auth, operation):
    r = client.post(f"/accounts/Z999/{operation}", json={"amount": 10}, headers=auth)
    assert r.status_code == 404


def test_consultation_compte_inexistant(client, auth):
    assert client.get("/accounts/Z999", headers=auth).status_code == 404


def test_identifiant_de_compte_invalide(client, auth):
    assert client.get("/accounts/A001'%20OR%201=1", headers=auth).status_code == 422


@pytest.mark.parametrize(
    "corps",
    [
        {"amount": 0},
        {"amount": -50},
        {"amount": 1.005},          # plus de 2 décimales
        {"amount": 2_000_000},      # au-dessus du plafond
        {"amount": "200"},          # chaîne refusée (mode strict)
        {"amount": "abc"},
        {"amount": True},
        {},                          # champ manquant
        {"amount": 10, "extra": 1},  # champ inattendu
    ],
)
@pytest.mark.parametrize("operation", ["debit", "credit"])
def test_montants_invalides(client, auth, operation, corps):
    r = client.post(f"/accounts/A001/{operation}", json=corps, headers=auth)
    assert r.status_code == 422
    assert client.get("/accounts/A001", headers=auth).json()["balance"] == 1000.0
