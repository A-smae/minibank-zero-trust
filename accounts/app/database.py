"""Accès à la base SQLite des comptes.

Les soldes sont stockés en centimes (entiers) pour éviter les erreurs
d'arrondi des nombres flottants. Les opérations de débit/crédit sont
atomiques : une seule requête SQL conditionnelle, sans "lire puis écrire".
"""
import os
import sqlite3
from contextlib import contextmanager
from typing import Iterator, Optional

from .config import get_settings

# Comptes fictifs créés au premier démarrage : (id, titulaire, solde en centimes)
SEED_ACCOUNTS = [
    ("A001", "Compte fictif A001", 100_000),  # 1000 DH
    ("A002", "Compte fictif A002", 50_000),   # 500 DH
]


class AccountNotFoundError(Exception):
    """Le compte demandé n'existe pas."""


class InsufficientFundsError(Exception):
    """Le solde est insuffisant pour le débit demandé."""


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Ouvre une connexion SQLite, valide ou annule la transaction, puis la ferme."""
    conn = sqlite3.connect(get_settings().database_path, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Crée la table et insère les comptes fictifs s'ils n'existent pas déjà."""
    directory = os.path.dirname(get_settings().database_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with get_connection() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS accounts (
                   id TEXT PRIMARY KEY,
                   owner TEXT NOT NULL,
                   balance_cents INTEGER NOT NULL CHECK (balance_cents >= 0)
               )"""
        )
        conn.executemany(
            "INSERT OR IGNORE INTO accounts (id, owner, balance_cents) VALUES (?, ?, ?)",
            SEED_ACCOUNTS,
        )


def list_accounts() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, owner, balance_cents FROM accounts ORDER BY id"
        ).fetchall()
    return [dict(row) for row in rows]


def get_account(account_id: str) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, owner, balance_cents FROM accounts WHERE id = ?", (account_id,)
        ).fetchone()
    return dict(row) if row else None


def debit(account_id: str, cents: int) -> int:
    """Débite le compte et retourne le nouveau solde (en centimes)."""
    with get_connection() as conn:
        cur = conn.execute(
            "UPDATE accounts SET balance_cents = balance_cents - ? "
            "WHERE id = ? AND balance_cents >= ?",
            (cents, account_id, cents),
        )
        if cur.rowcount == 0:
            exists = conn.execute(
                "SELECT 1 FROM accounts WHERE id = ?", (account_id,)
            ).fetchone()
            if exists is None:
                raise AccountNotFoundError(account_id)
            raise InsufficientFundsError(account_id)
        return conn.execute(
            "SELECT balance_cents FROM accounts WHERE id = ?", (account_id,)
        ).fetchone()[0]


def credit(account_id: str, cents: int) -> int:
    """Crédite le compte et retourne le nouveau solde (en centimes)."""
    with get_connection() as conn:
        cur = conn.execute(
            "UPDATE accounts SET balance_cents = balance_cents + ? WHERE id = ?",
            (cents, account_id),
        )
        if cur.rowcount == 0:
            raise AccountNotFoundError(account_id)
        return conn.execute(
            "SELECT balance_cents FROM accounts WHERE id = ?", (account_id,)
        ).fetchone()[0]
