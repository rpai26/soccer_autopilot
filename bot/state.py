"""A tiny JSON 'memory' so the bot never posts or replies to the same thing twice.

GitHub Actions commits state/state.json back to the repo after every run.
"""
import json
from pathlib import Path

STATE_PATH = Path(__file__).resolve().parent.parent / "state" / "state.json"
MAX_LIST = 2000  # keep the file small

DEFAULT = {
    "posted": [],          # keys like "result:12345"
    "pending_posts": [],   # rendered but not yet published
    "seen_comments": [],   # comment ids already handled
    "drafts": {},          # draft id -> {comment_id, username, text, reply, status}
    "next_draft_id": 1,
    "telegram_offset": 0,
    "reply_log": [],       # what the bot said, for you to review
}


def load() -> dict:
    if STATE_PATH.exists():
        data = json.loads(STATE_PATH.read_text() or "{}")
    else:
        data = {}
    for key, value in DEFAULT.items():
        data.setdefault(key, json.loads(json.dumps(value)))
    return data


def save(state: dict) -> None:
    for key in ("posted", "seen_comments", "reply_log"):
        state[key] = state[key][-MAX_LIST:]
    # forget finished drafts after a while
    drafts = state["drafts"]
    done = [k for k, d in drafts.items() if d["status"] not in ("pending", "approved")]
    for k in done[:-200]:
        drafts.pop(k)
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n")
