# Architecture

## Vue d'ensemble

| Composant | Image | Port hôte | Rôle |
|---|---|---|---|
| `accounts` | `./accounts` (sécurisé) ou `./versions/vulnerable/accounts` | 127.0.0.1:8000 | API des comptes + SQLite (`/data/accounts.db`) |
| `payments` | `./payments` ou `./versions/vulnerable/payments` | 127.0.0.1:8001 | API de virements + journal SQLite (`/data/payments.db`) |
| `attacker` | `./attack` | aucun | Service tiers qui joint `http://accounts:8000` |

Tous sont sur le réseau bridge `minibank-net`. Les ports hôte sont liés à `127.0.0.1` (non exposés au réseau local).
Les deux configurations (`minibank-vulnerable`, `minibank-secured`) ont des volumes séparés.

## Flux d'un virement (version sécurisée)

```
Client ──POST /payments/transfer──► PAYMENTS
  1. validation Pydantic (comptes différents, montant > 0, 2 décimales)
  2. journal : PENDING
  3. GET  /accounts/{src}, /accounts/{dst}     ┐
  4. POST /accounts/{src}/debit                │ chaque appel : Authorization: Bearer <JWT neuf>
  5. POST /accounts/{dst}/credit               ┘
  6. si l'étape 5 échoue -> POST /accounts/{src}/credit (compensation)
  7. journal : COMPLETED | FAILED | COMPENSATED | COMPENSATION_FAILED
```

## ACCOUNTS : modules

- `config.py` : lecture de l'environnement, **refus de démarrer** si `JWT_SECRET` < 32 caractères.
- `database.py` : SQLite, soldes en **centimes entiers**, débit atomique (`UPDATE … WHERE balance_cents >= ?`).
- `models.py` : Pydantic (montant `> 0`, `≤ 1 000 000`, 2 décimales, mode strict, champs inconnus refusés).
- `security.py` : `verify_token` (401) et `require_permission` (403).
- `routes.py` : routes ; `main.py` : application + `lifespan`.

## PAYMENTS : modules

- `jwt_manager.py` : création du JWT (HS256, 5 min).
- `accounts_client.py` : client HTTPX qui ajoute l'en-tête `Authorization`.
- `routes.py` : orchestration du virement et compensation ; `journal.py` : trace SQLite.

## Différences entre versions

Voir `./scripts/diff_versions.sh`. En résumé : la version vulnérable n'a ni `security.py`, ni `jwt_manager.py`, ni secret ; ses routes n'ont aucune dépendance d'authentification.
