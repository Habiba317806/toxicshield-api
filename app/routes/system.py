"""Service info, health check and the legal pages Meta requires."""
from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from app import config, legal_pages
from app.db import SessionLocal, check_db
from app.models import Page
from app.state import runtime

router = APIRouter()


@router.get("/")
def root():
    return {"service": "ToxicShield API", "docs": "/docs", "health": "/health"}


def _connected_pages() -> list[dict] | str:
    try:
        with SessionLocal() as s:
            return [{"name": p.name, "safe_mode": p.dry_run} for p in s.query(Page).order_by(Page.name).all()]
    except Exception:  # database problems are already reported in "database"
        return "unavailable"


@router.get("/health")
def health():
    clf = runtime.get("clf")
    return {
        "status": "ok" if clf else "loading",
        "device": str(clf.device) if clf else None,
        "labels": list(clf.id2label.values()) if clf else [],
        "database": check_db(),
        "facebook_login_configured": bool(config.FB_APP_ID and config.FB_LOGIN_CONFIG_ID and config.FB_APP_SECRET),
        # Each connected Page follows its own safe-mode setting (shown here, set in the app).
        "connected_pages": _connected_pages(),
        # Only used for Pages that were NOT connected through the login (old single-Page setup).
        "fallback_page_configured": bool(config.FB_PAGE_ACCESS_TOKEN),
        "fallback_dry_run": config.DRY_RUN,
    }


@router.get("/privacy", response_class=HTMLResponse, include_in_schema=False)
def privacy():
    return legal_pages.privacy_policy()


@router.get("/data-deletion", response_class=HTMLResponse, include_in_schema=False)
def data_deletion():
    return legal_pages.data_deletion()
