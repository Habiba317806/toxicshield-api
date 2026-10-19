"""Service info, health check and the legal pages Meta requires."""
from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from app import config, legal_pages
from app.db import check_db
from app.state import runtime

router = APIRouter()


@router.get("/")
def root():
    return {"service": "ToxicShield API", "docs": "/docs", "health": "/health"}


@router.get("/health")
def health():
    clf = runtime.get("clf")
    return {
        "status": "ok" if clf else "loading",
        "device": str(clf.device) if clf else None,
        "labels": list(clf.id2label.values()) if clf else [],
        "database": check_db(),
        "facebook_configured": bool(config.FB_APP_SECRET and config.FB_VERIFY_TOKEN and config.FB_PAGE_ACCESS_TOKEN),
        "dry_run": config.DRY_RUN,
    }


@router.get("/privacy", response_class=HTMLResponse, include_in_schema=False)
def privacy():
    return legal_pages.privacy_policy()


@router.get("/data-deletion", response_class=HTMLResponse, include_in_schema=False)
def data_deletion():
    return legal_pages.data_deletion()
