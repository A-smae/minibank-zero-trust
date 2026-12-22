"""Journal des virements (SQLite) : trace de chaque tentative et de son issue.

Statuts : PENDING, COMPLETED, FAILED, COMPENSATED, COMPENSATION_FAILED.
COMPENSATION_FAILED signale un état incohérent à traiter manuellement.
"""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator, Optional

from .config import get_settings


@contextmanager
def _connection() -> Iterator[sqlite3.Connection]:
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


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_journal() -> None:
    directory = os.path.dirname(get_settings().database_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with _connection() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS transfers (
                   transfer_id TEXT PRIMARY KEY,
                   from_account TEXT NOT NULL,
                   to_account TEXT NOT NULL,
                   amount REAL NOT NULL,
                   status TEXT NOT NULL,
                   detail TEXT,
                   created_at TEXT NOT NULL,
                   updated_at TEXT NOT NULL
               )"""
        )


def record_transfer(transfer_id: str, from_account: str, to_account: str, amount: float) -> None:
    now = _now()
    with _connection() as conn:
        conn.execute(
            "INSERT INTO transfers VALUES (?, ?, ?, ?, 'PENDING', NULL, ?, ?)",
            (transfer_id, from_account, to_account, amount, now, now),
        )


def update_status(transfer_id: str, status: str, detail: str | None = None) -> None:
    with _connection() as conn:
        conn.execute(
            "UPDATE transfers SET status = ?, detail = ?, updated_at = ? WHERE transfer_id = ?",
            (status, detail, _now(), transfer_id),
        )


def get_transfer(transfer_id: str) -> Optional[dict]:
    with _connection() as conn:
        row = conn.execute(
            "SELECT * FROM transfers WHERE transfer_id = ?", (transfer_id,)
        ).fetchone()
    return dict(row) if row else None
