from pathlib import Path
import os
from urllib.parse import urlsplit

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://nourishverse:nourishverse@127.0.0.1:5432/nourishverse")
PUBLIC_ORIGIN = os.getenv("PUBLIC_ORIGIN", "http://127.0.0.1:8000").rstrip("/")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
COOKIE_NAME = "nv_session"
SESSION_AGE = 60 * 60 * 24 * 7

if urlsplit(PUBLIC_ORIGIN).scheme == "https" and not COOKIE_SECURE:
    raise ValueError("Set COOKIE_SECURE=true with an HTTPS PUBLIC_ORIGIN.")
