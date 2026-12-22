"""Configuration de PAYMENTS (version vulnérable) : aucun secret."""
import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    accounts_url: str
    http_timeout: float
    database_path: str


@lru_cache
def get_settings() -> Settings:
    return Settings(
        accounts_url=os.environ.get("ACCOUNTS_URL", "http://accounts:8000").rstrip("/"),
        http_timeout=float(os.environ.get("HTTP_TIMEOUT_SECONDS", "5")),
        database_path=os.environ.get("PAYMENTS_DB_PATH", "/data/payments.db"),
    )
