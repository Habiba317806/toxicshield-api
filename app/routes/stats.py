"""Numbers for the Dashboard and Statistics screens (the logged-in user's Pages only)."""
from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.deps import current_user
from app.models import Comment, Page, User, as_utc

router = APIRouter(prefix="/stats", tags=["stats"])
LABELS = ["Death Threat", "Vulgar Language", "Religious Attack", "Ethnicity Discrimination", "body_shaming", "Non-Toxic"]


def _rows(session: Session, user: User, since: datetime, page_id: str | None):
    q = (select(Comment.created_at, Comment.label, Comment.is_toxic, Comment.is_hidden, Comment.action)
         .join(Page).where(Page.user_id == user.id))
    if page_id:
        q = q.where(Comment.page_id == page_id)
    bound = since.replace(tzinfo=None) if session.bind.dialect.name == "sqlite" else since
    return [(as_utc(r[0]), *r[1:]) for r in session.execute(q.where(Comment.created_at >= bound)).all()]


@router.get("/summary")
def summary(days: int = Query(7, ge=1, le=365), page_id: str | None = None,
            user: User = Depends(current_user), session: Session = Depends(get_session)):
    """This period vs the previous one of the same length, plus counts per category."""
    now = datetime.now(timezone.utc)
    start, prev_start = now - timedelta(days=days), now - timedelta(days=2 * days)
    rows = _rows(session, user, prev_start, page_id)
    current = [r for r in rows if r[0] >= start]
    previous = [r for r in rows if r[0] < start]
    by_label = Counter(r[1] for r in current)
    toxic = [r for r in current if r[2]]
    return {
        "days": days,
        "total_comments": len(current),
        "total_toxic": len(toxic),
        "previous_period_toxic": sum(1 for r in previous if r[2]),
        "hidden": sum(1 for r in toxic if r[3]),
        "deleted": sum(1 for r in toxic if r[4] == "deleted"),
        "by_label": {label: by_label.get(label, 0) for label in LABELS},
    }


@router.get("/daily")
def daily(days: int = Query(7, ge=1, le=90), page_id: str | None = None,
          user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Toxic comments per day (UTC), oldest first, days without comments included as 0."""
    today = datetime.now(timezone.utc).date()
    first = today - timedelta(days=days - 1)
    since = datetime(first.year, first.month, first.day, tzinfo=timezone.utc)
    counts = Counter(r[0].date() for r in _rows(session, user, since, page_id) if r[2])
    return [{"day": (first + timedelta(days=i)).isoformat(), "count": counts.get(first + timedelta(days=i), 0)}
            for i in range(days)]
