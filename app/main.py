"""FastAPI service exposing the ToxicShield classifier and a Facebook Page webhook.

Run:  .venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
Docs: http://127.0.0.1:8000/docs
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.classifier import load_classifier
from app.db import init_db
from app.routes import auth, comments, facebook_admin, pages, predict, scan, stats, system, webhook
from app.state import runtime

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("toxicshield")


@asynccontextmanager
async def lifespan(app: FastAPI):
    runtime["clf"] = load_classifier()  # load once at startup (ONNX if available)
    try:
        init_db()
    except Exception:  # keep the classifier and webhook running even if the database is down
        log.exception("Database initialisation failed; /health will report it")
    yield
    runtime.clear()


app = FastAPI(
    title="ToxicShield API",
    description="Classifies text as Non-Toxic or one of several toxic categories, "
    "and moderates Facebook Page comments via webhook.",
    version="1.2.0",
    lifespan=lifespan,
)

for module in (system, auth, pages, comments, stats, scan, predict, webhook, facebook_admin):
    app.include_router(module.router)
