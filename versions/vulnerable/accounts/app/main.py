"""Point d'entrée d'ACCOUNTS — VERSION VULNÉRABLE (confiance implicite)."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .database import init_db
from .routes import router

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s [accounts] %(message)s"
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    logging.getLogger("accounts").warning(
        "ACCOUNTS démarré en mode VULNÉRABLE : aucune authentification (démo pédagogique)"
    )
    yield


app = FastAPI(
    title="MiniBank — ACCOUNTS (version VULNÉRABLE)",
    version="1.0.0",
    description="Version pédagogique SANS authentification : ne jamais déployer.",
    lifespan=lifespan,
)
app.include_router(router)
