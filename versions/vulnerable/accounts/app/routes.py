"""Routes d'ACCOUNTS — VERSION VULNÉRABLE (à des fins pédagogiques uniquement).

FAILLE : aucune route n'authentifie l'appelant. ACCOUNTS fait implicitement
confiance à tout client capable d'atteindre le réseau. Un service tiers
(ou un attaquant déjà présent sur le réseau Docker) peut donc créditer ou
débiter n'importe quel compte.
"""
import logging
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path

from . import database as db
from .models import AccountOut, AmountRequest, OperationOut, cents_to_amount, to_cents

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
    return {"status": "ok", "service": "accounts", "mode": "vulnerable"}


@router.get("/accounts", response_model=list[AccountOut], tags=["Comptes"])
def list_accounts() -> list[AccountOut]:
    """Liste des comptes — AUCUNE authentification."""
    return [_account_out(row) for row in db.list_accounts()]


@router.get("/accounts/{account_id}", response_model=AccountOut, tags=["Comptes"])
def get_account(account_id: AccountId) -> AccountOut:
    """Consultation d'un compte — AUCUNE authentification."""
    row = db.get_account(account_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Compte introuvable.")
    return _account_out(row)


@router.post("/accounts/{account_id}/debit", response_model=OperationOut, tags=["Opérations"])
def debit_account(account_id: AccountId, body: AmountRequest) -> OperationOut:
    """Débit — AUCUNE authentification (l'appelant n'est même pas identifié)."""
    try:
        new_balance = db.debit(account_id, to_cents(body.amount))
    except db.AccountNotFoundError:
        raise HTTPException(status_code=404, detail="Compte introuvable.")
    except db.InsufficientFundsError:
        raise HTTPException(status_code=409, detail="Solde insuffisant.")
    logger.info("operation=debit compte=%s montant=%.2f appelant=non-authentifie", account_id, body.amount)
    return OperationOut(
        account_id=account_id, operation="debit", amount=body.amount,
        balance=cents_to_amount(new_balance),
    )


@router.post("/accounts/{account_id}/credit", response_model=OperationOut, tags=["Opérations"])
def credit_account(account_id: AccountId, body: AmountRequest) -> OperationOut:
    """Crédit — AUCUNE authentification : c'est la faille démontrée par l'attaque."""
    try:
        new_balance = db.credit(account_id, to_cents(body.amount))
    except db.AccountNotFoundError:
        raise HTTPException(status_code=404, detail="Compte introuvable.")
    logger.info("operation=credit compte=%s montant=%.2f appelant=non-authentifie", account_id, body.amount)
    return OperationOut(
        account_id=account_id, operation="credit", amount=body.amount,
        balance=cents_to_amount(new_balance),
    )
