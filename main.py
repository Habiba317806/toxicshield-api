"""FastAPI service exposing the ToxicShield classifier and a Facebook Page webhook.

Run:  .venv\\Scripts\\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
Docs: http://127.0.0.1:8000/docs
"""
import json
import logging
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query, Request, Security
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

import facebook
import legal_pages
import settings
from classifier import load_classifier

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
MAX_BATCH = 64
state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    state["clf"] = load_classifier()  # load once at startup (ONNX if available)
    yield
    state.clear()


app = FastAPI(
    title="ToxicShield API",
    description="Classifies text as Non-Toxic or one of several toxic categories, "
    "and moderates Facebook Page comments via webhook.",
    version="1.1.0",
    lifespan=lifespan,
)

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(key: str | None = Security(api_key_header)):
    if settings.API_KEY and key != settings.API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key header")


class PredictRequest(BaseModel):
    text: str = Field(..., min_length=1, examples=["You are amazing!"])


class BatchPredictRequest(BaseModel):
    texts: list[str] = Field(..., min_length=1, max_length=MAX_BATCH)


class Prediction(BaseModel):
    text: str
    label: str
    is_toxic: bool
    confidence: float
    scores: dict[str, float]


@app.get("/")
def root():
    return {"service": "ToxicShield API", "docs": "/docs", "health": "/health"}


@app.get("/privacy", response_class=HTMLResponse, include_in_schema=False)
def privacy():
    return legal_pages.privacy_policy()


@app.get("/data-deletion", response_class=HTMLResponse, include_in_schema=False)
def data_deletion():
    return legal_pages.data_deletion()


@app.get("/health")
def health():
    clf = state.get("clf")
    return {
        "status": "ok" if clf else "loading",
        "device": str(clf.device) if clf else None,
        "labels": list(clf.id2label.values()) if clf else [],
        "facebook_configured": bool(settings.FB_APP_SECRET and settings.FB_VERIFY_TOKEN and settings.FB_PAGE_ACCESS_TOKEN),
        "dry_run": settings.DRY_RUN,
    }


@app.post("/predict", response_model=Prediction, dependencies=[Depends(require_api_key)])
async def predict(req: PredictRequest):
    results = await run_in_threadpool(state["clf"].predict, [req.text])
    return results[0]


@app.post("/predict/batch", response_model=list[Prediction], dependencies=[Depends(require_api_key)])
async def predict_batch(req: BatchPredictRequest):
    return await run_in_threadpool(state["clf"].predict, req.texts)


# ---------- Facebook webhook ----------

@app.get("/webhook", response_class=PlainTextResponse)
def webhook_verify(
    mode: str = Query("", alias="hub.mode"),
    token: str = Query("", alias="hub.verify_token"),
    challenge: str = Query("", alias="hub.challenge"),
):
    """One-time handshake Meta performs when you register the webhook URL."""
    if mode == "subscribe" and settings.FB_VERIFY_TOKEN and token == settings.FB_VERIFY_TOKEN:
        return challenge
    raise HTTPException(status_code=403, detail="Verification failed")


@app.post("/webhook")
async def webhook_receive(request: Request, background: BackgroundTasks):
    """Receives Page events, replies immediately, moderates comments in the background."""
    raw = await request.body()
    if not facebook.signature_is_valid(raw, request.headers.get("X-Hub-Signature-256")):
        facebook.record_delivery(False, None, 0)
        raise HTTPException(status_code=403, detail="Invalid signature")
    payload = json.loads(raw)
    comments = facebook.extract_new_comments(payload)
    facebook.record_delivery(True, payload, len(comments))
    background.add_task(facebook.moderate, comments, state["clf"])
    return {"received": len(comments)}


@app.get("/facebook/check", dependencies=[Depends(require_api_key)])
async def facebook_check():
    """Checks the Page token and App Secret against Facebook (values are never returned)."""
    return await facebook.check_credentials()


@app.post("/facebook/subscribe", dependencies=[Depends(require_api_key)])
async def facebook_subscribe():
    """Subscribes the Page to this app's 'feed' webhook (new posts and comments)."""
    return await facebook.subscribe_page("feed")


@app.get("/facebook/status", dependencies=[Depends(require_api_key)])
async def facebook_status():
    """Troubleshooting: Facebook's view of the webhook, plus the last webhook deliveries received."""
    return await facebook.status()


@app.post("/facebook/setup", dependencies=[Depends(require_api_key)])
async def facebook_setup(request: Request):
    """One-time setup: registers <this server>/webhook in the Meta app and subscribes the Page."""
    callback = settings.PUBLIC_URL.rstrip("/") if settings.PUBLIC_URL else f"https://{request.url.hostname}"
    return await facebook.setup_webhook(f"{callback}/webhook")


@app.get("/moderation/log", dependencies=[Depends(require_api_key)])
def moderation_log(limit: int = Query(50, ge=1, le=200)):
    """Most recent moderation decisions (since the server started)."""
    return list(facebook.recent_actions)[:limit]
