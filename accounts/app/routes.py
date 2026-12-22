"""Routes HTTP du service ACCOUNTS (version sécurisée).

Seule la route /health est publique. Toutes les routes bancaires exigent un JWT
valide ET une permission adaptée (dépendances de app/security.py).
"""
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path

from . import database as db
from .models import (
    AccountOut,
    AmountRequest,
    OperationOut,
    cents_to_amount,
    to_cents,
)
from .security import TokenClaims, require_permission

logger = logging.getLogger("accounts.routes")
router = APIRouter()

AccountId = Annotated[
    str,
    Path(pattern=r"^[A-Za-z0-9_-]{1,20}$", description="Identifiant du compte (ex. A001)"),
]


def _account_out(row: dict) -> AccountOut:
    return AccountOut(
        id=row["id"], owner=row["owner"], balance=cents_to_amount(row["balance_cents"])
    )


@router.get("/health", tags=["Santé"])
def health() -> dict:
    """État du service (route publique, aucune donnée sensible)."""
    return {"status": "ok", "service": "accounts", "mode": "secured"}


@router.get("/accounts", response_model=list[AccountOut], tags=["Comptes"])
def list_accounts(
    claims: Annotated[TokenClaims, Depends(require_permission("accounts:read"))],
) -> list[AccountOut]:
    """Liste des comptes (JWT + permission accounts:read)."""
    logger.info("operation=list appelant=%s", claims.subject)
    return [_account_out(row) for row in db.list_accounts()]


@router.get("/accounts/{account_id}", response_model=AccountOut, tags=["Comptes"])
def get_account(
    account_id: AccountId,
    claims: Annotated[TokenClaims, Depends(require_permission("accounts:read"))],
) -> AccountOut:
    """Consultation d'un compte (JWT + permission accounts:read)."""
    row = db.get_account(account_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Compte introuvable.")
    logger.info("operation=read compte=%s appelant=%s", account_id, claims.subject)
    return _account_out(row)


@router.post("/accounts/{account_id}/debit", response_model=OperationOut, tags=["Opérations"])
def debit_account(
    account_id: AccountId,
    body: AmountRequest,
    claims: Annotated[TokenClaims, Depends(require_permission("accounts:debit"))],
) -> OperationOut:
    """Débit d'un compte (JWT + permission accounts:debit)."""
    try:
        new_balance = db.debit(account_id, to_cents(body.amount))
    except db.AccountNotFoundError:
        raise HTTPException(status_code=404, detail="Compte introuvable.")
    except db.InsufficientFundsError:
        raise HTTPException(status_code=409, detail="Solde insuffisant.")
    logger.info(
        "operation=debit compte=%s montant=%.2f appelant=%s",
        account_id, body.amount, claims.subject,
    )
    return OperationOut(
        account_id=account_id,
        operation="debit",
        amount=body.amount,
        balance=cents_to_amount(new_balance),
    )


@router.post("/accounts/{account_id}/credit", response_model=OperationOut, tags=["Opérations"])
def credit_account(
    account_id: AccountId,
    body: AmountRequest,
    claims: Annotated[TokenClaims, Depends(require_permission("accounts:credit"))],
) -> OperationOut:
    """Crédit d'un compte (JWT + permission accounts:credit)."""
    try:
        new_balance = db.credit(account_id, to_cents(body.amount))
    except db.AccountNotFoundError:
        raise HTTPException(status_code=404, detail="Compte introuvable.")
    logger.info(
        "operation=credit compte=%s montant=%.2f appelant=%s",
        account_id, body.amount, claims.subject,
    )
    return OperationOut(
        account_id=account_id,
        operation="credit",
        amount=body.amount,
        balance=cents_to_amount(new_balance),
    )
