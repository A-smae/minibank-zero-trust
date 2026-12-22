"""Point d'entrée de PAYMENTS — VERSION VULNÉRABLE."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .journal import init_journal
from .routes import router

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s [payments] %(message)s"
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_journal()
    logging.getLogger("payments").warning(
        "PAYMENTS démarré en mode VULNÉRABLE : appels vers ACCOUNTS sans authentification"
    )
    yield


app = FastAPI(
    title="MiniBank — PAYMENTS (version VULNÉRABLE)",
    version="1.0.0",
    description="Version pédagogique : PAYMENTS appelle ACCOUNTS sans JWT.",
    lifespan=lifespan,
)
app.include_router(router)
