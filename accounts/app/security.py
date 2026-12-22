"""Sécurité Zero Trust d'ACCOUNTS : vérification des JWT et des autorisations.

Principe : "ne jamais faire confiance, toujours vérifier". Chaque requête vers
une route protégée doit présenter un JWT valide. Contrôles effectués :

  1. présence d'un en-tête  Authorization: Bearer <jeton>      -> sinon 401
  2. signature HS256 correcte (secret partagé)                 -> sinon 401
  3. jeton non expiré (exp) et date d'émission cohérente (iat) -> sinon 401
  4. émetteur (iss)  == "minibank"                             -> sinon 401
  5. destinataire (aud) == "accounts-service"                  -> sinon 401
  6. identité du service (sub) == "payments-service"           -> sinon 403
  7. rôle présent dans la table rôle -> permissions            -> sinon 403

Il n'existe AUCUN mode de contournement (pas de variable "désactiver la
sécurité") : même les tests passent par de vrais jetons signés.
"""
import logging
from dataclasses import dataclass
from typing import Annotated, Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import get_settings

logger = logging.getLogger("accounts.security")

# Matrice RBAC : rôle -> permissions accordées.
# Un rôle inconnu n'a aucune permission (refus par défaut).
ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "payments": frozenset({"accounts:read", "accounts:debit", "accounts:credit"}),
}

# auto_error=False : on gère nous-mêmes l'absence de jeton pour renvoyer 401
# (et non le 403 par défaut de certaines versions de FastAPI).
bearer_scheme = HTTPBearer(
    auto_error=False, description="JWT HS256 émis par le service PAYMENTS"
)


@dataclass(frozen=True)
class TokenClaims:
    """Revendications extraites d'un jeton valide."""

    subject: str
    role: str
    token_id: str | None


def _unauthorized() -> HTTPException:
    # Message volontairement générique : on ne dit pas à un attaquant
    # POURQUOI le jeton est refusé (le motif exact est dans les logs serveur).
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentification requise : jeton absent ou invalide.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def _forbidden(message: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=message)


def decode_token(token: str) -> dict:
    """Vérifie signature, expiration, issuer et audience ; retourne les claims."""
    settings = get_settings()
    return jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],  # liste blanche : HS256 uniquement
        issuer=settings.jwt_issuer,
        audience=settings.jwt_audience,
        leeway=5,  # tolérance de 5 s sur les horloges des conteneurs
        options={"require": ["exp", "iat", "iss", "aud", "sub"]},
    )


def verify_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> TokenClaims:
    """Dépendance FastAPI : authentifie l'appelant (401 en cas d'échec)."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        logger.warning("refus 401 : en-tête Authorization absent ou non Bearer")
        raise _unauthorized()
    try:
        payload = decode_token(credentials.credentials)
    except jwt.InvalidTokenError as exc:
        # On journalise le TYPE d'erreur (ex. ExpiredSignatureError), jamais le jeton.
        logger.warning("refus 401 : jeton rejeté (%s)", type(exc).__name__)
        raise _unauthorized() from exc
    role = payload.get("role")
    return TokenClaims(
        subject=str(payload["sub"]),
        role=role if isinstance(role, str) else "",
        token_id=payload.get("jti"),
    )


def require_permission(permission: str) -> Callable[..., TokenClaims]:
    """Fabrique une dépendance qui exige une permission précise (403 sinon)."""

    def dependency(
        claims: Annotated[TokenClaims, Depends(verify_token)],
    ) -> TokenClaims:
        settings = get_settings()
        if claims.subject != settings.allowed_service_id:
            logger.warning("refus 403 : identité de service non autorisée (%s)", claims.subject)
            raise _forbidden("Accès refusé : identité de service non autorisée.")
        granted = ROLE_PERMISSIONS.get(claims.role, frozenset())
        if permission not in granted:
            logger.warning(
                "refus 403 : rôle '%s' sans la permission '%s'", claims.role, permission
            )
            raise _forbidden("Accès refusé : rôle insuffisant pour cette opération.")
        return claims

    return dependency
