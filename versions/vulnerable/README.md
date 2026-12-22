# Version vulnérable (confiance implicite)

Code complet et exécutable de la version **sans authentification** :

- `accounts/` : ACCOUNTS sans aucun contrôle d'identité (aucun JWT, aucun rôle).
- `payments/` : PAYMENTS qui appelle ACCOUNTS sans en-tête `Authorization`.

Lancement : `docker compose -f docker-compose.vulnerable.yml up --build` (depuis la racine).
Sans Docker : `python scripts/run_local.py vulnerable`.
Tests : `cd versions/vulnerable/accounts && python -m pytest` (idem pour `payments`).

⚠ À des fins pédagogiques uniquement : ne jamais déployer.
