"""Modèles Pydantic (validation des entrées et forme des réponses)."""
from pydantic import BaseModel, ConfigDict, Field, field_validator

CURRENCY = "DH"
MAX_AMOUNT = 1_000_000  # plafond par opération (garde-fou)


def to_cents(amount: float) -> int:
    """Convertit un montant en DH vers des centimes entiers."""
    return int(round(amount * 100))


def cents_to_amount(cents: int) -> float:
    """Convertit des centimes entiers vers un montant en DH."""
    return cents / 100


class AmountRequest(BaseModel):
    """Corps des requêtes de débit/crédit."""

    model_config = ConfigDict(extra="forbid")  # refuse les champs inattendus

    # strict=True : refuse les chaînes ("200") et les booléens.
    amount: float = Field(
        ...,
        gt=0,
        le=MAX_AMOUNT,
        strict=True,
        allow_inf_nan=False,
        description="Montant en DH (strictement positif, 2 décimales maximum)",
        examples=[200],
    )

    @field_validator("amount")
    @classmethod
    def deux_decimales_maximum(cls, value: float) -> float:
        if abs(value * 100 - round(value * 100)) > 1e-6:
            raise ValueError("le montant ne doit pas dépasser 2 décimales")
        return value


class AccountOut(BaseModel):
    id: str
    owner: str
    balance: float
    currency: str = CURRENCY


class OperationOut(BaseModel):
    account_id: str
    operation: str
    amount: float
    balance: float
    currency: str = CURRENCY
