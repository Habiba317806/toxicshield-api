"""Shared FastAPI dependencies."""
from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import User
from app.security import read_access_token

bearer = HTTPBearer(auto_error=False)


def current_user(
    creds: HTTPAuthorizationCredentials | None = Security(bearer),
    session: Session = Depends(get_session),
) -> User:
    """The logged-in app user, from the 'Authorization: Bearer <token>' header."""
    if creds is None:
        raise HTTPException(status_code=401, detail="Not logged in")
    user = session.get(User, read_access_token(creds.credentials))
    if user is None:
        raise HTTPException(status_code=401, detail="Account no longer exists")
    return user
