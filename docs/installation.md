# Installation détaillée

## Windows 10/11 (Docker Desktop)

1. Installer Docker Desktop (backend WSL 2 recommandé) et Python 3.12+ ; vérifier : `docker compose version`, `python --version` (ou `py --version`).
2. Ouvrir PowerShell dans le dossier du projet :
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1          # si bloqué : Set-ExecutionPolicy -Scope Process RemoteSigned
   pip install -r requirements-dev.txt
   python scripts\make_env.py
   ```
3. Version vulnérable : `docker compose -f docker-compose.vulnerable.yml up --build`
4. Version sécurisée : `docker compose -f docker-compose.secured.yml up --build`
5. Les scripts `.sh` s'exécutent dans **Git Bash** ou **WSL** ; sinon utiliser les commandes `docker compose` / `Invoke-RestMethod` du README.

## Linux / macOS

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/make_env.py
./scripts/start.sh vulnerable      # ou : secured
```

## Sans Docker

```bash
python scripts/run_local.py vulnerable   # ou secured ; Ctrl+C pour arrêter
```
(ACCOUNTS : :8000, PAYMENTS : :8001 ; données dans `.local-data/`, ignoré par git.)

## Dépannage

| Symptôme | Cause / solution |
|---|---|
| `JWT_SECRET manquant` | Lancer `python scripts/make_env.py` |
| `port is already allocated` | Une autre version tourne : `./scripts/stop.sh` ou `docker compose -f … down` |
| Conteneur `accounts` redémarre | `docker compose -f … logs accounts` ; vérifier la longueur du secret (≥ 32) |
| Soldes inattendus | `./scripts/reset.sh` (ou `down -v`) |
| Fins de ligne CRLF dans les `.sh` | `.gitattributes` force LF ; sinon `dos2unix scripts/*.sh` |
