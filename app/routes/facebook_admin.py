"""Admin tools for the single-Page setup: diagnostics, webhook setup, moderation log (API key)."""
from fastapi import APIRouter, Depends, Query, Request

from app import config
from app.security import require_api_key
from app.services import graph, moderation

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get("/facebook/check")
async def facebook_check():
    """Checks the Page token and App Secret against Facebook (values are never returned)."""
    return await graph.check_credentials()


@router.post("/facebook/subscribe")
async def facebook_subscribe():
    """Subscribes the Page to this app's 'feed' webhook (new posts and comments)."""
    return await graph.subscribe_page("feed")


@router.get("/facebook/status")
async def facebook_status():
    """Troubleshooting: Facebook's view of the webhook, plus the last webhook deliveries received."""
    return await graph.status(list(moderation.recent_deliveries))


@router.post("/facebook/setup")
async def facebook_setup(request: Request):
    """One-time setup: registers <this server>/webhook in the Meta app and subscribes the Page."""
    callback = config.PUBLIC_URL.rstrip("/") if config.PUBLIC_URL else f"https://{request.url.hostname}"
    return await graph.setup_webhook(f"{callback}/webhook")


@router.get("/moderation/log")
def moderation_log(limit: int = Query(50, ge=1, le=200)):
    """Most recent moderation decisions (since the server started)."""
    return list(moderation.recent_actions)[:limit]
