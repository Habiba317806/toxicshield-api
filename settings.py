"""Configuration read from environment variables (or a local .env file)."""
import os

from dotenv import load_dotenv

load_dotenv()


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _list(name: str) -> list[str]:
    return [x.strip() for x in os.getenv(name, "").split(",") if x.strip()]


# Protects /predict endpoints. Leave empty only for local development.
API_KEY = os.getenv("API_KEY", "")

# Facebook / Meta app settings
FB_APP_SECRET = os.getenv("FB_APP_SECRET", "")
FB_VERIFY_TOKEN = os.getenv("FB_VERIFY_TOKEN", "")
FB_PAGE_ACCESS_TOKEN = os.getenv("FB_PAGE_ACCESS_TOKEN", "")
GRAPH_API_VERSION = os.getenv("GRAPH_API_VERSION", "v24.0")
# Public https address of this server (used by /facebook/setup). Empty = taken from the request.
PUBLIC_URL = os.getenv("PUBLIC_URL", "")

# Shown on /privacy and /data-deletion (Meta needs these pages to make the app Live)
CONTACT_EMAIL = os.getenv("CONTACT_EMAIL", "")
POLICY_DATE = os.getenv("POLICY_DATE", "18 October 2026")

# Moderation rules
TOXIC_THRESHOLD = float(os.getenv("TOXIC_THRESHOLD", "0.80"))
# Labels whose comments get hidden. Empty = every toxic label.
HIDE_LABELS = _list("HIDE_LABELS")
# When true, comments are only logged, never hidden on Facebook. Set DRY_RUN=false to go live.
DRY_RUN = _bool("DRY_RUN", True)
