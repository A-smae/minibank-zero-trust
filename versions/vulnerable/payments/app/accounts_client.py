"""Client HTTP vers ACCOUNTS — VERSION VULNÉRABLE.

Aucun en-tête d'authentification n'est envoyé : PAYMENTS et ACCOUNTS se font
mutuellement confiance simplement parce qu'ils sont sur le même réseau.
"""
import logging

import httpx

from .config import get_settings

logger = logging.getLogger("payments.client")


class AccountsError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(f"ACCOUNTS a répondu {status_code} : {detail}")
        self.status_code = status_code
        self.detail = detail


class AccountsUnavailableError(AccountsError):
    def __init__(self, detail: str = "service ACCOUNTS injoignable"):
        super().__init__(503, detail)


class AccountsClient:
    def __init__(self, base_url: str | None = None, transport: httpx.BaseTransport | None = None):
        settings = get_settings()
        self._base_url = base_url or settings.accounts_url
        self._timeout = settings.http_timeout
        self._transport = transport

    def _request(self, method: str, path: str, json: dict | None = None) -> dict:
        try:
            with httpx.Client(
                base_url=self._base_url, timeout=self._timeout, transport=self._transport
            ) as http:
                response = http.request(method, path, json=json)  # <- pas d'Authorization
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
    return AccountsClient()
