"""Local tests with fake Facebook requests. Run: .venv\\Scripts\\python.exe -m pytest -q"""
import hashlib
import hmac
import json
import os
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
# Use a throw-away SQLite database for tests (set before the app is imported).
os.environ["DATABASE_URL"] = "sqlite:///" + (Path(tempfile.mkdtemp()) / "test.db").as_posix()

from app import config as settings  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402
from app.services import graph, moderation  # noqa: E402

REAL_HIDE = graph.hide_comment  # the autouse fixture replaces it with a fake
SECRET = "test-app-secret"
VERIFY = "test-verify-token"
KEY = "test-api-key"
PAGE_ID = "111"


@pytest.fixture(scope="module")
def client():
    with TestClient(fastapi_app) as c:
        yield c


@pytest.fixture(autouse=True)
def config(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "FB_APP_SECRET", SECRET)
    monkeypatch.setattr(settings, "FB_VERIFY_TOKEN", VERIFY)
    monkeypatch.setattr(settings, "FB_PAGE_ACCESS_TOKEN", "fake-page-token")
    monkeypatch.setattr(settings, "API_KEY", KEY)
    monkeypatch.setattr(settings, "DRY_RUN", False)
    monkeypatch.setattr(settings, "TOXIC_THRESHOLD", 0.80)
    monkeypatch.setattr(settings, "HIDE_LABELS", [])
    monkeypatch.setattr(moderation, "LOG_FILE", tmp_path / "log.jsonl")
    moderation.recent_actions.clear()
    hidden: list[str] = []

    async def fake_hide(comment_id, token=None):
        hidden.append(comment_id)

    monkeypatch.setattr(graph, "hide_comment", fake_hide)
    return hidden


def comment_event(comment_id, message, from_id="999"):
    return {
        "object": "page",
        "entry": [{
            "id": PAGE_ID,
            "changes": [{
                "field": "feed",
                "value": {
                    "item": "comment", "verb": "add", "comment_id": comment_id,
                    "post_id": f"{PAGE_ID}_1", "message": message,
                    "from": {"id": from_id, "name": "Someone"},
                },
            }],
        }],
    }


def post_signed(client, payload, secret=SECRET):
    body = json.dumps(payload).encode()
    sig = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return client.post("/webhook", content=body,
                       headers={"Content-Type": "application/json", "X-Hub-Signature-256": sig})


def test_verify_handshake_ok(client):
    r = client.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": VERIFY, "hub.challenge": "12345"})
    assert r.status_code == 200 and r.text == "12345"


def test_verify_handshake_wrong_token(client):
    r = client.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "nope", "hub.challenge": "1"})
    assert r.status_code == 403


def test_bad_signature_rejected(client, config):
    r = post_signed(client, comment_event("c1", "I will kill you"), secret="wrong")
    assert r.status_code == 403 and config == []


def test_missing_signature_rejected(client):
    r = client.post("/webhook", json=comment_event("c1", "I will kill you"))
    assert r.status_code == 403


def test_toxic_comment_hidden(client, config):
    r = post_signed(client, comment_event("c_toxic", "I will kill you"))
    assert r.status_code == 200 and r.json() == {"received": 1}
    assert config == ["c_toxic"]
    assert moderation.recent_actions[0]["action"] == "hidden"
    assert moderation.recent_actions[0]["label"] == "Death Threat"


def test_clean_comment_not_hidden(client, config):
    post_signed(client, comment_event("c_clean", "Have a wonderful day!"))
    assert config == []
    assert moderation.recent_actions[0]["action"] == "none"


def test_page_own_comment_ignored(client, config):
    r = post_signed(client, comment_event("c_page", "I will kill you", from_id=PAGE_ID))
    assert r.json() == {"received": 0} and config == []


def test_dry_run_only_logs(client, config, monkeypatch):
    monkeypatch.setattr(settings, "DRY_RUN", True)
    post_signed(client, comment_event("c_dry", "I will kill you"))
    assert config == []
    assert moderation.recent_actions[0]["action"] == "would_hide"


def test_hide_labels_filter(client, config, monkeypatch):
    monkeypatch.setattr(settings, "HIDE_LABELS", ["Vulgar Language"])
    post_signed(client, comment_event("c_threat", "I will kill you"))
    assert config == []


def test_predict_requires_api_key(client):
    assert client.post("/predict", json={"text": "hi"}).status_code == 401
    r = client.post("/predict", json={"text": "I will kill you"}, headers={"X-API-Key": KEY})
    assert r.status_code == 200 and r.json()["is_toxic"] is True


def _mock_graph(monkeypatch, status, body, seen):
    real_client = graph.httpx.AsyncClient

    def handler(request):
        seen.append(request)
        return graph.httpx.Response(status, json=body)

    monkeypatch.setattr(graph.httpx, "AsyncClient",
                        lambda **kw: real_client(transport=graph.httpx.MockTransport(handler), **kw))


def test_facebook_check_ok(client, monkeypatch):
    seen = []
    _mock_graph(monkeypatch, 200, {"id": PAGE_ID, "name": "Toxic Shield"}, seen)
    r = client.get("/facebook/check", headers={"X-API-Key": KEY})
    assert r.json() == {"ok": True, "page_id": PAGE_ID, "page_name": "Toxic Shield"}
    expected = hmac.new(SECRET.encode(), b"fake-page-token", hashlib.sha256).hexdigest()
    assert seen[0].url.params["appsecret_proof"] == expected
    assert "fake-page-token" not in r.text and SECRET not in r.text


def test_facebook_check_bad_secret(client, monkeypatch):
    _mock_graph(monkeypatch, 400, {"error": {"message": "Invalid appsecret_proof provided in the API argument"}}, [])
    r = client.get("/facebook/check", headers={"X-API-Key": KEY})
    assert r.json()["ok"] is False and "appsecret_proof" in r.json()["error"]


def test_facebook_check_requires_api_key(client):
    assert client.get("/facebook/check").status_code == 401


def test_facebook_subscribe(client, monkeypatch):
    seen = []
    _mock_graph(monkeypatch, 200, {"success": True, "data": [{"name": "ToxicShield", "subscribed_fields": ["feed"]}]}, seen)
    r = client.post("/facebook/subscribe", headers={"X-API-Key": KEY})
    assert r.json()["ok"] is True
    assert seen[0].method == "POST" and b"subscribed_fields=feed" in seen[0].content
    assert client.post("/facebook/subscribe").status_code == 401


def test_facebook_setup(client, monkeypatch):
    seen = []
    real_client = graph.httpx.AsyncClient

    def handler(request):
        seen.append(request)
        path = request.url.path
        if path.endswith("/app"):
            return graph.httpx.Response(200, json={"id": "777", "name": "ToxicShield"})
        if path.endswith("/777/subscriptions") and request.method == "POST":
            return graph.httpx.Response(200, json={"success": True})
        if path.endswith("/777/subscriptions"):
            return graph.httpx.Response(200, json={"data": [{"object": "page", "active": True, "fields": [{"name": "feed"}]}]})
        if path.endswith("/me/subscribed_apps"):
            return graph.httpx.Response(200, json={"success": True, "data": [{"subscribed_fields": ["feed"]}]})
        return graph.httpx.Response(404, json={"error": {"message": "unexpected " + path}})

    monkeypatch.setattr(graph.httpx, "AsyncClient",
                        lambda **kw: real_client(transport=graph.httpx.MockTransport(handler), **kw))
    r = client.post("/facebook/setup", headers={"X-API-Key": KEY})
    body = r.json()
    assert body["ok"] is True, body
    assert body["callback_url"] == "https://testserver/webhook"
    assert body["app_webhooks"] == [{"object": "page", "active": True, "fields": ["feed"]}]
    register = next(x for x in seen if x.method == "POST" and x.url.path.endswith("/777/subscriptions"))
    assert b"verify_token=" + VERIFY.encode() in register.content and b"object=page" in register.content
    assert SECRET not in r.text and VERIFY not in r.text
    assert client.post("/facebook/setup").status_code == 401


def test_legal_pages(client, monkeypatch):
    monkeypatch.setattr(settings, "CONTACT_EMAIL", "owner@example.com")
    for path, title in (("/privacy", "Privacy Policy"), ("/data-deletion", "Data Deletion")):
        r = client.get(path)
        assert r.status_code == 200 and "text/html" in r.headers["content-type"]
        assert title in r.text and "owner@example.com" in r.text


def _patch_client(monkeypatch, handler):
    real_client = graph.httpx.AsyncClient
    monkeypatch.setattr(graph.httpx, "AsyncClient",
                        lambda **kw: real_client(transport=graph.httpx.MockTransport(handler), **kw))


def test_hide_retries_after_timeout(monkeypatch):
    import asyncio
    calls = []

    def handler(request):
        calls.append(1)
        if len(calls) == 1:
            raise graph.httpx.ReadTimeout("timed out", request=request)
        return graph.httpx.Response(200, json={"success": True})

    _patch_client(monkeypatch, handler)

    async def no_sleep(_):
        pass

    monkeypatch.setattr(graph.asyncio, "sleep", no_sleep)
    asyncio.run(REAL_HIDE("c1"))
    assert len(calls) == 2


def test_hide_failure_has_error_text(client, monkeypatch):
    monkeypatch.setattr(graph, "hide_comment", REAL_HIDE)
    _patch_client(monkeypatch, lambda request: graph.httpx.Response(
        400, json={"error": {"message": "Unsupported post request"}}))
    post_signed(client, comment_event("c_fail", "I will kill you"))
    rec = moderation.recent_actions[0]
    assert rec["action"] == "hide_failed" and rec["error"] == "HTTP 400: Unsupported post request"


def test_moderation_log_endpoint(client):
    post_signed(client, comment_event("c_log", "I will kill you"))
    r = client.get("/moderation/log", headers={"X-API-Key": KEY})
    assert r.status_code == 200 and r.json()[0]["comment_id"] == "c_log"
