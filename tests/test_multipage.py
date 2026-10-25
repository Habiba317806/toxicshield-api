"""Steps 15-17: per-Page moderation with stored tokens, comment storage, page settings, hide/unhide/delete."""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DATABASE_URL", "sqlite:///" + (Path(tempfile.mkdtemp()) / "test.db").as_posix())

from app import config, db, security  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402
from app.models import Comment, LoginCode, Page, User  # noqa: E402
from app.services import graph, moderation  # noqa: E402


class FakeClassifier:
    """Deterministic stand-in for the model."""

    def predict(self, texts):
        out = []
        for t in texts:
            label, conf = ("Death Threat", 0.99) if "kill" in t else \
                          ("Vulgar Language", 0.85) if "idiot" in t else ("Non-Toxic", 0.98)
            out.append({"text": t, "label": label, "is_toxic": label != "Non-Toxic", "confidence": conf,
                        "scores": {label: conf}})
        return out


@pytest.fixture(scope="module")
def client():
    with TestClient(fastapi_app) as c:
        yield c


@pytest.fixture(autouse=True)
def setup(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(config, "JWT_SECRET", "jwt-secret-for-tests-long-enough-123456")
    monkeypatch.setattr(config, "FB_APP_SECRET", "app-secret")
    monkeypatch.setattr(config, "FB_PAGE_ACCESS_TOKEN", "")  # no single-Page fallback unless a test sets it
    monkeypatch.setattr(moderation, "LOG_FILE", tmp_path / "log.jsonl")
    db.init_db()
    with db.SessionLocal() as s:
        for model in (Comment, LoginCode, Page, User):
            s.query(model).delete()
        s.commit()
    calls = []

    async def fake(kind):
        async def f(comment_id, token=None, attempts=3):
            calls.append((kind, comment_id, token))
        return f

    monkeypatch.setattr(graph, "hide_comment", asyncio.run(fake("hide")))
    monkeypatch.setattr(graph, "unhide_comment", asyncio.run(fake("unhide")))
    monkeypatch.setattr(graph, "delete_comment", asyncio.run(fake("delete")))
    return calls


def make_owner(fb_id="u1", pages=(("p1", "Toxic Shield", "token-p1"),), **page_kw) -> tuple[int, list[str]]:
    with db.SessionLocal() as s:
        user = User(fb_user_id=fb_id, name="Owner " + fb_id)
        s.add(user)
        for pid, name, tok in pages:
            s.add(Page(id=pid, name=name, token_encrypted=security.encrypt_token(tok), user=user, **page_kw))
        s.commit()
        return user.id, [p[0] for p in pages]


def auth(user_id: int) -> dict:
    return {"Authorization": f"Bearer {security.create_access_token(user_id)}"}


def comment(cid, text, page_id="p1"):
    return {"page_id": page_id, "comment_id": cid, "post_id": f"{page_id}_1", "message": text, "from_name": "Someone"}


def run(comments):
    asyncio.run(moderation.moderate(comments, FakeClassifier()))


# ---------- step 15: per-Page token + comment storage ----------

def test_toxic_comment_hidden_with_that_pages_own_token(setup):
    make_owner(dry_run=False)
    run([comment("c1", "I will kill you")])
    assert setup == [("hide", "c1", "token-p1")]
    with db.SessionLocal() as s:
        c = s.get(Comment, "c1")
        assert c.action == "hidden" and c.is_hidden and c.label == "Death Threat" and c.author_name == "Someone"


def test_two_pages_use_their_own_tokens(setup):
    make_owner(pages=(("p1", "A", "token-A"), ("p2", "B", "token-B")), dry_run=False)
    run([comment("ca", "I will kill you", "p1"), comment("cb", "I will kill you", "p2")])
    assert sorted(setup) == [("hide", "ca", "token-A"), ("hide", "cb", "token-B")]


def test_clean_comments_are_saved_too(setup):
    make_owner(dry_run=False)
    run([comment("c2", "Have a nice day")])
    assert setup == []
    with db.SessionLocal() as s:
        assert s.get(Comment, "c2").action == "none"


def test_same_comment_twice_is_stored_once(setup):
    make_owner(dry_run=False)
    run([comment("c3", "I will kill you")])
    run([comment("c3", "I will kill you")])  # Facebook can deliver twice
    with db.SessionLocal() as s:
        assert s.query(Comment).filter_by(id="c3").count() == 1


def test_unknown_page_without_fallback_is_ignored(setup):
    run([comment("c4", "I will kill you", "not-connected")])
    assert setup == [] and moderation.recent_actions[0]["action"] == "not_connected"


def test_unknown_page_uses_environment_fallback(setup, monkeypatch):
    monkeypatch.setattr(config, "FB_PAGE_ACCESS_TOKEN", "env-token")
    monkeypatch.setattr(config, "DRY_RUN", False)
    run([comment("c5", "I will kill you", "legacy-page")])
    assert setup == [("hide", "c5", "env-token")]
    with db.SessionLocal() as s:
        assert s.get(Comment, "c5") is None  # not stored: the Page isn't connected through the login


# ---------- step 16: per-Page settings ----------

def test_safe_mode_only_logs(setup):
    make_owner(dry_run=True)
    run([comment("c6", "I will kill you")])
    assert setup == []
    with db.SessionLocal() as s:
        assert s.get(Comment, "c6").action == "would_hide"


def test_threshold_and_categories(setup):
    make_owner(dry_run=False, threshold=0.90)
    run([comment("c7", "you idiot")])  # 0.85 < 0.90
    assert setup == []
    with db.SessionLocal() as s:
        p = s.get(Page, "p1")
        p.threshold, p.hide_labels = 0.80, ["Death Threat"]
        s.commit()
    run([comment("c8", "you idiot")])  # Vulgar not in the chosen categories
    run([comment("c9", "I will kill you")])
    assert setup == [("hide", "c9", "token-p1")]


def test_delete_action(setup):
    make_owner(dry_run=False, action="delete")
    run([comment("c10", "I will kill you")])
    assert setup == [("delete", "c10", "token-p1")]
    with db.SessionLocal() as s:
        assert s.get(Comment, "c10").action == "deleted"


def test_page_settings_api(client):
    uid, _ = make_owner()
    h = auth(uid)
    assert client.get("/pages", headers=h).json()[0]["dry_run"] is True
    r = client.patch("/pages/p1", headers=h, json={"dry_run": False, "threshold": 0.9, "hide_labels": ["Death Threat"],
                                                   "action": "delete"})
    assert r.status_code == 200 and r.json()["threshold"] == 0.9 and r.json()["action"] == "delete"
    assert client.patch("/pages/p1", headers=h, json={"threshold": 0.2}).status_code == 422
    assert client.patch("/pages/p1", headers=h, json={"hide_labels": ["Made Up"]}).status_code == 422
    assert client.patch("/pages/p1", headers=h, json={"action": "explode"}).status_code == 422
    assert "token" not in r.text


def test_pages_api_needs_login_and_ownership(client):
    make_owner("u1", pages=(("p1", "Mine", "t1"),))
    other, _ = make_owner("u2", pages=(("p9", "Theirs", "t9"),))
    assert client.get("/pages").status_code == 401
    assert client.patch("/pages/p1", headers=auth(other), json={"dry_run": False}).status_code == 404


def test_disconnect_page_removes_it_and_its_comments(client, monkeypatch, setup):
    uid, _ = make_owner(dry_run=False)
    run([comment("c11", "I will kill you")])
    real_client = graph.httpx.AsyncClient
    monkeypatch.setattr(graph.httpx, "AsyncClient", lambda **kw: real_client(
        transport=graph.httpx.MockTransport(lambda req: graph.httpx.Response(200, json={"success": True})), **kw))
    assert client.delete("/pages/p1", headers=auth(uid)).json() == {"disconnected": "p1"}
    with db.SessionLocal() as s:
        assert s.get(Page, "p1") is None and s.get(Comment, "c11") is None


# ---------- step 17: hide / unhide / delete from the app ----------

def test_unhide_hide_delete_endpoints(client, setup):
    uid, _ = make_owner(dry_run=False)
    run([comment("c12", "I will kill you")])
    h = auth(uid)
    r = client.post("/comments/c12/unhide", headers=h)
    assert r.status_code == 200 and r.json()["is_hidden"] is False and r.json()["action"] == "unhidden"
    assert client.post("/comments/c12/hide", headers=h).json()["is_hidden"] is True
    assert client.post("/comments/c12/delete", headers=h).json()["action"] == "deleted"
    assert client.post("/comments/c12/hide", headers=h).status_code == 409  # already deleted
    assert [c[0] for c in setup] == ["hide", "unhide", "hide", "delete"]


def test_comment_actions_need_ownership(client):
    make_owner("u1", dry_run=False)
    run([comment("c13", "I will kill you")])
    stranger, _ = make_owner("u2", pages=(("p9", "Theirs", "t9"),))
    assert client.post("/comments/c13/unhide", headers=auth(stranger)).status_code == 404
    assert client.post("/comments/c13/unhide").status_code == 401
    assert client.post("/comments/nope/hide", headers=auth(stranger)).status_code == 404


def test_facebook_error_is_reported(client, monkeypatch):
    uid, _ = make_owner(dry_run=False)
    run([comment("c14", "I will kill you")])

    async def refuse(comment_id, token=None, attempts=3):
        req = graph.httpx.Request("POST", "https://graph.facebook.com/x")
        raise graph.httpx.HTTPStatusError("bad", request=req, response=graph.httpx.Response(
            400, request=req, json={"error": {"message": "Unsupported post request"}}))

    monkeypatch.setattr(graph, "unhide_comment", refuse)
    r = client.post("/comments/c14/unhide", headers=auth(uid))
    assert r.status_code == 502 and "Unsupported post request" in r.json()["detail"]
