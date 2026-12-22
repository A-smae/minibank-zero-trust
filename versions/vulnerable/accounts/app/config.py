"""Configuration d'ACCOUNTS (version vulnérable) : aucun secret, aucune sécurité."""
import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    database_path: str


@lru_cache
def get_settings() -> Settings:
    return Settings(database_path=os.environ.get("DATABASE_PATH", "/data/accounts.db"))
