# Sécurité : JWT, rôles et contrôles

## Contenu du JWT émis par PAYMENTS

| Claim | Valeur | Contrôle côté ACCOUNTS |
|---|---|---|
| `iss` | `minibank` | égal à l'émetteur attendu → sinon 401 |
| `aud` | `accounts-service` | égal à l'audience attendue → sinon 401 |
| `sub` | `payments-service` | égal à l'identité autorisée → sinon 403 |
| `role` | `payments` | présent dans la matrice RBAC → sinon 403 |
| `iat`, `exp` | émission, +5 min | `exp` dépassé → 401 (tolérance d'horloge 5 s) |
| `jti` | UUID | journalisation / traçabilité (pas de blocage du rejeu) |

Algorithme : **HS256**, clé = variable d'environnement `JWT_SECRET` (≥ 32 caractères, refus de démarrer sinon).

## Ordre des contrôles

1. En-tête `Authorization: Bearer …` absent ou non Bearer → **401**.
2. `jwt.decode(..., algorithms=["HS256"], issuer=…, audience=…, options={"require": [exp, iat, iss, aud, sub]})` : signature, expiration, issuer, audience, claims obligatoires → **401** à la moindre erreur.
3. `sub` ≠ `payments-service` → **403**.
4. Rôle absent de `ROLE_PERMISSIONS` ou permission manquante → **403**.

## Matrice rôle → permissions

| Rôle | accounts:read | accounts:debit | accounts:credit |
|---|---|---|---|
| `payments` | oui | oui | oui |
| tout autre rôle | non | non | non |

## Bonnes pratiques appliquées

- Liste blanche d'algorithmes : un jeton `alg=none` ou `HS512` est refusé (testé).
- Message d'erreur 401 **générique** ; le motif exact (ex. `ExpiredSignatureError`) n'est que dans les logs, **jamais le jeton**.
- Aucun contournement de la sécurité pour les tests : les tests fabriquent de vrais jetons.
- Validation stricte des entrées (identifiants de compte par regex, montants bornés, champs inconnus refusés) ; requêtes SQL paramétrées.
- Soldes en centimes entiers ; débit atomique (pas de course « lire puis écrire »).
- Conteneurs non-root ; ports publiés sur `127.0.0.1` ; le conteneur `attacker` ne publie aucun port et ne reçoit pas le secret.

## Limites connues

Secret partagé symétrique, pas de blocage du rejeu, pas de TLS, pas de rotation automatique du secret (voir README §14).
