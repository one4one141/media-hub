import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("MEDIAHUB_DATA_DIR", "./backend/data")).expanduser()
DATA_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_PATH = DATA_DIR / "mediahub.sqlite3"
SECRET_KEY = os.environ.get("MEDIAHUB_SECRET_KEY", "")
SESSION_DAYS = int(os.environ.get("MEDIAHUB_SESSION_DAYS", "7"))
COOKIE_SECURE = os.environ.get("MEDIAHUB_COOKIE_SECURE", "false").lower() == "true"
