"""Facebook login for the app: start, callback, swap the one-time code for a login token, who am I."""
import html
import logging
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import config
from app.db import get_session
from app.deps import current_user
from app.legal_pages import simple_page
from app.models import User
from app.security import create_access_token
from app.services import facebook_login as fbl

log = logging.getLogger("toxicshield.auth")
router = APIRouter(prefix="/auth", tags=["auth"])


def callback_url(request: Request) -> str:
    base = config.PUBLIC_URL.rstrip("/") if config.PUBLIC_URL else f"https://{request.url.netloc}"
    return f"{base}/auth/facebook/callback"


def _message_page(title: str, text: str, status: int = 200) -> HTMLResponse:
    return HTMLResponse(simple_page(f"ToxicShield - {title}",
                                    f"<h1>{html.escape(title)}</h1><p>{html.escape(text)}</p>"), status_code=status)


@router.get("/facebook/start", include_in_schema=True)
def facebook_start(request: Request, redirect: str | None = Query(None, description="App link, e.g. toxicshield://auth")):
    """Opens the Facebook login dialog. Without `redirect` the result is shown in the browser (for testing)."""
    if not fbl.is_configured():
        return _message_page("Login not configured",
                             "The server is missing FB_APP_ID, FB_LOGIN_CONFIG_ID or a security key.", 503)
    if redirect is not None and not fbl.valid_app_redirect(redirect):
        raise HTTPException(status_code=400, detail="redirect must start with toxicshield://")
    return RedirectResponse(fbl.dialog_url(callback_url(request), fbl.make_state(redirect)), status_code=302)


@router.get("/facebook/callback", include_in_schema=False)
async def facebook_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    error_description: str | None = None,
    session: Session = Depends(get_session),
):
    if error:  # the user pressed Cancel, or Facebook refused
        return _message_page("Login cancelled", error_description or error, 400)
    if not code or not state:
        return _message_page("Login failed", "Facebook did not send a login code.", 400)
    try:
        st = fbl.read_state(state)
        result = await fbl.complete_login(session, code, callback_url(request))
    except fbl.LoginError as exc:
        log.warning("Facebook login failed: %s", exc)
        return _message_page("Login failed", str(exc), 400)

    login_code = fbl.issue_login_code(session, result.user)
    for page_id, err in result.subscribe_errors.items():
        log.warning("Page %s could not be subscribed to the webhook: %s", page_id, err)

    if st.get("redirect"):  # back into the Flutter app
        sep = "&" if "?" in st["redirect"] else "?"
        return RedirectResponse(f"{st['redirect']}{sep}{urlencode({'code': login_code})}", status_code=302)

    # Browser test: show what was connected (no tokens shown)
    rows = "".join(
        f"<li>{html.escape(p.name)} - {'webhook OK' if p.id not in result.subscribe_errors else 'webhook FAILED: ' + html.escape(result.subscribe_errors[p.id])}</li>"
        for p in result.pages) or "<li>No Pages were shared. Log in again and tick at least one Page.</li>"
    body = (f"<h1>Connected</h1><p>Logged in as <b>{html.escape(result.user.name)}</b>.</p>"
            f"<h2>Pages</h2><ul>{rows}</ul><p class='muted'>You can close this window.</p>")
    return HTMLResponse(simple_page("ToxicShield - Connected", body))


class SessionRequest(BaseModel):
    code: str


@router.post("/session")
def create_session(req: SessionRequest, session: Session = Depends(get_session)):
    """Swaps the one-time code from the app link for a login token (valid JWT_DAYS days)."""
    user = fbl.redeem_login_code(session, req.code)
    if user is None:
        raise HTTPException(status_code=401, detail="Login code is invalid or expired. Please log in again.")
    return {"access_token": create_access_token(user.id), "token_type": "bearer",
            "expires_in_days": config.JWT_DAYS, "user": {"id": user.id, "name": user.name}}


@router.get("/me")
def me(user: User = Depends(current_user)):
    """The logged-in user and their connected Pages."""
    return {
        "id": user.id, "name": user.name, "picture_url": user.picture_url,
        "pages": [{"id": p.id, "name": p.name, "picture_url": p.picture_url, "dry_run": p.dry_run,
                   "threshold": p.threshold, "hide_labels": p.hide_labels, "action": p.action}
                  for p in user.pages],
    }
