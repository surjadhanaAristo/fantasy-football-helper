"""Runtime settings, read from environment variables."""

import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("FFH_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))
DB_PATH = DATA_DIR / "ffh.sqlite3"
SLEEPER_BASE_URL = os.environ.get("FFH_SLEEPER_BASE_URL", "https://api.sleeper.app/v1")
# Sleeper asks clients to fetch the full player list at most once a day.
PLAYERS_CACHE_SECONDS = 24 * 60 * 60
CORS_ORIGINS = [o for o in os.environ.get("FFH_CORS_ORIGINS", "http://localhost:5173").split(",") if o]
ESPN_BASE_URL = os.environ.get("FFH_ESPN_BASE_URL", "https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl")
