"""Facebook Page webhook helpers: signature check, comment parsing, moderation."""
import asyncio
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


async def hide_comment(comment_id: str, attempts: int = 3) -> None:
    """Hides a comment; retries on timeouts, network errors and Facebook 5xx responses."""
    url = f"https://graph.facebook.com/{settings.GRAPH_API_VERSION}/{comment_id}"
    data = {"is_hidden": "true", "access_token": settings.FB_PAGE_ACCESS_TOKEN}
    for attempt in range(1, attempts + 1):
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(url, data=data)
            if resp.status_code < 500 or attempt == attempts:
                resp.raise_for_status()
                return
        except httpx.TransportError:
            if attempt == attempts:
                raise
        await asyncio.sleep(2 * attempt)


def describe_error(exc: Exception) -> str:
    resp = getattr(exc, "response", None)
    if resp is not None and resp.text:
        return f"HTTP {resp.status_code}: {_error(resp)}"
    return f"{type(exc).__name__}: {exc}".rstrip(": ")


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


def _error(resp: httpx.Response) -> str:
    try:
        return resp.json().get("error", {}).get("message", resp.text)
    except ValueError:
        return resp.text


async def status() -> dict:
    """What Facebook currently has registered: the app's webhooks and the Page's subscribed apps."""
    if not (settings.FB_PAGE_ACCESS_TOKEN and settings.FB_APP_SECRET):
        return {"ok": False, "error": "Page token or App Secret not set"}
    base = f"https://graph.facebook.com/{settings.GRAPH_API_VERSION}"
    proof = hmac.new(
        settings.FB_APP_SECRET.encode(), settings.FB_PAGE_ACCESS_TOKEN.encode(), hashlib.sha256
    ).hexdigest()
    page_auth = {"access_token": settings.FB_PAGE_ACCESS_TOKEN, "appsecret_proof": proof}
    out: dict = {"ok": True}
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(f"{base}/app", params={**page_auth, "fields": "id,name"})
        if resp.status_code != 200:
            return {"ok": False, "step": "find_app", "error": _error(resp)}
        app_id = resp.json()["id"]
        out["app_id"] = app_id
        resp = await client.get(f"{base}/{app_id}/subscriptions",
                                params={"access_token": f"{app_id}|{settings.FB_APP_SECRET}"})
        out["app_webhooks"] = resp.json().get("data") if resp.status_code == 200 else {"error": _error(resp)}
        resp = await client.get(f"{base}/me/subscribed_apps", params=page_auth)
        out["page_subscribed_apps"] = resp.json().get("data") if resp.status_code == 200 else {"error": _error(resp)}
        resp = await client.get(f"{base}/debug_token", params={
            "input_token": settings.FB_PAGE_ACCESS_TOKEN, "access_token": f"{app_id}|{settings.FB_APP_SECRET}"})
        if resp.status_code == 200:
            d = resp.json().get("data", {})
            out["page_token"] = {"valid": d.get("is_valid"), "type": d.get("type"),
                                 "expires_at": d.get("expires_at"), "scopes": d.get("scopes")}
    out["recent_deliveries"] = list(recent_deliveries)[:10]
    return out


async def setup_webhook(callback_url: str) -> dict:
    """Registers this server as the app's Page webhook (feed) and subscribes the Page to the app.

    Meta calls GET callback_url during registration, so this server must be reachable.
    """
    if not (settings.FB_PAGE_ACCESS_TOKEN and settings.FB_APP_SECRET and settings.FB_VERIFY_TOKEN):
        return {"ok": False, "step": "config", "error": "Page token, App Secret or verify token not set"}
    base = f"https://graph.facebook.com/{settings.GRAPH_API_VERSION}"
    proof = hmac.new(
        settings.FB_APP_SECRET.encode(), settings.FB_PAGE_ACCESS_TOKEN.encode(), hashlib.sha256
    ).hexdigest()
    async with httpx.AsyncClient(timeout=30) as client:
        # 1. Which app does the Page token belong to?
        resp = await client.get(f"{base}/app", params={"access_token": settings.FB_PAGE_ACCESS_TOKEN, "appsecret_proof": proof})
        if resp.status_code != 200:
            return {"ok": False, "step": "find_app", "error": _error(resp)}
        app_id = resp.json()["id"]
        app_token = f"{app_id}|{settings.FB_APP_SECRET}"

        # 2. Register the webhook for the Page object, 'feed' field
        resp = await client.post(f"{base}/{app_id}/subscriptions", data={
            "object": "page",
            "callback_url": callback_url,
            "fields": "feed",
            "verify_token": settings.FB_VERIFY_TOKEN,
            "include_values": "true",
            "access_token": app_token,
        })
        if resp.status_code != 200:
            return {"ok": False, "step": "register_webhook", "app_id": app_id, "error": _error(resp)}
        resp = await client.get(f"{base}/{app_id}/subscriptions", params={"access_token": app_token})
        app_subs = resp.json().get("data", []) if resp.status_code == 200 else []

    # 3. Connect the Page to the app
    page = await subscribe_page("feed")
    if not page["ok"]:
        return {"ok": False, "step": "subscribe_page", "app_id": app_id, "error": page["error"]}
    return {
        "ok": True,
        "app_id": app_id,
        "callback_url": callback_url,
        "app_webhooks": [{"object": s.get("object"), "active": s.get("active"),
                          "fields": [f.get("name") for f in s.get("fields", [])]} for s in app_subs],
        "page_subscriptions": page["subscriptions"],
    }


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
                    error = describe_error(exc)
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
