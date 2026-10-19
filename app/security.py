"""API-key check, encryption of stored Facebook tokens, and the app's login tokens (JWT)."""
from datetime import datetime, timedelta, timezone

import jwt
from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from app import config

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(key: str | None = Security(api_key_header)):
    if config.API_KEY and key != config.API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key header")


# ---------- Facebook token encryption ----------

def _fernet() -> Fernet:
    if not config.TOKEN_ENCRYPTION_KEY:
        raise RuntimeError("TOKEN_ENCRYPTION_KEY is not set")
    return Fernet(config.TOKEN_ENCRYPTION_KEY.encode())


def encrypt_token(token: str) -> str:
    return _fernet().encrypt(token.encode()).decode()


def decrypt_token(encrypted: str) -> str:
    try:
        return _fernet().decrypt(encrypted.encode()).decode()
    except InvalidToken as exc:
        raise RuntimeError("Stored token cannot be decrypted (wrong TOKEN_ENCRYPTION_KEY?)") from exc


# ---------- App login tokens (JWT) ----------

JWT_ALGORITHM = "HS256"


def create_access_token(user_id: int) -> str:
    if not config.JWT_SECRET:
        raise RuntimeError("JWT_SECRET is not set")
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "iat": now, "exp": now + timedelta(days=config.JWT_DAYS)}
    return jwt.encode(payload, config.JWT_SECRET, algorithm=JWT_ALGORITHM)


def read_access_token(token: str) -> int:
    """Returns the user id, or raises 401 for a missing, expired or forged token."""
    if not config.JWT_SECRET:
        raise HTTPException(status_code=503, detail="Login is not configured on the server")
    try:
        payload = jwt.decode(token, config.JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired login token") from exc
