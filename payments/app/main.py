"""Point d'entrée du service PAYMENTS (version sécurisée Zero Trust)."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import get_settings
from .journal import init_journal
from .routes import router

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s [payments] %(message)s"
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    get_settings()  # échoue immédiatement si JWT_SECRET est absent/trop court
    init_journal()
    logging.getLogger("payments").info("PAYMENTS démarré en mode SÉCURISÉ (JWT émis vers ACCOUNTS)")
    yield


app = FastAPI(
    title="MiniBank — PAYMENTS (version sécurisée Zero Trust)",
    version="2.0.0",
    description="Virements bancaires. Chaque appel vers ACCOUNTS porte un JWT signé HS256.",
    lifespan=lifespan,
)
app.include_router(router)
