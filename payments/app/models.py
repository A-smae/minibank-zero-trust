"""Modèles Pydantic de PAYMENTS."""
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

MAX_AMOUNT = 1_000_000
ACCOUNT_PATTERN = r"^[A-Za-z0-9_-]{1,20}$"


class TransferRequest(BaseModel):
    """Demande de virement."""

    model_config = ConfigDict(extra="forbid")

    from_account: str = Field(..., pattern=ACCOUNT_PATTERN, examples=["A001"])
    to_account: str = Field(..., pattern=ACCOUNT_PATTERN, examples=["A002"])
    amount: float = Field(
        ..., gt=0, le=MAX_AMOUNT, strict=True, allow_inf_nan=False, examples=[200]
    )

    @field_validator("amount")
    @classmethod
    def deux_decimales_maximum(cls, value: float) -> float:
        if abs(value * 100 - round(value * 100)) > 1e-6:
            raise ValueError("le montant ne doit pas dépasser 2 décimales")
        return value

    @model_validator(mode="after")
    def comptes_differents(self) -> "TransferRequest":
        if self.from_account == self.to_account:
            raise ValueError("le compte source et le compte destinataire doivent être différents")
        return self


class TransferResponse(BaseModel):
    transfer_id: str
    status: str
    from_account: str
    to_account: str
    amount: float
    currency: str = "DH"
    from_balance_after: float
    to_balance_after: float
    message: str


class TransferRecord(BaseModel):
    transfer_id: str
    from_account: str
    to_account: str
    amount: float
    status: str
    detail: str | None = None
    created_at: str
    updated_at: str


def error_detail(transfer_id: str, status: str, message: str) -> dict[str, Any]:
    """Corps d'erreur homogène pour les virements non aboutis."""
    return {"transfer_id": transfer_id, "status": status, "message": message}
