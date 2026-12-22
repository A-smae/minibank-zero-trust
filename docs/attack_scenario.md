# Scénario d'attaque

**Cadre** : environnement MiniBank local uniquement. `attack/attack.py` refuse toute cible autre que `accounts`, `localhost`, `127.0.0.1`.

## Hypothèse

Un service tiers (compromis ou malveillant) est présent sur le réseau Docker `minibank-net` — le conteneur `attacker`. Il connaît l'URL interne d'ACCOUNTS (`http://accounts:8000`) mais ne possède **aucun secret**.

## Déroulement de `attack.py`

1. `GET /accounts/A001` : lecture du solde.
2. `POST /accounts/A001/credit {"amount": 500}` : tentative de crédit.
3. Affichage du code HTTP reçu.
4. `GET /accounts/A001` : solde après opération.

Commande : `docker compose -f docker-compose.<vulnerable|secured>.yml exec attacker python attack.py`

## Résultats observés (exécution locale sans Docker, soldes neufs, après un virement de 200 DH)

| Étape | Version vulnérable | Version sécurisée |
|---|---|---|
| Solde de A001 lu | HTTP 200 → 800 DH | HTTP 401 → illisible |
| Crédit +500 DH sans JWT | **HTTP 200** | **HTTP 401** |
| Solde de A001 après | 1300 DH (+500) | illisible (401) ; inchangé (vérifié par les tests) |
| Verdict | ATTAQUE RÉUSSIE | ATTAQUE BLOQUÉE |

> En version sécurisée, même la **lecture** est protégée (Zero Trust : tout est refusé par défaut sauf `/health`).
> Ces résultats proviennent d'une exécution locale (`scripts/run_local.py`). Les mêmes commandes via Docker n'ont pas pu être exécutées dans l'environnement de génération : refaites-les et ajoutez vos captures dans `docs/screenshots/`.

## Pourquoi ça marche en version vulnérable

Le réseau interne est traité comme une zone de confiance : être capable de joindre ACCOUNTS vaut autorisation. C'est la « confiance implicite ».

## Pourquoi c'est bloqué en version sécurisée

ACCOUNTS exige `Authorization: Bearer <JWT>` signé avec un secret que l'attaquant ne possède pas, avec le bon issuer, la bonne audience, l'identité `payments-service` et le rôle `payments`.
