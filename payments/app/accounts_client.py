"""Client HTTP vers ACCOUNTS.

Chaque appel génère un JWT frais et le transmet dans l'en-tête
`Authorization: Bearer <jeton>` : ACCOUNTS ne fait jamais confiance à PAYMENTS
"par défaut", il revérifie l'identité à chaque requête.
"""
import logging

import httpx

from .config import get_settings
from .jwt_manager import create_service_token

logger = logging.getLogger("payments.client")


class AccountsError(Exception):
    """ACCOUNTS a répondu par une erreur HTTP (code et message conservés)."""

    def __init__(self, status_code: int, detail: str):
        super().__init__(f"ACCOUNTS a répondu {status_code} : {detail}")
        self.status_code = status_code
        self.detail = detail


class AccountsUnavailableError(AccountsError):
    """ACCOUNTS est injoignable (réseau, délai dépassé)."""

    def __init__(self, detail: str = "service ACCOUNTS injoignable"):
        super().__init__(503, detail)


class AccountsClient:
    def __init__(self, base_url: str | None = None, transport: httpx.BaseTransport | None = None):
        settings = get_settings()
        self._base_url = base_url or settings.accounts_url
        self._timeout = settings.http_timeout
        self._transport = transport  # injectable pour les tests

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {create_service_token()}"}

    def _request(self, method: str, path: str, json: dict | None = None) -> dict:
        try:
            with httpx.Client(
                base_url=self._base_url, timeout=self._timeout, transport=self._transport
            ) as http:
                response = http.request(method, path, json=json, headers=self._headers())
        except httpx.HTTPError as exc:
            logger.error("appel ACCOUNTS impossible : %s", type(exc).__name__)
            raise AccountsUnavailableError() from exc
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", "erreur")
            except ValueError:
                detail = "erreur"
            raise AccountsError(response.status_code, str(detail))
        return response.json()

    def get_account(self, account_id: str) -> dict:
        return self._request("GET", f"/accounts/{account_id}")

    def debit(self, account_id: str, amount: float) -> dict:
        return self._request("POST", f"/accounts/{account_id}/debit", {"amount": amount})

    def credit(self, account_id: str, amount: float) -> dict:
        return self._request("POST", f"/accounts/{account_id}/credit", {"amount": amount})


def get_accounts_client() -> AccountsClient:
    """Dépendance FastAPI (remplaçable dans les tests)."""
    return AccountsClient()
