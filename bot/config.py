"""All settings come from environment variables (GitHub Secrets in production).

Change the league, brand name, or reply behaviour here or via env vars.
"""
import os


def env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is not None:
        value = value.strip().strip('"').strip("'").strip()  # pasted secrets often carry quotes/newlines
    return value if value not in (None, "") else default


# --- What to post -------------------------------------------------------
COMPETITION = env("COMPETITION", "PL")            # football-data.org code: PL, PD, SA, BL1, FL1, CL...
COMPETITION_NAME = env("COMPETITION_NAME", "Premier League")
DISPLAY_TZ = env("DISPLAY_TZ", "America/New_York")  # kick-off times shown in this time zone
BRAND_NAME = env("BRAND_NAME", "Matchday Cards")
HANDLE = env("HANDLE", "@matchdaycards")
HASHTAGS = env("HASHTAGS", "#soccer #football #PremierLeague")
MAX_RESULT_POSTS_PER_RUN = int(env("MAX_RESULT_POSTS_PER_RUN", "3"))

# --- Data ---------------------------------------------------------------
FOOTBALL_DATA_API_KEY = env("FOOTBALL_DATA_API_KEY")

# --- Instagram (Meta Graph API) ----------------------------------------
IG_USER_ID = env("IG_USER_ID")
IG_ACCESS_TOKEN = env("IG_ACCESS_TOKEN")
GRAPH_API_VERSION = env("GRAPH_API_VERSION", "v21.0")
# Public URL folder where card images can be fetched by Instagram, e.g.
# https://raw.githubusercontent.com/<you>/<repo>/main/docs/cards
PUBLIC_IMAGE_BASE_URL = env("PUBLIC_IMAGE_BASE_URL")

# --- AI (comment sorting + reply writing) -------------------------------
ANTHROPIC_API_KEY = env("ANTHROPIC_API_KEY")
AI_MODEL = env("AI_MODEL", "claude-haiku-5-5")

# --- Telegram (your phone approves draft replies) -----------------------
TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = env("TELEGRAM_CHAT_ID")

# --- Reply brakes ---------------------------------------------------------
REPLY_MODE = env("REPLY_MODE", "draft")           # draft | auto | off
MAX_REPLIES_PER_RUN = int(env("MAX_REPLIES_PER_RUN", "5"))
FRIENDLY_REPLY_CHANCE = float(env("FRIENDLY_REPLY_CHANCE", "0.6"))  # don't answer every "nice!"
HIDE_SPAM = env("HIDE_SPAM", "1") == "1"
MEDIA_TO_SCAN = int(env("MEDIA_TO_SCAN", "8"))     # how many recent posts to check for comments

# --- Testing ----------------------------------------------------------------
DRY_RUN = env("DRY_RUN", "0") == "1"               # render + print, never post
USE_SAMPLE_DATA = env("USE_SAMPLE_DATA", "0") == "1"  # use files in sample_data/ instead of APIs
