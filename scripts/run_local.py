"""Lance ACCOUNTS (port 8000) et PAYMENTS (port 8001) SANS Docker (Windows/Linux/macOS).

Usage :  python scripts/run_local.py vulnerable|secured [--fresh]

Utile pour développer ou déboguer ; la démonstration officielle (réseau Docker
avec conteneur attaquant) utilise docker compose.
Arrêt : Ctrl+C.
"""
import argparse
import os
import secrets
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

RACINE = Path(__file__).resolve().parent.parent


def lire_secret_env() -> str | None:
    if os.environ.get("JWT_SECRET"):
        return os.environ["JWT_SECRET"]
    fichier = RACINE / ".env"
    if fichier.exists():
        for ligne in fichier.read_text(encoding="utf-8").splitlines():
            if ligne.startswith("JWT_SECRET=") and len(ligne.split("=", 1)[1].strip()) >= 32:
                return ligne.split("=", 1)[1].strip()
    return None


def attendre(url: str, delai: float = 20) -> bool:
    fin = time.time() + delai
    while time.time() < fin:
        try:
            with urlopen(url, timeout=1):
                return True
        except (URLError, OSError):
            time.sleep(0.2)
    return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["vulnerable", "secured"])
    parser.add_argument("--fresh", action="store_true", help="repart de soldes neufs")
    args = parser.parse_args()

    donnees = RACINE / ".local-data" / args.mode
    if args.fresh and donnees.exists():
        shutil.rmtree(donnees)
    donnees.mkdir(parents=True, exist_ok=True)

    base = RACINE if args.mode == "secured" else RACINE / "versions" / "vulnerable"
    env = {
        **os.environ,
        "DATABASE_PATH": str(donnees / "accounts.db"),
        "PAYMENTS_DB_PATH": str(donnees / "payments.db"),
        "ACCOUNTS_URL": "http://127.0.0.1:8000",
    }
    if args.mode == "secured":
        secret = lire_secret_env()
        if secret is None:
            secret = secrets.token_hex(32)
            print("(JWT_SECRET absent : secret éphémère généré pour cette session)")
        env["JWT_SECRET"] = secret
    else:
        env.pop("JWT_SECRET", None)

    # SIGTERM (kill, docker stop...) arrête proprement les deux services
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))

    procs = []
    try:
        for service, port in (("accounts", 8000), ("payments", 8001)):
            procs.append(subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                 "--port", str(port)],
                cwd=base / service, env=env,
            ))
            if not attendre(f"http://127.0.0.1:{port}/health"):
                print(f"Le service {service} n'a pas démarré.")
                return 1
        print(f"\nMiniBank ({args.mode}) prêt : ACCOUNTS http://localhost:8000/docs | "
              f"PAYMENTS http://localhost:8001/docs\nCtrl+C pour arrêter.")
        while all(p.poll() is None for p in procs):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
    return 0


if __name__ == "__main__":
    sys.exit(main())
