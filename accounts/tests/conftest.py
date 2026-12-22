"""Fixtures communes : base SQLite temporaire par test + fabrique de vrais JWT."""
import os
import time
import uuid

import jwt
import pytest
from fastapi.testclient import TestClient

# Secret de TEST uniquement (le vrai secret vient toujours de l'environnement).
TEST_SECRET = "secret-de-test-uniquement-0123456789abcdef0123456789abcdef"
os.environ["JWT_SECRET"] = TEST_SECRET
os.environ["JWT_ISSUER"] = "minibank"
os.environ["JWT_AUDIENCE"] = "accounts-service"
os.environ["ALLOWED_SERVICE_ID"] = "payments-service"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Client de test branché sur une base SQLite neuve (A001=1000, A002=500)."""
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "accounts.db"))
    from app.config import get_settings

    get_settings.cache_clear()
    from app.main import app

    with TestClient(app) as test_client:  # déclenche le lifespan (init_db)
        yield test_client
    get_settings.cache_clear()


@pytest.fixture()
def make_token():
    """Fabrique de jetons. Chaque paramètre peut être surchargé pour simuler une attaque."""

    def _make(
        secret: str = TEST_SECRET,
        algorithm: str = "HS256",
        exp_delta: int = 300,
        remove: tuple[str, ...] = (),
        **overrides,
    ) -> str:
        now = int(time.time())
        payload = {
            "iss": "minibank",
            "aud": "accounts-service",
            "sub": "payments-service",
            "role": "payments",
            "iat": now,
            "exp": now + exp_delta,
            "jti": uuid.uuid4().hex,
        }
        payload.update(overrides)
        for claim in remove:
            payload.pop(claim, None)
        return jwt.encode(payload, secret, algorithm=algorithm)

    return _make


@pytest.fixture()
def auth(make_token):
    """En-têtes d'un appel légitime émis par PAYMENTS."""
    return {"Authorization": f"Bearer {make_token()}"}
