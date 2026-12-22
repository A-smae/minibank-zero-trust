"""Point d'entrée du service ACCOUNTS (version sécurisée Zero Trust)."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import get_settings
from .database import init_db
from .routes import router

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s [accounts] %(message)s"
)
logger = logging.getLogger("accounts")


@asynccontextmanager
async def lifespan(_: FastAPI):
    get_settings()  # échoue immédiatement si JWT_SECRET est absent/trop court
    init_db()
    logger.info("ACCOUNTS démarré en mode SÉCURISÉ (JWT obligatoire)")
    yield


app = FastAPI(
    title="MiniBank — ACCOUNTS (version sécurisée Zero Trust)",
    version="2.0.0",
    description=(
        "Gestion des comptes. Toutes les routes bancaires exigent un JWT HS256 "
        "émis par PAYMENTS (issuer `minibank`, audience `accounts-service`, rôle `payments`)."
    ),
    lifespan=lifespan,
)
app.include_router(router)
