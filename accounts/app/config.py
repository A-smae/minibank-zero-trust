"""Configuration du service ACCOUNTS.

Tous les paramètres viennent des variables d'environnement.
Le secret JWT n'est JAMAIS écrit dans le code : si la variable JWT_SECRET est
absente ou trop courte, le service refuse de démarrer (échec explicite).
"""
import os
from dataclasses import dataclass
from functools import lru_cache

# Longueur minimale du secret HS256 (32 caractères = 256 bits si aléatoire).
MIN_SECRET_LENGTH = 32


class ConfigurationError(RuntimeError):
    """Configuration invalide ou incomplète (le service ne doit pas démarrer)."""


@dataclass(frozen=True)
class Settings:
    database_path: str
    jwt_secret: str
    jwt_algorithm: str
    jwt_issuer: str
    jwt_audience: str
    allowed_service_id: str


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
        database_path=os.environ.get("DATABASE_PATH", "/data/accounts.db"),
        jwt_secret=secret,
        # Algorithme figé côté serveur : jamais lu dans le jeton (anti "alg=none").
        jwt_algorithm="HS256",
        jwt_issuer=os.environ.get("JWT_ISSUER", "minibank"),
        jwt_audience=os.environ.get("JWT_AUDIENCE", "accounts-service"),
        allowed_service_id=os.environ.get("ALLOWED_SERVICE_ID", "payments-service"),
    )
