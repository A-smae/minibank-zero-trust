# Version sécurisée (Zero Trust)

Pour éviter toute duplication de code (et toute divergence entre deux copies),
la version sécurisée **est le code de référence du projet**, situé à la racine :

- `../../accounts/`  : ACCOUNTS avec vérification JWT + rôles (`app/security.py`).
- `../../payments/`  : PAYMENTS qui génère et transmet le JWT (`app/jwt_manager.py`).

Lancement : `docker compose -f docker-compose.secured.yml up --build` (depuis la racine).
Sans Docker : `python scripts/run_local.py secured`.

Pour visualiser précisément ce qui change entre les deux versions :

    ./scripts/diff_versions.sh
