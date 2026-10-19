"""Tests for the database tables, token encryption and app login tokens (steps 6-8)."""
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DATABASE_URL", "sqlite:///" + (Path(tempfile.mkdtemp()) / "test.db").as_posix())

from app import config, db, security  # noqa: E402
from app.models import Comment, LoginCode, Page, User  # noqa: E402


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setattr(config, "TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(config, "JWT_SECRET", "test-jwt-secret-that-is-long-enough-123")


@pytest.fixture
def session():
    engine = db.make_engine("sqlite://")  # in-memory, fresh for each test
    db.Base.metadata.create_all(engine)
    with db.sessionmaker(bind=engine, expire_on_commit=False)() as s:
        yield s


def test_engine_url_uses_psycopg_driver():
    assert db._engine_url("postgresql://u:p@h:5432/d") == "postgresql+psycopg://u:p@h:5432/d"
    assert db._engine_url("postgres://u:p@h/d") == "postgresql+psycopg://u:p@h/d"
    assert db._engine_url("sqlite:///x.db") == "sqlite:///x.db"


def test_tables_store_user_page_comment(session, keys):
    user = User(fb_user_id="fb1", name="Owner")
    page = Page(id="p1", name="Toxic Shield", token_encrypted=security.encrypt_token("page-token"), user=user)
    session.add_all([user, page])
    session.add(Comment(id="c1", page=page, message="I will kill you", label="Death Threat",
                        confidence=0.99, scores={"Death Threat": 0.99}, is_toxic=True, action="hidden",
                        is_hidden=True))
    session.commit()

    saved = session.get(Page, "p1")
    assert saved.dry_run is True and saved.threshold == 0.80 and saved.hide_labels == [] and saved.action == "hide"
    assert security.decrypt_token(saved.token_encrypted) == "page-token"
    assert saved.comments[0].scores == {"Death Threat": 0.99}
    assert saved.user.name == "Owner"


def test_deleting_user_removes_pages_and_comments(session, keys):
    user = User(fb_user_id="fb2", name="Owner")
    page = Page(id="p2", name="P", token_encrypted=security.encrypt_token("t"), user=user)
    session.add_all([user, page, Comment(id="c2", page=page, message="hi", label="Non-Toxic",
                                         confidence=0.9, is_toxic=False)])
    session.commit()
    session.delete(user)
    session.commit()
    assert session.get(Page, "p2") is None and session.get(Comment, "c2") is None


def test_login_code_table(session):
    user = User(fb_user_id="fb3")
    session.add(user)
    session.flush()
    session.add(LoginCode(code="abc", user_id=user.id, expires_at=datetime.now(timezone.utc) + timedelta(minutes=2)))
    session.commit()
    assert session.get(LoginCode, "abc").user_id == user.id


def test_encrypted_token_is_not_plain_text(keys):
    enc = security.encrypt_token("EAAG-secret-page-token")
    assert "EAAG" not in enc and security.decrypt_token(enc) == "EAAG-secret-page-token"


def test_decrypt_with_wrong_key_fails(keys, monkeypatch):
    enc = security.encrypt_token("t")
    monkeypatch.setattr(config, "TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode())
    with pytest.raises(RuntimeError):
        security.decrypt_token(enc)


def test_jwt_round_trip_and_tampering(keys):
    token = security.create_access_token(42)
    assert security.read_access_token(token) == 42
    with pytest.raises(HTTPException) as err:
        security.read_access_token(token[:-2] + ("AA" if not token.endswith("AA") else "BB"))
    assert err.value.status_code == 401


def test_expired_jwt_rejected(keys, monkeypatch):
    monkeypatch.setattr(config, "JWT_DAYS", -1)
    with pytest.raises(HTTPException):
        security.read_access_token(security.create_access_token(1))


def test_missing_keys_give_clear_errors(monkeypatch):
    monkeypatch.setattr(config, "TOKEN_ENCRYPTION_KEY", "")
    monkeypatch.setattr(config, "JWT_SECRET", "")
    with pytest.raises(RuntimeError):
        security.encrypt_token("t")
    with pytest.raises(HTTPException) as err:
        security.read_access_token("x")
    assert err.value.status_code == 503


def test_db_error_reason_hides_secrets():
    exc = Exception('connection to "postgresql://u:SuperSecret@h:5432/d" failed: password=SuperSecret wrong')
    reason = db._safe_reason(exc)
    assert "SuperSecret" not in reason and "<url>" in reason


def test_check_db_reports_reason_for_bad_url(monkeypatch):
    monkeypatch.setattr(db, "engine", db.make_engine("sqlite:///Z:/no/such/folder/x.db"))
    assert db.check_db().startswith("error: OperationalError: ")


def test_settings_ignore_stray_whitespace(monkeypatch):
    import importlib

    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@h:5432/postgres\n")
    monkeypatch.setenv("JWT_SECRET", "  abc  ")
    try:
        cfg = importlib.reload(config)
        assert cfg.DATABASE_URL == "postgresql://u:p@h:5432/postgres" and cfg.JWT_SECRET == "abc"
    finally:
        monkeypatch.undo()
        importlib.reload(config)


def test_health_reports_database():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        assert c.get("/health").json()["database"] == "ok"
