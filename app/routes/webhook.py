"""Facebook webhook: verification handshake and incoming Page events."""
import json

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from app import config
from app.services import moderation
from app.state import classifier

router = APIRouter()


@router.get("/webhook", response_class=PlainTextResponse)
def webhook_verify(
    mode: str = Query("", alias="hub.mode"),
    token: str = Query("", alias="hub.verify_token"),
    challenge: str = Query("", alias="hub.challenge"),
):
    """One-time handshake Meta performs when you register the webhook URL."""
    if mode == "subscribe" and config.FB_VERIFY_TOKEN and token == config.FB_VERIFY_TOKEN:
        return challenge
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook")
async def webhook_receive(request: Request, background: BackgroundTasks):
    """Receives Page events, replies immediately, moderates comments in the background."""
    raw = await request.body()
    if not moderation.signature_is_valid(raw, request.headers.get("X-Hub-Signature-256")):
        moderation.record_delivery(False, None, 0)
        raise HTTPException(status_code=403, detail="Invalid signature")
    payload = json.loads(raw)
    comments = moderation.extract_new_comments(payload)
    moderation.record_delivery(True, payload, len(comments))
    background.add_task(moderation.moderate, comments, classifier())
    return {"received": len(comments)}
