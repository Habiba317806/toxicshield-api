"""Facebook Page webhook helpers: signature check, comment parsing, moderation."""
import hashlib
import hmac
import json
import logging
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

import httpx
from fastapi.concurrency import run_in_threadpool

import settings

log = logging.getLogger("toxicshield.facebook")
LOG_FILE = Path(__file__).parent / "moderation_log.jsonl"
recent_actions: deque = deque(maxlen=200)


def signature_is_valid(raw_body: bytes, header: str | None) -> bool:
    """Checks Meta's X-Hub-Signature-256 header (HMAC-SHA256 with the App Secret)."""
    if not settings.FB_APP_SECRET or not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(settings.FB_APP_SECRET.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header.removeprefix("sha256="))


def extract_new_comments(payload: dict) -> list[dict]:
    """Returns newly added comments by users (not by the Page itself)."""
    comments = []
    if payload.get("object") != "page":
        return comments
    for entry in payload.get("entry", []):
        page_id = entry.get("id")
        for change in entry.get("changes", []):
            value = change.get("value", {})
            if (
                change.get("field") == "feed"
                and value.get("item") == "comment"
                and value.get("verb") == "add"
                and value.get("message")
                and value.get("from", {}).get("id") != page_id
            ):
                comments.append(
                    {
                        "comment_id": value["comment_id"],
                        "post_id": value.get("post_id"),
                        "message": value["message"],
                        "from_name": value.get("from", {}).get("name"),
                    }
                )
    return comments


def should_hide(prediction: dict) -> bool:
    if not prediction["is_toxic"] or prediction["confidence"] < settings.TOXIC_THRESHOLD:
        return False
    return not settings.HIDE_LABELS or prediction["label"] in settings.HIDE_LABELS


async def hide_comment(comment_id: str) -> None:
    url = f"https://graph.facebook.com/{settings.GRAPH_API_VERSION}/{comment_id}"
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            url, data={"is_hidden": "true", "access_token": settings.FB_PAGE_ACCESS_TOKEN}
        )
        resp.raise_for_status()


async def check_credentials() -> dict:
    """Confirms the Page token works and the App Secret matches it (via appsecret_proof)."""
    if not settings.FB_PAGE_ACCESS_TOKEN or not settings.FB_APP_SECRET:
        return {"ok": False, "error": "FB_PAGE_ACCESS_TOKEN or FB_APP_SECRET is not set"}
    proof = hmac.new(
        settings.FB_APP_SECRET.encode(), settings.FB_PAGE_ACCESS_TOKEN.encode(), hashlib.sha256
    ).hexdigest()
    url = f"https://graph.facebook.com/{settings.GRAPH_API_VERSION}/me"
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            url,
            params={
                "fields": "id,name",
                "access_token": settings.FB_PAGE_ACCESS_TOKEN,
                "appsecret_proof": proof,
            },
        )
    data = resp.json()
    if resp.status_code != 200:
        return {"ok": False, "error": data.get("error", {}).get("message", resp.text)}
    return {"ok": True, "page_id": data.get("id"), "page_name": data.get("name")}


async def subscribe_page(fields: str = "feed") -> dict:
    """Subscribes the Page (from the Page token) to this app's webhook, or lists the subscription."""
    proof = hmac.new(
        settings.FB_APP_SECRET.encode(), settings.FB_PAGE_ACCESS_TOKEN.encode(), hashlib.sha256
    ).hexdigest()
    url = f"https://graph.facebook.com/{settings.GRAPH_API_VERSION}/me/subscribed_apps"
    auth = {"access_token": settings.FB_PAGE_ACCESS_TOKEN, "appsecret_proof": proof}
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(url, data={**auth, "subscribed_fields": fields})
        if resp.status_code != 200:
            return {"ok": False, "error": resp.json().get("error", {}).get("message", resp.text)}
        current = (await client.get(url, params=auth)).json()
    return {"ok": True, "subscriptions": current.get("data", [])}


async def moderate(comments: list[dict], classifier) -> None:
    """Background task: classify each comment and hide toxic ones."""
    if not comments:
        return
    predictions = await run_in_threadpool(classifier.predict, [c["message"] for c in comments])
    for comment, pred in zip(comments, predictions):
        action = "none"
        error = None
        if should_hide(pred):
            if settings.DRY_RUN:
                action = "would_hide"
            else:
                try:
                    await hide_comment(comment["comment_id"])
                    action = "hidden"
                except httpx.HTTPError as exc:
                    action = "hide_failed"
                    error = getattr(getattr(exc, "response", None), "text", None) or str(exc)
        record = {
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **comment,
            "label": pred["label"],
            "confidence": pred["confidence"],
            "action": action,
            **({"error": error} if error else {}),
        }
        recent_actions.appendleft(record)
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        log.info("comment %s -> %s (%.2f) action=%s", comment["comment_id"], pred["label"], pred["confidence"], action)
