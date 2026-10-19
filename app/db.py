"""Database connection. SQLite locally (no DATABASE_URL), PostgreSQL (Supabase) in production."""
import re
from collections.abc import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app import config


class Base(DeclarativeBase):
    pass


def _engine_url(url: str) -> str:
    # Supabase gives "postgresql://..."; SQLAlchemy needs the psycopg (v3) driver named.
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def make_engine(url: str | None = None):
    url = _engine_url(url or config.DATABASE_URL)
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    # Small pool: Render free tier + Supabase pooler; pre_ping survives idle disconnects.
    return create_engine(url, pool_size=3, max_overflow=2, pool_pre_ping=True, pool_recycle=300)


engine = make_engine()
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def init_db() -> None:
    """Creates any missing tables (safe to run on every start)."""
    from app import models  # noqa: F401  (registers the tables)

    Base.metadata.create_all(engine)


def check_db() -> str:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return "ok"
    except Exception as exc:  # reported on /health, never raised
        return f"error: {type(exc).__name__}: {_safe_reason(exc)}"


def _safe_reason(exc: Exception) -> str:
    """First line of the driver's message, with any connection URL or password removed."""
    msg = str(getattr(exc, "orig", None) or exc).strip().splitlines()[0] if str(exc).strip() else ""
    msg = re.sub(r"\w+(\+\w+)?://\S+", "<url>", msg)  # never echo a connection string
    msg = re.sub(r"(?i)(password=)\S+", r"\1***", msg)
    return msg[:200]


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one session per request."""
    with SessionLocal() as session:
        yield session
