"""Configuration read from environment variables (or a local .env file)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent  # project folder
load_dotenv(ROOT / ".env")

# Values pasted into a dashboard often carry a stray space or line break; ignore them.
for _name in [n for n in os.environ if n.isupper()]:
    _value = os.environ[_name]
    if _value != _value.strip():
        os.environ[_name] = _value.strip()


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _list(name: str) -> list[str]:
    return [x.strip() for x in os.getenv(name, "").split(",") if x.strip()]


# Protects /predict endpoints. Leave empty only for local development.
API_KEY = os.getenv("API_KEY", "")

# Database. Empty = a local SQLite file (fine for development and tests).
# Production: the Supabase "Session pooler" postgresql:// address.
DATABASE_URL = os.getenv("DATABASE_URL", "") or f"sqlite:///{(ROOT / 'toxicshield.db').as_posix()}"

# Encrypts Facebook Page tokens stored in the database (Fernet key).
TOKEN_ENCRYPTION_KEY = os.getenv("TOKEN_ENCRYPTION_KEY", "")
# Signs the app's login tokens (JWT).
JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_DAYS = int(os.getenv("JWT_DAYS", "30"))

# Facebook / Meta app settings
FB_APP_ID = os.getenv("FB_APP_ID", "")
FB_APP_SECRET = os.getenv("FB_APP_SECRET", "")
FB_LOGIN_CONFIG_ID = os.getenv("FB_LOGIN_CONFIG_ID", "")  # Facebook Login for Business configuration
FB_VERIFY_TOKEN = os.getenv("FB_VERIFY_TOKEN", "")
FB_PAGE_ACCESS_TOKEN = os.getenv("FB_PAGE_ACCESS_TOKEN", "")  # single-Page mode (before the app login)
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
