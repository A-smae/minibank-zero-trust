"""Routes de PAYMENTS : virements bancaires entre deux comptes.

Déroulement d'un virement :
  1. validation Pydantic (comptes différents, montant > 0, 2 décimales max) ;
  2. pré-vérification de l'existence des deux comptes ;
  3. débit du compte source ;
  4. crédit du compte destinataire ;
  5. en cas d'échec du crédit : COMPENSATION (re-crédit du compte source).
Un virement partiellement exécuté n'est jamais présenté comme réussi.
"""
import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path

from . import journal
from .accounts_client import (
    AccountsClient,
    AccountsError,
    AccountsUnavailableError,
    get_accounts_client,
)
from .models import (
    TransferRecord,
    TransferRequest,
    TransferResponse,
    error_detail,
)

logger = logging.getLogger("payments.routes")
router = APIRouter()


def _map_error(exc: AccountsError) -> tuple[int, str]:
    """Traduit une erreur d'ACCOUNTS en (code HTTP, message) pour le client."""
    if isinstance(exc, AccountsUnavailableError):
        return 503, "Service ACCOUNTS indisponible."
    if exc.status_code == 404:
        return 404, "Compte introuvable."
    if exc.status_code == 409:
        return 409, "Solde insuffisant."
    if exc.status_code in (401, 403):
        # PAYMENTS n'est pas autorisé auprès d'ACCOUNTS : erreur de configuration.
        return 502, "ACCOUNTS a refusé l'authentification du service PAYMENTS."
    if exc.status_code == 422:
        return 422, "Données refusées par ACCOUNTS."
    return 502, "Réponse inattendue du service ACCOUNTS."


def execute_transfer(request: TransferRequest, client: AccountsClient) -> TransferResponse:
    """Exécute un virement avec compensation. Lève HTTPException en cas d'échec."""
    transfer_id = uuid.uuid4().hex
    journal.record_transfer(transfer_id, request.from_account, request.to_account, request.amount)
    logger.info(
        "virement=%s de=%s vers=%s montant=%.2f : démarrage",
        transfer_id, request.from_account, request.to_account, request.amount,
    )

    # Étapes 2 et 3 : pré-vérification puis débit. Un échec ici ne laisse aucune trace.
    try:
        client.get_account(request.from_account)
        client.get_account(request.to_account)
        debit_result = client.debit(request.from_account, request.amount)
    except AccountsError as exc:
        code, message = _map_error(exc)
        journal.update_status(transfer_id, "FAILED", f"{exc.status_code}: {exc.detail}")
        logger.warning("virement=%s échoué avant tout mouvement : %s", transfer_id, message)
        raise HTTPException(code, error_detail(transfer_id, "FAILED", message)) from exc

    # Étape 4 : crédit. S'il échoue, le débit déjà effectué doit être annulé.
    try:
        credit_result = client.credit(request.to_account, request.amount)
    except AccountsError as exc:
        logger.error("virement=%s : crédit impossible, compensation en cours", transfer_id)
        try:
            client.credit(request.from_account, request.amount)  # compensation
        except AccountsError as comp_exc:
            journal.update_status(
                transfer_id, "COMPENSATION_FAILED",
                f"credit: {exc.detail}; compensation: {comp_exc.detail}",
            )
            logger.critical("virement=%s : COMPENSATION ÉCHOUÉE, intervention manuelle", transfer_id)
            raise HTTPException(
                500,
                error_detail(
                    transfer_id, "COMPENSATION_FAILED",
                    "Virement incohérent : le compte source a été débité et n'a pas pu "
                    "être recrédité. Intervention manuelle requise.",
                ),
            ) from comp_exc
        journal.update_status(transfer_id, "COMPENSATED", f"credit: {exc.detail}")
        code, message = _map_error(exc)
        raise HTTPException(
            code if code != 404 else 502,
            error_detail(
                transfer_id, "COMPENSATED",
                f"{message} Le débit a été annulé (compensation réussie).",
            ),
        ) from exc

    journal.update_status(transfer_id, "COMPLETED")
    logger.info("virement=%s : terminé", transfer_id)
    return TransferResponse(
        transfer_id=transfer_id,
        status="COMPLETED",
        from_account=request.from_account,
        to_account=request.to_account,
        amount=request.amount,
        from_balance_after=debit_result["balance"],
        to_balance_after=credit_result["balance"],
        message="Virement effectué avec succès.",
    )


@router.get("/health", tags=["Santé"])
def health() -> dict:
    return {"status": "ok", "service": "payments", "mode": "secured"}


@router.post("/payments/transfer", response_model=TransferResponse, tags=["Virements"])
def transfer(
    body: TransferRequest,
    client: Annotated[AccountsClient, Depends(get_accounts_client)],
) -> TransferResponse:
    """Effectue un virement (PAYMENTS s'authentifie auprès d'ACCOUNTS avec un JWT)."""
    return execute_transfer(body, client)


@router.get("/payments/transfers/{transfer_id}", response_model=TransferRecord, tags=["Virements"])
def get_transfer(
    transfer_id: Annotated[str, Path(pattern=r"^[a-f0-9]{32}$")],
) -> TransferRecord:
    """Consulte le journal d'un virement."""
    row = journal.get_transfer(transfer_id)
    if row is None:
        raise HTTPException(404, "Virement introuvable.")
    return TransferRecord(**row)
