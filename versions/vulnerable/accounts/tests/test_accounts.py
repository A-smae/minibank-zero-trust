"""Tests de la version VULNÉRABLE d'ACCOUNTS : fonctionnel + démonstration de la faille."""
import pytest


def test_liste_et_solde(client):
    soldes = {a["id"]: a["balance"] for a in client.get("/accounts").json()}
    assert soldes == {"A001": 1000.0, "A002": 500.0}
    assert client.get("/accounts/A001").json()["balance"] == 1000.0


def test_debit_et_credit_valides(client):
    assert client.post("/accounts/A001/debit", json={"amount": 200}).json()["balance"] == 800.0
    assert client.post("/accounts/A002/credit", json={"amount": 200}).json()["balance"] == 700.0


def test_solde_insuffisant(client):
    assert client.post("/accounts/A002/debit", json={"amount": 600}).status_code == 409


def test_compte_inexistant(client):
    assert client.post("/accounts/Z999/credit", json={"amount": 10}).status_code == 404


@pytest.mark.parametrize("montant", [0, -5, "abc", 1.005])
def test_montants_invalides(client, montant):
    assert client.post("/accounts/A001/credit", json={"amount": montant}).status_code == 422


def test_FAILLE_credit_sans_authentification_reussit(client):
    """Démontre la faille : 1000 DH -> 1500 DH sans aucun jeton."""
    r = client.post("/accounts/A001/credit", json={"amount": 500})
    assert r.status_code == 200
    assert client.get("/accounts/A001").json()["balance"] == 1500.0


def test_FAILLE_un_jeton_quelconque_n_est_meme_pas_examine(client):
    r = client.post(
        "/accounts/A001/credit", json={"amount": 500},
        headers={"Authorization": "Bearer n-importe-quoi"},
    )
    assert r.status_code == 200
