# Projet 5 — Zero Trust Microservices (Light) : MiniBank

> **De la confiance implicite à l'autorisation explicite.**

## 1. Présentation du projet

MiniBank est une mini-application bancaire composée de **deux microservices** FastAPI :

| Service | Port | Rôle |
|---|---|---|
| **ACCOUNTS** | 8000 | Comptes, soldes, débit, crédit, vérification d'identité et de rôle |
| **PAYMENTS** | 8001 | Virements, appel d'ACCOUNTS, génération et envoi du JWT |

Le projet existe en **deux versions exécutables indépendamment** :

- **Vulnérable** : ACCOUNTS fait implicitement confiance à tout appelant du réseau. Un conteneur tiers (`attacker`) peut modifier un solde sans autorisation.
- **Sécurisée (Zero Trust)** : chaque requête inter-services doit porter un **JWT HS256** vérifié (signature, expiration, issuer, audience, identité, rôle).

## 2. Objectifs pédagogiques

1. Comprendre le risque de la *confiance implicite* entre microservices.
2. Reproduire une attaque simple dans un environnement local contrôlé.
3. Mettre en œuvre l'authentification inter-services par JWT (PyJWT).
4. Distinguer **authentification (401)** et **autorisation (403)**.
5. Tester la sécurité de façon automatisée (Pytest) et la démontrer avant/après.

## 3. Architecture

```
                 réseau Docker « minibank-net »
 ┌───────────┐  POST /payments/transfer   ┌────────────┐  Authorization: Bearer <JWT>  ┌────────────┐
 │  Client   │ ─────────────────────────► │  PAYMENTS  │ ────────────────────────────► │  ACCOUNTS  │
 │ (Swagger) │       localhost:8001       │   :8001    │   (version sécurisée seule)   │   :8000    │
 └───────────┘                            └────────────┘                               └─────▲──────┘
                                                                                             │ requête directe SANS JWT
                                                                                       ┌─────┴──────┐
                                                                                       │  attacker  │ (aucun port publié)
                                                                                       └────────────┘
```

Détails : [`docs/architecture.md`](docs/architecture.md).

## 4. Technologies utilisées

Python 3.12 · FastAPI 0.168.1 · Uvicorn 0.57.0 · Pydantic 2.14.4 · PyJWT 2.7.0 · HTTPX 0.29.0 · SQLite · Pytest 9.2.0 · Docker / Docker Compose.
(Versions **testées** ; elles sont épinglées dans les `requirements.txt`.)

## 5. Prérequis

- **Docker Desktop** (Windows/macOS) ou Docker Engine + plugin Compose v2 (Linux). Vérification : `docker compose version`.
- **Python 3.12+** (pour générer le secret, lancer les tests et le lanceur local).
- Linux/macOS/Git Bash/WSL : `bash` et `curl` pour les scripts `scripts/*.sh`.
  Sous Windows PowerShell, utilisez les commandes équivalentes indiquées ci-dessous.

## 6. Installation

```bash
git clone <depot> minibank-zero-trust    
cd minibank-zero-trust
python -m venv .venv
# Linux/macOS :   source .venv/bin/activate
# Windows (PowerShell) :   .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

Génération du secret JWT (obligatoire pour la version sécurisée) :

```bash
python scripts/make_env.py        # Windows : python scripts\make_env.py
```

Cela crée `.env` avec un `JWT_SECRET` aléatoire de 64 caractères. **Ce fichier n'est jamais versionné** (`.gitignore`) et aucun secret n'est écrit dans le code.

## 7. Lancement de la version vulnérable

```bash
docker compose -f docker-compose.vulnerable.yml up --build
```

- ACCOUNTS (Swagger) : http://localhost:8000/docs
- PAYMENTS (Swagger) : http://localhost:8001/docs

> Les deux versions utilisent les mêmes ports : **arrêtez l'une avant de lancer l'autre** (`Ctrl+C` puis `docker compose -f <fichier> down`). Leurs volumes sont distincts (projets Compose `minibank-vulnerable` et `minibank-secured`) : aucun conflit de données.

## 8. Démonstration de l'attaque (version vulnérable)

Dans un second terminal.

**Linux / macOS / Git Bash**

```bash
curl -s http://localhost:8000/accounts                       # soldes initiaux
curl -s -X POST http://localhost:8001/payments/transfer \
  -H "Content-Type: application/json" \
  -d '{"from_account":"A001","to_account":"A002","amount":200}'
docker compose -f docker-compose.vulnerable.yml exec attacker python attack.py
```

**Windows PowerShell**

```powershell
Invoke-RestMethod http://localhost:8000/accounts
Invoke-RestMethod -Method Post -Uri http://localhost:8001/payments/transfer `
  -ContentType "application/json" `
  -Body '{"from_account":"A001","to_account":"A002","amount":200}'
docker compose -f docker-compose.vulnerable.yml exec attacker python attack.py
```

Résultat attendu (soldes neufs) : après le virement A001 = 800 DH, A002 = 700 DH ; puis l'attaque affiche **HTTP 200**, A001 passe à **1300 DH** et le verdict `ATTAQUE RÉUSSIE`. (Sur des soldes neufs sans virement préalable : 1000 → 1500 DH.)

Démo automatisée (bash) : `./scripts/demo_before.sh`

## 9. Lancement de la version sécurisée

```bash
docker compose -f docker-compose.vulnerable.yml down        # libère les ports
python scripts/make_env.py                                  # si .env n'existe pas encore
docker compose -f docker-compose.secured.yml up --build
```

`docker compose up --build` (sans `-f`) lance aussi la version sécurisée.
Si `JWT_SECRET` est absent ou trop court (< 32 caractères), Compose ou le service refuse de démarrer.

## 10. Démonstration du JWT

```bash
# 1. Virement normal : PAYMENTS génère un JWT et l'envoie à ACCOUNTS -> accepté
curl -s -X POST http://localhost:8001/payments/transfer -H "Content-Type: application/json" \
  -d '{"from_account":"A001","to_account":"A002","amount":200}'

# 2. Même attaque que précédemment, SANS JWT -> HTTP 401
docker compose -f docker-compose.secured.yml exec attacker python attack.py

# 3. Matrice complète (JWT valide, mauvais rôle, expiré, signature fausse...)
python -m pytest attack/test_unauthorized.py -v
```

| Cas | Code attendu |
|---|---|
| Pas de JWT / JWT invalide / expiré / mauvaise signature / mauvais issuer / mauvaise audience | **401** |
| JWT valide mais mauvais rôle ou mauvaise identité de service | **403** |
| JWT valide de PAYMENTS (rôle `payments`) | **200** |


Dans Swagger (http://localhost:8000/docs) le bouton *Authorize* permet de coller un JWT. Démo automatisée : `./scripts/demo_after.sh`.

### Générer un JWT de test

En version sécurisée, ACCOUNTS refuse toute requête sans jeton (401). Pour tester à la main :

```bash
python scripts/make_token.py            # jeton du rôle payments (accepté)
python scripts/make_token.py attacker   # mauvais rôle (refusé en 403)
```

Le script lit `JWT_SECRET` dans `.env` et affiche un JWT valable 5 minutes. Utilisez-le dans Swagger (bouton **Authorize**, sans écrire `Bearer`) ou avec l'en-tête `Authorization: Bearer <jeton>`.

⚠ Outil de test : il suppose qu'on possède le secret. Ne partagez jamais `.env`.

## 11. Tests

```bash
# Tous les tests unitaires/intégration (sans Docker) :
python scripts/run_tests.py

# Ou suite par suite (chaque service possède un package `app`, donc on lance séparément) :
python -m pytest accounts          # 77 tests : fonctionnel + sécurité JWT/rôles
python -m pytest payments          # 20 tests : virements, compensation, JWT transmis
python -m pytest versions/vulnerable/accounts
python -m pytest versions/vulnerable/payments

# Tests de démonstration avant/après (une pile doit tourner, vulnérable OU sécurisée) :
python -m pytest attack/test_unauthorized.py -v
```

Les tests de `payments/` démarrent un **vrai** ACCOUNTS (uvicorn, base temporaire) : PAYMENTS génère réellement un JWT que ACCOUNTS vérifie. Aucune vérification n'est désactivée pour les tests.

Lancement **sans Docker** (développement) : `python scripts/run_local.py secured` (ou `vulnerable`).

## 12. Arrêt et réinitialisation

```bash
docker compose -f docker-compose.secured.yml down          # arrêt (soldes conservés)
docker compose -f docker-compose.vulnerable.yml down
docker compose -f docker-compose.secured.yml down -v       # arrêt + suppression des données
./scripts/stop.sh      # arrête les deux versions
./scripts/reset.sh     # arrête et réinitialise les soldes (A001=1000, A002=500)
```

## 13. Arborescence du projet

```
minibank-zero-trust/
├── accounts/            # ACCOUNTS — version SÉCURISÉE (référence) : app/, tests/, Dockerfile
├── payments/            # PAYMENTS — version SÉCURISÉE (référence) : app/, tests/, Dockerfile
├── attack/              # attack.py, test_unauthorized.py, Dockerfile (conteneur « attacker »)
├── versions/
│   ├── vulnerable/      # ACCOUNTS + PAYMENTS sans authentification (code complet + tests)
│   └── secured/         # renvoie vers accounts/ et payments/ (pas de copie, voir README)
├── scripts/             # start/stop/reset/demo_before/demo_after (.sh), make_env.py, run_local.py, run_tests.py
├── docs/                # architecture, installation, attaque, sécurité, répartition des tâches
├── docker-compose.yml / .secured.yml / .vulnerable.yml
├── .env.example  requirements-dev.txt  .gitignore  LICENSE
```

## 14. Limites et perspectives

- **Secret partagé HS256** : acceptable pédagogiquement ; en production, préférer RS256/ES256 (clé privée chez PAYMENTS seulement) ou mTLS/SPIFFE.
- **Pas de rejeu bloqué** : le `jti` est émis mais pas mémorisé ; un jeton volé reste valable jusqu'à son expiration (5 min). Perspective : cache des `jti`.
- **Pas de TLS** entre conteneurs ; **pas d'authentification des utilisateurs finaux** auprès de PAYMENTS (hors périmètre : on sécurise uniquement l'inter-services).
- **Rotation du secret** manuelle ; pas de gestionnaire de secrets (Vault, Docker secrets).
- **Compensation** simple (re-crédit) sans file de reprise ; un échec de compensation est journalisé (`COMPENSATION_FAILED`) mais à traiter manuellement.
- **Pas de limitation de débit** ni de segmentation réseau (une politique réseau empêcherait l'attaquant de joindre ACCOUNTS).
- Le script d'attaque n'accepte que les hôtes `accounts`, `localhost`, `127.0.0.1`.

Documentation détaillée : [`docs/`](docs/) · Répartition du travail : [`docs/task_distribution.md`](docs/task_distribution.md) · Rapport : [`report/rapport_zero_trust.pdf`](report/rapport_zero_trust.pdf).
