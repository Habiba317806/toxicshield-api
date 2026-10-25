"""Step 18: comments list/detail, statistics, scan, labels and /health for the app."""
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DATABASE_URL", "sqlite:///" + (Path(tempfile.mkdtemp()) / "test.db").as_posix())

from app import config, db, security  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402
from app.models import Comment, LoginCode, Page, User  # noqa: E402

NOW = datetime.now(timezone.utc)


@pytest.fixture(scope="module")
def client():
    with TestClient(fastapi_app) as c:
        yield c


@pytest.fixture(autouse=True)
def data(monkeypatch):
    monkeypatch.setattr(config, "TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(config, "JWT_SECRET", "jwt-secret-for-tests-long-enough-123456")
    db.init_db()
    with db.SessionLocal() as s:
        for model in (Comment, LoginCode, Page, User):
            s.query(model).delete()
        owner, other = User(fb_user_id="u1", name="Owner"), User(fb_user_id="u2", name="Other")
        enc = security.encrypt_token("t")
        p1 = Page(id="p1", name="Toxic Shield", token_encrypted=enc, user=owner)
        p2 = Page(id="p2", name="Second", token_encrypted=enc, user=owner)
        p9 = Page(id="p9", name="Not mine", token_encrypted=enc, user=other)
        s.add_all([owner, other, p1, p2, p9])

        def add(cid, page, label, days_ago, hidden=False, action="none"):
            s.add(Comment(id=cid, page=page, message=f"text {cid}", author_name="A", label=label, confidence=0.9,
                          scores={label: 0.9}, is_toxic=label != "Non-Toxic", is_hidden=hidden, action=action,
                          created_at=NOW - timedelta(days=days_ago, minutes=int(cid[1:]))))

        add("c1", p1, "Death Threat", 0, hidden=True, action="hidden")
        add("c2", p1, "Vulgar Language", 1)
        add("c3", p2, "Vulgar Language", 2, action="would_hide")
        add("c4", p1, "Non-Toxic", 0)
        add("c5", p1, "body_shaming", 3, action="deleted")
        add("c6", p1, "Religious Attack", 9)  # previous 7-day period
        add("c7", p9, "Death Threat", 0)  # someone else's Page
        s.commit()
        return {"owner": owner.id, "other": other.id}


def h(uid):
    return {"Authorization": f"Bearer {security.create_access_token(uid)}"}


def ids(resp):
    return [c["id"] for c in resp.json()["items"]]


def test_list_is_newest_first_toxic_only_and_mine_only(client, data):
    r = client.get("/comments", headers=h(data["owner"]))
    assert r.status_code == 200
    assert ids(r) == ["c1", "c2", "c3", "c5", "c6"]  # no Non-Toxic c4, no other user's c7
    assert r.json()["items"][0]["page_name"] == "Toxic Shield"
    assert r.json()["items"][0]["created_at"].endswith("+00:00")


def test_list_filters(client, data):
    hh = h(data["owner"])
    assert ids(client.get("/comments?page_id=p2", headers=hh)) == ["c3"]
    assert ids(client.get("/comments?label=Vulgar Language", headers=hh)) == ["c2", "c3"]
    assert ids(client.get("/comments?status=hidden", headers=hh)) == ["c1"]
    assert ids(client.get("/comments?status=visible", headers=hh)) == ["c2", "c3", "c6"]
    assert ids(client.get("/comments?status=deleted", headers=hh)) == ["c5"]
    assert "c4" in ids(client.get("/comments?toxic_only=false", headers=hh))


def test_list_pagination(client, data):
    hh = h(data["owner"])
    first = client.get("/comments?limit=2", headers=hh).json()
    assert [c["id"] for c in first["items"]] == ["c1", "c2"] and first["next_cursor"]
    second = client.get("/comments", params={"limit": 2, "cursor": first["next_cursor"]}, headers=hh).json()
    assert [c["id"] for c in second["items"]] == ["c3", "c5"]
    third = client.get("/comments", params={"limit": 2, "cursor": second["next_cursor"]}, headers=hh).json()
    assert [c["id"] for c in third["items"]] == ["c6"] and third["next_cursor"] is None
    assert client.get("/comments?cursor=garbage", headers=hh).status_code == 400


def test_detail_and_ownership(client, data):
    assert client.get("/comments/c5", headers=h(data["owner"])).json()["action"] == "deleted"  # deleted still viewable
    assert client.get("/comments/c7", headers=h(data["owner"])).status_code == 404
    assert client.get("/comments/c1", headers=h(data["other"])).status_code == 404
    assert client.get("/comments").status_code == 401


def test_stats_summary(client, data):
    s = client.get("/stats/summary?days=7", headers=h(data["owner"])).json()
    assert s["total_toxic"] == 4 and s["total_comments"] == 5  # c1 c2 c3 c5 (+ Non-Toxic c4)
    assert s["previous_period_toxic"] == 1  # c6, 9 days ago
    assert s["hidden"] == 1 and s["deleted"] == 1
    assert s["by_label"]["Vulgar Language"] == 2 and s["by_label"]["Non-Toxic"] == 1 and s["by_label"]["Death Threat"] == 1
    assert client.get("/stats/summary?days=7&page_id=p2", headers=h(data["owner"])).json()["total_toxic"] == 1


def test_stats_daily(client, data):
    d = client.get("/stats/daily?days=7", headers=h(data["owner"])).json()
    assert len(d) == 7 and d[-1]["day"] == NOW.date().isoformat()
    assert sum(x["count"] for x in d) == 4 and d[-1]["count"] >= 1
    assert len(client.get("/stats/daily?days=30", headers=h(data["owner"])).json()) == 30
    assert client.get("/stats/daily?days=0", headers=h(data["owner"])).status_code == 422


def test_scan_needs_login_and_uses_model(client, data):
    assert client.post("/scan", json={"text": "hi"}).status_code == 401
    r = client.post("/scan", json={"text": "I will kill you"}, headers=h(data["owner"]))
    assert r.status_code == 200 and r.json()["label"] == "Death Threat" and r.json()["is_toxic"] is True
    assert client.post("/scan", json={"text": ""}, headers=h(data["owner"])).status_code == 422


def test_labels_public(client):
    labels = client.get("/labels").json()
    assert {x["id"] for x in labels} == {"Death Threat", "Vulgar Language", "Religious Attack",
                                         "Ethnicity Discrimination", "body_shaming", "Non-Toxic"}
    assert all(x["color"].startswith("#") and x["why"] for x in labels)


def test_health_explains_safe_mode(client):
    body = client.get("/health").json()
    assert {"name": "Toxic Shield", "safe_mode": True} in body["connected_pages"]
    assert "fallback_dry_run" in body and "dry_run" not in body
