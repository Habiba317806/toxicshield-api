"""The logged-in user's connected Pages: list, change moderation settings, disconnect."""
import logging
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.db import get_session
from app.deps import current_user
from app.models import Page, User
from app.security import decrypt_token
from app.services import graph

log = logging.getLogger("toxicshield.pages")
router = APIRouter(prefix="/pages", tags=["pages"])

TOXIC_LABELS = {"Death Threat", "Vulgar Language", "Religious Attack", "Ethnicity Discrimination", "body_shaming"}


def page_json(p: Page) -> dict:
    return {"id": p.id, "name": p.name, "picture_url": p.picture_url, "dry_run": p.dry_run,
            "threshold": p.threshold, "hide_labels": list(p.hide_labels or []), "action": p.action,
            "connected_at": p.connected_at.isoformat() if p.connected_at else None}


def owned_page(page_id: str, user: User, session: Session) -> Page:
    page = session.get(Page, page_id)
    if page is None or page.user_id != user.id:  # same answer for "missing" and "not yours"
        raise HTTPException(status_code=404, detail="Page not found")
    return page


class PageSettings(BaseModel):
    dry_run: bool | None = None
    threshold: float | None = Field(None, ge=0.5, le=0.99)
    hide_labels: list[str] | None = None
    action: Literal["hide", "delete"] | None = None

    @field_validator("hide_labels")
    @classmethod
    def known_labels(cls, v):
        if v is not None and not set(v) <= TOXIC_LABELS:
            raise ValueError(f"unknown label(s): {sorted(set(v) - TOXIC_LABELS)}")
        return v


@router.get("")
def list_pages(user: User = Depends(current_user)):
    return [page_json(p) for p in user.pages]


@router.patch("/{page_id}")
def update_page(page_id: str, body: PageSettings, user: User = Depends(current_user),
                session: Session = Depends(get_session)):
    page = owned_page(page_id, user, session)
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(page, key, value)
    session.commit()
    return page_json(page)


@router.delete("/{page_id}")
async def disconnect_page(page_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Stops moderating the Page: unsubscribes the webhook and deletes the Page and its comments."""
    page = owned_page(page_id, user, session)
    token = decrypt_token(page.token_encrypted)
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            await client.request("DELETE", f"{graph.base_url()}/{page_id}/subscribed_apps",
                                 params={"access_token": token, "appsecret_proof": graph.appsecret_proof(token)})
    except httpx.HTTPError:  # still delete our copy; Facebook can be cleaned up later
        log.warning("Could not unsubscribe page %s from the webhook", page_id)
    session.delete(page)
    session.commit()
    return {"disconnected": page_id}
