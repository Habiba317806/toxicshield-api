"""Facebook Login for Business: turn a login code into a user and their connected Pages.

Flow: /auth/facebook/start -> Facebook dialog -> /auth/facebook/callback?code=...
      code -> short user token -> long-lived user token -> /me + /me/accounts (never-expiring Page tokens)
      -> users/pages rows (tokens encrypted) -> each Page subscribed to the webhook.
"""
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode, urlsplit

import httpx
import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config
from app.models import LoginCode, Page, User
from app.security import JWT_ALGORITHM, encrypt_token
from app.services import graph

APP_SCHEME = "toxicshield"  # the Flutter app's deep-link scheme: toxicshield://auth
STATE_MINUTES = 10
LOGIN_CODE_MINUTES = 2


class LoginError(Exception):
    """A user-facing problem during the Facebook login."""


@dataclass
class LoginResult:
    user: User
    pages: list[Page]
    subscribe_errors: dict[str, str] = field(default_factory=dict)


def is_configured() -> bool:
    return bool(config.FB_APP_ID and config.FB_APP_SECRET and config.FB_LOGIN_CONFIG_ID and config.JWT_SECRET
                and config.TOKEN_ENCRYPTION_KEY)


def valid_app_redirect(url: str | None) -> bool:
    """Only the app's own scheme may receive the login code (prevents sending it to other sites)."""
    if not url:
        return False
    parts = urlsplit(url)
    return parts.scheme == APP_SCHEME and bool(parts.netloc or parts.path)


# ---------- state (CSRF protection, carries where to send the user afterwards) ----------

def make_state(app_redirect: str | None) -> str:
    now = datetime.now(timezone.utc)
    payload = {"purpose": "fb_login", "nonce": secrets.token_urlsafe(16), "iat": now,
               "exp": now + timedelta(minutes=STATE_MINUTES)}
    if app_redirect:
        payload["redirect"] = app_redirect
    return jwt.encode(payload, config.JWT_SECRET, algorithm=JWT_ALGORITHM)


def read_state(state: str) -> dict:
    try:
        payload = jwt.decode(state, config.JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise LoginError("The login link expired or was changed. Please start the login again.") from exc
    if payload.get("purpose") != "fb_login":
        raise LoginError("Invalid login state.")
    return payload


def dialog_url(callback_url: str, state: str) -> str:
    query = urlencode({"client_id": config.FB_APP_ID, "redirect_uri": callback_url, "state": state,
                       "config_id": config.FB_LOGIN_CONFIG_ID, "response_type": "code"})
    return f"https://www.facebook.com/{config.GRAPH_API_VERSION}/dialog/oauth?{query}"


# ---------- Graph API calls ----------

async def _get(client: httpx.AsyncClient, path: str, params: dict) -> dict:
    resp = await client.get(f"{graph.base_url()}/{path}", params=params)
    if resp.status_code != 200:
        raise LoginError(f"Facebook refused the request ({path}): {graph.error_text(resp)}")
    return resp.json()


async def exchange_code(client: httpx.AsyncClient, code: str, callback_url: str) -> str:
    """Login code -> long-lived user token (about 60 days)."""
    short = await _get(client, "oauth/access_token", {
        "client_id": config.FB_APP_ID, "client_secret": config.FB_APP_SECRET,
        "redirect_uri": callback_url, "code": code})
    long = await _get(client, "oauth/access_token", {
        "grant_type": "fb_exchange_token", "client_id": config.FB_APP_ID,
        "client_secret": config.FB_APP_SECRET, "fb_exchange_token": short["access_token"]})
    return long["access_token"]


async def fetch_profile_and_pages(client: httpx.AsyncClient, user_token: str) -> tuple[dict, list[dict]]:
    auth = {"access_token": user_token, "appsecret_proof": graph.appsecret_proof(user_token)}
    me = await _get(client, "me", {**auth, "fields": "id,name,picture{url}"})
    pages: list[dict] = []
    params = {**auth, "fields": "id,name,access_token,picture{url}", "limit": 100}
    data = await _get(client, "me/accounts", params)
    while True:
        pages += [p for p in data.get("data", []) if p.get("access_token")]
        next_url = data.get("paging", {}).get("next")
        if not next_url:
            break
        resp = await client.get(next_url)
        if resp.status_code != 200:
            break
        data = resp.json()
    return me, pages


async def subscribe(client: httpx.AsyncClient, page_id: str, page_token: str) -> str | None:
    """Subscribes a Page to this app's 'feed' webhook. Returns an error text, or None when it worked."""
    resp = await client.post(f"{graph.base_url()}/{page_id}/subscribed_apps", data={
        "subscribed_fields": "feed", "access_token": page_token,
        "appsecret_proof": graph.appsecret_proof(page_token)})
    return None if resp.status_code == 200 else graph.error_text(resp)


# ---------- the whole login ----------

def _picture(obj: dict) -> str | None:
    return (obj.get("picture") or {}).get("data", {}).get("url")


async def complete_login(session: Session, code: str, callback_url: str) -> LoginResult:
    async with httpx.AsyncClient(timeout=30) as client:
        user_token = await exchange_code(client, code, callback_url)
        me, fb_pages = await fetch_profile_and_pages(client, user_token)

        user = session.scalar(select(User).where(User.fb_user_id == me["id"]))
        if user is None:
            user = User(fb_user_id=me["id"])
            session.add(user)
        user.name = me.get("name", "")
        user.picture_url = _picture(me)

        pages, errors = [], {}
        for p in fb_pages:
            page = session.get(Page, p["id"]) or Page(id=p["id"])
            page.user = user  # the latest owner to log in manages the Page
            page.name = p.get("name", "")
            page.picture_url = _picture(p)
            page.token_encrypted = encrypt_token(p["access_token"])
            session.add(page)
            pages.append(page)
            if (err := await subscribe(client, p["id"], p["access_token"])) is not None:
                errors[p["id"]] = err
    session.commit()
    return LoginResult(user=user, pages=pages, subscribe_errors=errors)


def issue_login_code(session: Session, user: User) -> str:
    code = secrets.token_urlsafe(32)
    session.add(LoginCode(code=code, user_id=user.id,
                          expires_at=datetime.now(timezone.utc) + timedelta(minutes=LOGIN_CODE_MINUTES)))
    session.commit()
    return code


def redeem_login_code(session: Session, code: str) -> User | None:
    """One-time: the code is deleted whether or not it is still valid."""
    row = session.get(LoginCode, code)
    if row is None:
        return None
    user_id, expires = row.user_id, row.expires_at
    session.delete(row)
    session.commit()
    if expires.tzinfo is None:  # SQLite returns naive datetimes
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        return None
    return session.get(User, user_id)
