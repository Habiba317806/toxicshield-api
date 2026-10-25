"""Actions on a moderated comment from the app: hide, unhide, delete (owner only)."""
import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_session
from app.deps import current_user
from app.models import Comment, User
from app.security import decrypt_token
from app.services import graph

router = APIRouter(prefix="/comments", tags=["comments"])


def comment_json(c: Comment) -> dict:
    return {"id": c.id, "page_id": c.page_id, "page_name": c.page.name if c.page else None, "post_id": c.post_id,
            "message": c.message, "author_name": c.author_name,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "label": c.label, "confidence": c.confidence, "scores": c.scores, "is_toxic": c.is_toxic,
            "action": c.action, "is_hidden": c.is_hidden, "error": c.error}


def owned_comment(comment_id: str, user: User, session: Session) -> Comment:
    c = session.get(Comment, comment_id)
    if c is None or c.page.user_id != user.id:
        raise HTTPException(status_code=404, detail="Comment not found")
    if c.action == "deleted":
        raise HTTPException(status_code=409, detail="This comment was deleted on Facebook")
    return c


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
