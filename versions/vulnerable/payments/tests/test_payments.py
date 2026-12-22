"""Tests de la version VULNÉRABLE de PAYMENTS (virement normal sans JWT)."""
import httpx

VIREMENT = {"from_account": "A001", "to_account": "A002", "amount": 25}


def solde(url: str, compte: str) -> float:
    return httpx.get(f"{url}/accounts/{compte}").json()["balance"]


def test_virement_normal_reussit_sans_jwt(client, accounts_url):
    a1, a2 = solde(accounts_url, "A001"), solde(accounts_url, "A002")
    r = client.post("/payments/transfer", json=VIREMENT)
    assert r.status_code == 200
    assert r.json()["status"] == "COMPLETED"
    assert solde(accounts_url, "A001") == a1 - 25
    assert solde(accounts_url, "A002") == a2 + 25


def test_solde_insuffisant(client):
    assert client.post("/payments/transfer", json={**VIREMENT, "amount": 999_999}).status_code == 409


def test_comptes_identiques_refuses(client):
    assert client.post("/payments/transfer", json={**VIREMENT, "to_account": "A001"}).status_code == 422
