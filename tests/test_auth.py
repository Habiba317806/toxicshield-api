"""Facebook login flow (step 11) with a fake Graph API."""
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DATABASE_URL", "sqlite:///" + (Path(tempfile.mkdtemp()) / "test.db").as_posix())

from app import config, db, security  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402
from app.models import LoginCode, Page, User  # noqa: E402
from app.services import facebook_login as fbl  # noqa: E402

PAGE_TOKENS = {"p100": "EAAG-page-token-100", "p200": "EAAG-page-token-200"}


@pytest.fixture(scope="module")
def client():
    with TestClient(fastapi_app, follow_redirects=False) as c:
        yield c


@pytest.fixture(autouse=True)
def login_config(monkeypatch):
    monkeypatch.setattr(config, "FB_APP_ID", "777")
    monkeypatch.setattr(config, "FB_APP_SECRET", "app-secret")
    monkeypatch.setattr(config, "FB_LOGIN_CONFIG_ID", "cfg-42")
    monkeypatch.setattr(config, "JWT_SECRET", "jwt-secret-for-tests-long-enough-123456")
    monkeypatch.setattr(config, "TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(config, "PUBLIC_URL", "")
    with db.SessionLocal() as s:  # clean tables between tests
        for model in (LoginCode, Page, User):
            s.query(model).delete()
        s.commit()


@pytest.fixture
def fake_facebook(monkeypatch):
    """Fake Graph API. Returns the list of requests it received."""
    seen = []
    real_client = fbl.httpx.AsyncClient

    def handler(request):
        seen.append(request)
        path, q = request.url.path, dict(request.url.params)
        R = fbl.httpx.Response
        if path.endswith("/oauth/access_token"):
            if q.get("grant_type") == "fb_exchange_token":
                assert q["fb_exchange_token"] == "short-user-token"
                return R(200, json={"access_token": "long-user-token"})
            if q.get("code") != "good-code":
                return R(400, json={"error": {"message": "Invalid verification code format."}})
            return R(200, json={"access_token": "short-user-token"})
        if path.endswith("/me"):
            return R(200, json={"id": "fb-user-1", "name": "Page Owner",
                                "picture": {"data": {"url": "https://example.com/me.jpg"}}})
        if path.endswith("/me/accounts"):
            return R(200, json={"data": [
                {"id": "p100", "name": "Toxic Shield", "access_token": PAGE_TOKENS["p100"]},
                {"id": "p200", "name": "Second Page", "access_token": PAGE_TOKENS["p200"]}]})
        if path.endswith("/p100/subscribed_apps"):
            return R(200, json={"success": True})
        if path.endswith("/p200/subscribed_apps"):
            return R(403, json={"error": {"message": "Permission denied"}})
        return R(404, json={"error": {"message": "unexpected " + path}})

    monkeypatch.setattr(fbl.httpx, "AsyncClient",
                        lambda **kw: real_client(transport=fbl.httpx.MockTransport(handler), **kw))
    return seen


def _state(client, redirect=None):
    url = "/auth/facebook/start" + (f"?redirect={redirect}" if redirect else "")
    r = client.get(url)
    assert r.status_code == 302, r.text
    return parse_qs(urlsplit(r.headers["location"]).query)["state"][0]


def test_start_needs_configuration(client, monkeypatch):
    monkeypatch.setattr(config, "FB_LOGIN_CONFIG_ID", "")
    assert client.get("/auth/facebook/start").status_code == 503


def test_start_redirects_to_facebook_dialog(client):
    r = client.get("/auth/facebook/start?redirect=toxicshield://auth")
    loc = urlsplit(r.headers["location"])
    q = parse_qs(loc.query)
    assert loc.netloc == "www.facebook.com" and loc.path.endswith("/dialog/oauth")
    assert q["client_id"] == ["777"] and q["config_id"] == ["cfg-42"] and q["response_type"] == ["code"]
    assert q["redirect_uri"] == ["https://testserver/auth/facebook/callback"]


@pytest.mark.parametrize("bad", ["https://evil.example/steal", "javascript:alert(1)", "toxicshield:"])
def test_start_rejects_foreign_redirects(client, bad):
    assert client.get("/auth/facebook/start", params={"redirect": bad}).status_code == 400


def test_browser_login_connects_pages(client, fake_facebook):
    r = client.get("/auth/facebook/callback", params={"code": "good-code", "state": _state(client)})
    assert r.status_code == 200
    assert "Page Owner" in r.text and "Toxic Shield" in r.text and "webhook OK" in r.text
    assert "webhook FAILED" in r.text  # p200 subscription was refused
    for token in (*PAGE_TOKENS.values(), "long-user-token", "short-user-token"):
        assert token not in r.text

    with db.SessionLocal() as s:
        user = s.query(User).one()
        pages = {p.id: p for p in s.query(Page).all()}
    assert user.fb_user_id == "fb-user-1" and set(pages) == {"p100", "p200"}
    assert PAGE_TOKENS["p100"] not in pages["p100"].token_encrypted  # stored encrypted
    assert security.decrypt_token(pages["p100"].token_encrypted) == PAGE_TOKENS["p100"]
    assert pages["p100"].dry_run is True  # new Pages start in safe mode

    exchange = [x for x in fake_facebook if x.url.path.endswith("/oauth/access_token")]
    assert dict(exchange[0].url.params)["redirect_uri"] == "https://testserver/auth/facebook/callback"


def test_app_login_code_session_and_me(client, fake_facebook):
    r = client.get("/auth/facebook/callback",
                   params={"code": "good-code", "state": _state(client, "toxicshield://auth")})
    assert r.status_code == 302
    loc = urlsplit(r.headers["location"])
    assert loc.scheme == "toxicshield"
    code = parse_qs(loc.query)["code"][0]

    s = client.post("/auth/session", json={"code": code})
    assert s.status_code == 200
    token = s.json()["access_token"]
    assert client.post("/auth/session", json={"code": code}).status_code == 401  # one-time only

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    body = me.json()
    assert body["name"] == "Page Owner" and {p["id"] for p in body["pages"]} == {"p100", "p200"}
    assert "token" not in str(body["pages"]).lower()


def test_second_login_updates_instead_of_duplicating(client, fake_facebook):
    for _ in range(2):
        client.get("/auth/facebook/callback", params={"code": "good-code", "state": _state(client)})
    with db.SessionLocal() as s:
        assert s.query(User).count() == 1 and s.query(Page).count() == 2


def test_expired_login_code_rejected(client, fake_facebook):
    client.get("/auth/facebook/callback", params={"code": "good-code", "state": _state(client)})
    with db.SessionLocal() as s:
        user = s.query(User).one()
        s.add(LoginCode(code="old", user_id=user.id, expires_at=datetime.now(timezone.utc) - timedelta(minutes=1)))
        s.commit()
    assert client.post("/auth/session", json={"code": "old"}).status_code == 401
    assert client.post("/auth/session", json={"code": "never-issued"}).status_code == 401


def test_tampered_state_rejected(client, fake_facebook):
    state = _state(client)
    r = client.get("/auth/facebook/callback", params={"code": "good-code", "state": state[:-3] + "abc"})
    assert r.status_code == 400 and "expired or was changed" in r.text


def test_bad_code_shows_facebook_reason(client, fake_facebook):
    r = client.get("/auth/facebook/callback", params={"code": "bad", "state": _state(client)})
    assert r.status_code == 400 and "Invalid verification code" in r.text


def test_cancelled_login(client):
    r = client.get("/auth/facebook/callback",
                   params={"error": "access_denied", "error_description": "Permissions error"})
    assert r.status_code == 400 and "Login cancelled" in r.text


def test_me_requires_login(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer not-a-real-token"}).status_code == 401
