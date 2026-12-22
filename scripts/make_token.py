"""Génère un JWT de test (5 min) avec le secret du fichier .env.
Usage : python scripts/make_token.py [role]     (role par défaut : payments)
"""
import sys, time, uuid
from pathlib import Path
import jwt

secret = None
for ligne in (Path(__file__).resolve().parent.parent / ".env").read_text(encoding="utf-8").splitlines():
    if ligne.startswith("JWT_SECRET="):
        secret = ligne.split("=", 1)[1].strip()

role = sys.argv[1] if len(sys.argv) > 1 else "payments"
now = int(time.time())
print(jwt.encode(
    {"iss": "minibank", "aud": "accounts-service", "sub": "payments-service",
     "role": role, "iat": now, "exp": now + 300, "jti": uuid.uuid4().hex},
    secret, algorithm="HS256"))