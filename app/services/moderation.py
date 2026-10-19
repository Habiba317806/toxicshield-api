"""Webhook handling: signature check, comment parsing, deciding and logging moderation actions."""
import hashlib
import hmac
import json
import logging
from collections import deque
from datetime import datetime, timezone

import httpx
from fastapi.concurrency import run_in_threadpool

from app import config
from app.services import graph

log = logging.getLogger("toxicshield.moderation")
LOG_FILE = config.ROOT / "moderation_log.jsonl"
recent_actions: deque = deque(maxlen=200)
recent_deliveries: deque = deque(maxlen=50)  # every webhook call, for troubleshooting


def record_delivery(signature_ok: bool, payload: dict | None, accepted: int) -> None:
    changes = []
    for entry in (payload or {}).get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            changes.append({
                "field": change.get("field"),
                "item": value.get("item"),
                "verb": value.get("verb"),
                "from_page_itself": value.get("from", {}).get("id") == entry.get("id"),
                "has_message": bool(value.get("message")),
            })
    recent_deliveries.appendleft({
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "signature_ok": signature_ok,
        "object": (payload or {}).get("object"),
        "changes": changes,
        "comments_accepted": accepted,
    })


def signature_is_valid(raw_body: bytes, header: str | None) -> bool:
    """Checks Meta's X-Hub-Signature-256 header (HMAC-SHA256 with the App Secret)."""
    if not config.FB_APP_SECRET or not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(config.FB_APP_SECRET.encode(), raw_body, hashlib.sha256).hexdigest()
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
                        "page_id": page_id,
                        "comment_id": value["comment_id"],
                        "post_id": value.get("post_id"),
                        "message": value["message"],
                        "from_name": value.get("from", {}).get("name"),
                    }
                )
    return comments


def should_hide(prediction: dict) -> bool:
    if not prediction["is_toxic"] or prediction["confidence"] < config.TOXIC_THRESHOLD:
        return False
    return not config.HIDE_LABELS or prediction["label"] in config.HIDE_LABELS


async def moderate(comments: list[dict], classifier) -> None:
    """Background task: classify each comment and hide toxic ones."""
    if not comments:
        return
    predictions = await run_in_threadpool(classifier.predict, [c["message"] for c in comments])
    for comment, pred in zip(comments, predictions):
        action = "none"
        error = None
        if should_hide(pred):
            if config.DRY_RUN:
                action = "would_hide"
            else:
                try:
                    await graph.hide_comment(comment["comment_id"])
                    action = "hidden"
                except httpx.HTTPError as exc:
                    action = "hide_failed"
                    error = graph.describe_error(exc)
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
