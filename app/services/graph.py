"""Facebook Graph API calls: hide comments, check tokens, register the webhook."""
import asyncio
import hashlib
import hmac

import httpx

from app import config


def base_url() -> str:
    return f"https://graph.facebook.com/{config.GRAPH_API_VERSION}"


def appsecret_proof(token: str) -> str:
    """HMAC of a token with the App Secret; proves the caller knows the secret."""
    return hmac.new(config.FB_APP_SECRET.encode(), token.encode(), hashlib.sha256).hexdigest()


def error_text(resp: httpx.Response) -> str:
    try:
        return resp.json().get("error", {}).get("message", resp.text)
    except ValueError:
        return resp.text


def describe_error(exc: Exception) -> str:
    resp = getattr(exc, "response", None)
    if resp is not None and resp.text:
        return f"HTTP {resp.status_code}: {error_text(resp)}"
    return f"{type(exc).__name__}: {exc}".rstrip(": ")


async def _comment_request(method: str, comment_id: str, data: dict, token: str, attempts: int) -> None:
    """POST/DELETE on a comment; retries on timeouts, network errors and Facebook 5xx responses."""
    url = f"{base_url()}/{comment_id}"
    payload = {**data, "access_token": token}
    if config.FB_APP_SECRET:
        payload["appsecret_proof"] = appsecret_proof(token)
    for attempt in range(1, attempts + 1):
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                if method == "DELETE":
                    resp = await client.delete(url, params=payload)
                else:
                    resp = await client.post(url, data=payload)
            if resp.status_code < 500 or attempt == attempts:
                resp.raise_for_status()
                return
        except httpx.TransportError:
            if attempt == attempts:
                raise
        await asyncio.sleep(2 * attempt)


async def hide_comment(comment_id: str, token: str | None = None, attempts: int = 3) -> None:
    """Hides a comment (still visible to its author and their friends)."""
    await _comment_request("POST", comment_id, {"is_hidden": "true"}, token or config.FB_PAGE_ACCESS_TOKEN, attempts)


async def unhide_comment(comment_id: str, token: str, attempts: int = 3) -> None:
    await _comment_request("POST", comment_id, {"is_hidden": "false"}, token, attempts)


async def delete_comment(comment_id: str, token: str, attempts: int = 3) -> None:
    """Deletes a comment for everyone. Cannot be undone."""
    await _comment_request("DELETE", comment_id, {}, token, attempts)


async def check_credentials() -> dict:
    """Confirms the Page token works and the App Secret matches it (via appsecret_proof)."""
    if not config.FB_PAGE_ACCESS_TOKEN or not config.FB_APP_SECRET:
        return {"ok": False, "error": "FB_PAGE_ACCESS_TOKEN or FB_APP_SECRET is not set"}
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(f"{base_url()}/me", params={
            "fields": "id,name",
            "access_token": config.FB_PAGE_ACCESS_TOKEN,
            "appsecret_proof": appsecret_proof(config.FB_PAGE_ACCESS_TOKEN),
        })
    if resp.status_code != 200:
        return {"ok": False, "error": error_text(resp)}
    data = resp.json()
    return {"ok": True, "page_id": data.get("id"), "page_name": data.get("name")}


async def subscribe_page(fields: str = "feed") -> dict:
    """Subscribes the Page (from the Page token) to this app's webhook and lists the subscription."""
    url = f"{base_url()}/me/subscribed_apps"
    auth = {"access_token": config.FB_PAGE_ACCESS_TOKEN,
            "appsecret_proof": appsecret_proof(config.FB_PAGE_ACCESS_TOKEN)}
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(url, data={**auth, "subscribed_fields": fields})
        if resp.status_code != 200:
            return {"ok": False, "error": error_text(resp)}
        current = (await client.get(url, params=auth)).json()
    return {"ok": True, "subscriptions": current.get("data", [])}


async def status(recent_deliveries: list) -> dict:
    """What Facebook currently has registered: the app's webhooks and the Page's subscribed apps."""
    if not (config.FB_PAGE_ACCESS_TOKEN and config.FB_APP_SECRET):
        return {"ok": False, "error": "Page token or App Secret not set"}
    base = base_url()
    page_auth = {"access_token": config.FB_PAGE_ACCESS_TOKEN,
                 "appsecret_proof": appsecret_proof(config.FB_PAGE_ACCESS_TOKEN)}
    out: dict = {"ok": True}
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(f"{base}/app", params={**page_auth, "fields": "id,name"})
        if resp.status_code != 200:
            return {"ok": False, "step": "find_app", "error": error_text(resp)}
        app_id = resp.json()["id"]
        app_token = f"{app_id}|{config.FB_APP_SECRET}"
        out["app_id"] = app_id
        resp = await client.get(f"{base}/{app_id}/subscriptions", params={"access_token": app_token})
        out["app_webhooks"] = resp.json().get("data") if resp.status_code == 200 else {"error": error_text(resp)}
        resp = await client.get(f"{base}/me/subscribed_apps", params=page_auth)
        out["page_subscribed_apps"] = resp.json().get("data") if resp.status_code == 200 else {"error": error_text(resp)}
        resp = await client.get(f"{base}/debug_token", params={
            "input_token": config.FB_PAGE_ACCESS_TOKEN, "access_token": app_token})
        if resp.status_code == 200:
            d = resp.json().get("data", {})
            out["page_token"] = {"valid": d.get("is_valid"), "type": d.get("type"),
                                 "expires_at": d.get("expires_at"), "scopes": d.get("scopes")}
    out["recent_deliveries"] = recent_deliveries[:10]
    return out


async def setup_webhook(callback_url: str) -> dict:
    """Registers this server as the app's Page webhook (feed) and subscribes the Page to the app.

    Meta calls GET callback_url during registration, so this server must be reachable.
    """
    if not (config.FB_PAGE_ACCESS_TOKEN and config.FB_APP_SECRET and config.FB_VERIFY_TOKEN):
        return {"ok": False, "step": "config", "error": "Page token, App Secret or verify token not set"}
    base = base_url()
    async with httpx.AsyncClient(timeout=30) as client:
        # 1. Which app does the Page token belong to?
        resp = await client.get(f"{base}/app", params={
            "access_token": config.FB_PAGE_ACCESS_TOKEN,
            "appsecret_proof": appsecret_proof(config.FB_PAGE_ACCESS_TOKEN)})
        if resp.status_code != 200:
            return {"ok": False, "step": "find_app", "error": error_text(resp)}
        app_id = resp.json()["id"]
        app_token = f"{app_id}|{config.FB_APP_SECRET}"

        # 2. Register the webhook for the Page object, 'feed' field
        resp = await client.post(f"{base}/{app_id}/subscriptions", data={
            "object": "page",
            "callback_url": callback_url,
            "fields": "feed",
            "verify_token": config.FB_VERIFY_TOKEN,
            "include_values": "true",
            "access_token": app_token,
        })
        if resp.status_code != 200:
            return {"ok": False, "step": "register_webhook", "app_id": app_id, "error": error_text(resp)}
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
