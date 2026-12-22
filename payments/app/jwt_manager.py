"""Génération des JWT par PAYMENTS pour s'authentifier auprès d'ACCOUNTS.

Revendications (claims) du jeton :
  iss  = "minibank"            émetteur
  aud  = "accounts-service"    destinataire visé (le jeton n'est valable que pour ACCOUNTS)
  sub  = "payments-service"    identité du service appelant
  role = "payments"            rôle utilisé pour l'autorisation côté ACCOUNTS
  iat / exp                    émission / expiration (5 minutes)
  jti                          identifiant unique du jeton (traçabilité)
"""
import uuid
from datetime import datetime, timedelta, timezone

import jwt

from .config import get_settings


def create_service_token(ttl_seconds: int | None = None) -> str:
    """Crée un JWT HS256 signé avec le secret partagé (variable d'environnement)."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    ttl = settings.token_ttl_seconds if ttl_seconds is None else ttl_seconds
    payload = {
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "sub": settings.service_id,
        "role": settings.jwt_role,
        "iat": now,
        "exp": now + timedelta(seconds=ttl),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
