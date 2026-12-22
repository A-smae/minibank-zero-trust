"""Fixtures PAYMENTS : lance un VRAI service ACCOUNTS (uvicorn) sur un port libre.

Les tests de virement sont donc de vrais tests d'intégration : PAYMENTS génère un
JWT, ACCOUNTS le vérifie. Aucune vérification n'est désactivée.
"""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

TEST_SECRET = "secret-de-test-uniquement-0123456789abcdef0123456789abcdef"
RACINE = Path(__file__).resolve().parents[2]

os.environ["JWT_SECRET"] = TEST_SECRET
os.environ["JWT_ISSUER"] = "minibank"
os.environ["JWT_AUDIENCE"] = "accounts-service"


def _port_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def accounts_url(tmp_path_factory):
    """Démarre ACCOUNTS (code sécurisé du dépôt) avec une base temporaire."""
    dossier = tmp_path_factory.mktemp("accounts")
    port = _port_libre()
    env = {
        **os.environ,
        "JWT_SECRET": TEST_SECRET,
        "DATABASE_PATH": str(dossier / "accounts.db"),
    }
    journal = open(dossier / "accounts.log", "w")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=RACINE / "accounts", env=env, stdout=journal, stderr=subprocess.STDOUT,
    )
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            if httpx.get(f"{url}/health", timeout=1).status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.1)
    else:
        proc.kill()
        pytest.fail("ACCOUNTS n'a pas démarré (voir accounts.log)")
    yield url
    proc.terminate()
    proc.wait(timeout=10)
    journal.close()


@pytest.fixture()
def client(accounts_url, tmp_path, monkeypatch):
    """Client PAYMENTS (TestClient) branché sur le vrai ACCOUNTS."""
    monkeypatch.setenv("ACCOUNTS_URL", accounts_url)
    monkeypatch.setenv("PAYMENTS_DB_PATH", str(tmp_path / "payments.db"))
    from app.config import get_settings

    get_settings.cache_clear()
    from app.main import app

    with TestClient(app) as c:
        yield c
    get_settings.cache_clear()


@pytest.fixture()
def accounts(accounts_url):
    """Accès direct à ACCOUNTS avec un JWT légitime (pour vérifier les soldes)."""
    from app.jwt_manager import create_service_token

    def solde(account_id: str) -> float:
        r = httpx.get(
            f"{accounts_url}/accounts/{account_id}",
            headers={"Authorization": f"Bearer {create_service_token()}"},
        )
        assert r.status_code == 200, r.text
        return r.json()["balance"]

    return solde
