"""Webhook handling: signature check, comment parsing, deciding and logging moderation actions.

Each comment is moderated with the settings and token of the Page it belongs to (rows in `pages`,
created by the Facebook login). Pages not connected through the login fall back to the single-Page
settings from the environment (FB_PAGE_ACCESS_TOKEN, DRY_RUN, TOXIC_THRESHOLD, HIDE_LABELS).
"""
import hashlib
import hmac
import json
import logging
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx
from fastapi.concurrency import run_in_threadpool

from app import config, db
from app.models import Comment, Page
from app.security import decrypt_token
from app.services import graph

log = logging.getLogger("toxicshield.moderation")
LOG_FILE = config.ROOT / "moderation_log.jsonl"
recent_actions: deque = deque(maxlen=200)
recent_deliveries: deque = deque(maxlen=50)  # every webhook call, for troubleshooting


@dataclass
class Rules:
    """How one Page wants its comments moderated."""

    token: str
    dry_run: bool
    threshold: float
    hide_labels: list
    action: str  # hide | delete
    in_database: bool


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


def rules_for_page(page_id: str) -> Rules | None:
    """The Page's own settings from the database, else the single-Page environment settings."""
    try:
        with db.SessionLocal() as s:
            page = s.get(Page, page_id)
            if page is not None:
                return Rules(token=decrypt_token(page.token_encrypted), dry_run=page.dry_run,
                             threshold=page.threshold, hide_labels=list(page.hide_labels or []),
                             action=page.action, in_database=True)
    except Exception:  # database down: keep moderating with the environment settings
        log.exception("Could not read settings for page %s", page_id)
    if config.FB_PAGE_ACCESS_TOKEN:
        return Rules(token=config.FB_PAGE_ACCESS_TOKEN, dry_run=config.DRY_RUN, threshold=config.TOXIC_THRESHOLD,
                     hide_labels=list(config.HIDE_LABELS), action="hide", in_database=False)
    return None


def should_act(prediction: dict, rules: Rules) -> bool:
    if not prediction["is_toxic"] or prediction["confidence"] < rules.threshold:
        return False
    return not rules.hide_labels or prediction["label"] in rules.hide_labels


def save_comment(comment: dict, pred: dict, action: str, error: str | None) -> None:
    """Stores the comment and decision (only for Pages connected through the login)."""
    try:
        with db.SessionLocal() as s:
            s.merge(Comment(
                id=comment["comment_id"], page_id=comment["page_id"], post_id=comment.get("post_id"),
                message=comment["message"], author_name=comment.get("from_name"),
                label=pred["label"], confidence=pred["confidence"], scores=pred["scores"],
                is_toxic=pred["is_toxic"], action=action, is_hidden=action == "hidden", error=error,
            ))
            s.commit()
    except Exception:  # never let a database problem stop moderation
        log.exception("Could not save comment %s", comment["comment_id"])


async def moderate(comments: list[dict], classifier) -> None:
    """Background task: classify each comment and hide (or delete) toxic ones, per Page."""
    if not comments:
        return
    predictions = await run_in_threadpool(classifier.predict, [c["message"] for c in comments])
    for comment, pred in zip(comments, predictions):
        rules = await run_in_threadpool(rules_for_page, comment["page_id"])
        action, error = "none", None
        if rules is None:
            action = "not_connected"
        elif should_act(pred, rules):
            if rules.dry_run:
                action = "would_hide" if rules.action == "hide" else "would_delete"
            else:
                try:
                    if rules.action == "delete":
                        await graph.delete_comment(comment["comment_id"], rules.token)
                        action = "deleted"
                    else:
                        await graph.hide_comment(comment["comment_id"], rules.token)
                        action = "hidden"
                except httpx.HTTPError as exc:
                    action = "delete_failed" if rules.action == "delete" else "hide_failed"
                    error = graph.describe_error(exc)
        if rules is not None and rules.in_database:
            await run_in_threadpool(save_comment, comment, pred, action, error)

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
