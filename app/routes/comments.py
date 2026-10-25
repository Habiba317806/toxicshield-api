"""Moderated comments for the app: list, details, and hide / unhide / delete (owner only)."""
from datetime import datetime
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.db import get_session
from app.deps import current_user
from app.models import Comment, Page, User, as_utc
from app.security import decrypt_token
from app.services import graph

router = APIRouter(prefix="/comments", tags=["comments"])


def comment_json(c: Comment) -> dict:
    created = as_utc(c.created_at)
    return {"id": c.id, "page_id": c.page_id, "page_name": c.page.name if c.page else None, "post_id": c.post_id,
            "message": c.message, "author_name": c.author_name,
            "created_at": created.isoformat() if created else None,
            "label": c.label, "confidence": c.confidence, "scores": c.scores, "is_toxic": c.is_toxic,
            "action": c.action, "is_hidden": c.is_hidden, "error": c.error}


def owned_comment(comment_id: str, user: User, session: Session, allow_deleted: bool = False) -> Comment:
    c = session.get(Comment, comment_id)
    if c is None or c.page.user_id != user.id:
        raise HTTPException(status_code=404, detail="Comment not found")
    if c.action == "deleted" and not allow_deleted:
        raise HTTPException(status_code=409, detail="This comment was deleted on Facebook")
    return c


def _cursor(c: Comment) -> str:
    return f"{as_utc(c.created_at).isoformat()}|{c.id}"


@router.get("")
def list_comments(
    page_id: str | None = None,
    label: str | None = None,
    status: Literal["all", "hidden", "visible", "deleted"] = "all",
    toxic_only: bool = Query(True, description="Flagged comments only (default) or every comment"),
    limit: int = Query(30, ge=1, le=100),
    cursor: str | None = Query(None, description="next_cursor from the previous page"),
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
):
    """Newest first. Use `next_cursor` to load more."""
    q = select(Comment).join(Page).where(Page.user_id == user.id)
    if page_id:
        q = q.where(Comment.page_id == page_id)
    if label:
        q = q.where(Comment.label == label)
    if toxic_only:
        q = q.where(Comment.is_toxic.is_(True))
    if status == "hidden":
        q = q.where(Comment.is_hidden.is_(True))
    elif status == "visible":
        q = q.where(Comment.is_hidden.is_(False), Comment.action != "deleted")
    elif status == "deleted":
        q = q.where(Comment.action == "deleted")
    if cursor:
        try:
            at, cid = cursor.split("|", 1)
            at_dt = datetime.fromisoformat(at)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid cursor") from exc
        at_dt = at_dt.replace(tzinfo=None) if session.bind.dialect.name == "sqlite" else at_dt
        q = q.where(or_(Comment.created_at < at_dt, and_(Comment.created_at == at_dt, Comment.id < cid)))
    rows = session.scalars(q.order_by(Comment.created_at.desc(), Comment.id.desc()).limit(limit + 1)).all()
    more = len(rows) > limit
    rows = rows[:limit]
    return {"items": [comment_json(c) for c in rows], "next_cursor": _cursor(rows[-1]) if more else None}


@router.get("/{comment_id}")
def get_comment(comment_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return comment_json(owned_comment(comment_id, user, session, allow_deleted=True))


async def _act(comment_id: str, what: str, user: User, session: Session) -> dict:
    c = owned_comment(comment_id, user, session)
    token = decrypt_token(c.page.token_encrypted)
    try:
        if what == "hide":
            await graph.hide_comment(c.id, token)
            c.is_hidden, c.action = True, "hidden"
        elif what == "unhide":
            await graph.unhide_comment(c.id, token)
            c.is_hidden, c.action = False, "unhidden"
        else:
            await graph.delete_comment(c.id, token)
            c.is_hidden, c.action = False, "deleted"
        c.error = None
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Facebook refused: {graph.describe_error(exc)}") from exc
    session.commit()
    return comment_json(c)


@router.post("/{comment_id}/hide")
async def hide(comment_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return await _act(comment_id, "hide", user, session)


@router.post("/{comment_id}/unhide")
async def unhide(comment_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return await _act(comment_id, "unhide", user, session)


@router.post("/{comment_id}/delete")
async def delete(comment_id: str, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Deletes the comment on Facebook for everyone. Cannot be undone."""
    return await _act(comment_id, "delete", user, session)
