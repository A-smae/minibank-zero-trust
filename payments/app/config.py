"""Configuration du service PAYMENTS (variables d'environnement uniquement)."""
import os
from dataclasses import dataclass
from functools import lru_cache

MIN_SECRET_LENGTH = 32


class ConfigurationError(RuntimeError):
    """Configuration invalide ou incomplète (le service ne doit pas démarrer)."""


@dataclass(frozen=True)
class Settings:
    accounts_url: str
    http_timeout: float
    database_path: str
    jwt_secret: str
    jwt_algorithm: str
    jwt_issuer: str
    jwt_audience: str
    jwt_role: str
    service_id: str
    token_ttl_seconds: int


@lru_cache
def get_settings() -> Settings:
    """Charge et valide la configuration (mise en cache)."""
    secret = os.environ.get("JWT_SECRET", "")
    if len(secret) < MIN_SECRET_LENGTH:
        raise ConfigurationError(
            "JWT_SECRET est absent ou trop court "
            f"(minimum {MIN_SECRET_LENGTH} caractères). "
            "Générez-le avec : python scripts/make_env.py"
        )
    return Settings(
        accounts_url=os.environ.get("ACCOUNTS_URL", "http://accounts:8000").rstrip("/"),
        http_timeout=float(os.environ.get("HTTP_TIMEOUT_SECONDS", "5")),
        database_path=os.environ.get("PAYMENTS_DB_PATH", "/data/payments.db"),
        jwt_secret=secret,
        jwt_algorithm="HS256",
        jwt_issuer=os.environ.get("JWT_ISSUER", "minibank"),
        jwt_audience=os.environ.get("JWT_AUDIENCE", "accounts-service"),
        jwt_role="payments",
        service_id="payments-service",
        token_ttl_seconds=int(os.environ.get("JWT_TTL_SECONDS", "300")),  # 5 minutes
    )
