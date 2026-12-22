# Répartition du travail (3 membres) et planning

## Membre 1 — ACCOUNTS et sécurité

**Responsabilités**
- API des comptes (`accounts/app/routes.py`, `models.py`, `database.py`) : gestion des soldes, routes de débit et crédit.
- Vérification JWT et vérification des rôles (`accounts/app/security.py`, `config.py`).
- Tests de sécurité (`accounts/tests/test_security.py`) et tests fonctionnels d'ACCOUNTS.
- Rédaction de la partie **« Autorisation, rôles et contrôles de sécurité »** (rapport page 6, `docs/security.md`).
- Présentation orale : la sécurisation d'ACCOUNTS (401 vs 403, ordre des contrôles, liste blanche d'algorithmes).

**Livrables** : dossier `accounts/`, `versions/vulnerable/accounts/`, `docs/security.md`.

## Membre 2 — PAYMENTS et authentification

**Responsabilités**
- API des virements (`payments/app/routes.py`), journal, compensation en cas d'échec du crédit.
- Communication HTTP avec ACCOUNTS (`accounts_client.py`).
- Génération et transmission du JWT (`jwt_manager.py`).
- Tests fonctionnels de PAYMENTS (`payments/tests/test_payments.py`).
- Rédaction de la partie **« Authentification inter-services »** (rapport page 5).
- Présentation orale : le fonctionnement du JWT (structure, claims, signature, expiration).

**Livrables** : dossier `payments/`, `versions/vulnerable/payments/`.

## Membre 3 — Infrastructure et attaque

**Responsabilités**
- Docker Compose (3 fichiers), réseau Docker, healthchecks, volumes, configuration des conteneurs.
- Script d'attaque (`attack/attack.py`) et conteneur `attacker`.
- Démonstration avant/après (`scripts/demo_*.sh`) et tests d'intégration (`attack/test_unauthorized.py`).
- Rédaction de la partie **« Architecture et attaque »** (rapport pages 2 à 4, `docs/architecture.md`, `docs/attack_scenario.md`).
- Présentation orale : la démonstration en direct.

**Livrables** : `docker-compose*.yml`, `attack/`, `scripts/`, `docs/architecture.md`, `docs/attack_scenario.md`, `docs/installation.md`.

## Responsabilités partagées

README, relecture croisée du code, assemblage du rapport PDF, captures d'écran (`docs/screenshots/`), répétition de la soutenance.

## Planning sur deux semaines

| Jour | Membre 1 (ACCOUNTS) | Membre 2 (PAYMENTS) | Membre 3 (Infra / attaque) |
|---|---|---|---|
| **S1 J1** | Lecture du sujet, choix des modèles de données | Lecture du sujet, conception du flux de virement | Mise en place du dépôt, arborescence, `.gitignore` |
| **S1 J2** | Version vulnérable d'ACCOUNTS (routes, SQLite) | Version vulnérable de PAYMENTS (client HTTP) | Dockerfiles et `docker-compose.vulnerable.yml` |
| **S1 J3** | Tests fonctionnels d'ACCOUNTS | Compensation + journal des virements | Script `attack.py`, conteneur `attacker` |
| **S1 J4** | Validation Pydantic, cas d'erreur | Tests fonctionnels de PAYMENTS | Démonstration de l'attaque (version vulnérable) |
| **S1 J5** | **Jalon 1** : version vulnérable complète et démontrée (revue commune) | | |
| **S2 J1** | `security.py` : vérification JWT (401) | `jwt_manager.py` : génération du JWT | `docker-compose.secured.yml`, gestion du `.env` |
| **S2 J2** | Rôles et permissions (403) | Transmission du JWT dans `accounts_client.py` | Healthchecks, `make_env.py`, scripts start/stop/reset |
| **S2 J3** | Tests de sécurité (expiré, signature, issuer, audience, rôle) | Tests : JWT transmis, secret divergent | `test_unauthorized.py`, `demo_after.sh` |
| **S2 J4** | Rédaction « Autorisation et rôles » | Rédaction « Authentification inter-services » | Rédaction « Architecture et attaque », captures d'écran |
| **S2 J5** | **Jalon 2** : assemblage du rapport, relecture croisée, répétition de la démonstration et de la soutenance | | |
