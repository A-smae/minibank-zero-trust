"""Fixtures PAYMENTS (version vulnérable) : lance l'ACCOUNTS vulnérable du dépôt."""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

RACINE = Path(__file__).resolve().parents[2]


def _port_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def accounts_url(tmp_path_factory):
    dossier = tmp_path_factory.mktemp("accounts")
    port = _port_libre()
    env = {**os.environ, "DATABASE_PATH": str(dossier / "accounts.db")}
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
        pytest.fail("ACCOUNTS (vulnérable) n'a pas démarré")
    yield url
    proc.terminate()
    proc.wait(timeout=10)
    journal.close()


@pytest.fixture()
def client(accounts_url, tmp_path, monkeypatch):
    monkeypatch.setenv("ACCOUNTS_URL", accounts_url)
    monkeypatch.setenv("PAYMENTS_DB_PATH", str(tmp_path / "payments.db"))
    from app.config import get_settings

    get_settings.cache_clear()
    from app.main import app

    with TestClient(app) as c:
        yield c
    get_settings.cache_clear()
