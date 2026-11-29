"""Sorts comments into buckets and drafts short, safe replies.

Works without an AI key too (simple keyword rules + no replies), so you can test for free.
"""
import re

import requests

from . import config

BUCKETS = ("question", "friendly", "negative", "spam")

LINK_RE = re.compile(r"(https?://|www\.|\.com\b|bit\.ly|t\.me)", re.I)
SPAM_WORDS = ("dm me", "promo", "followers", "crypto", "earn $", "check my page", "collab")
NEGATIVE_WORDS = ("idiot", "stupid", "trash", "hate", "scam", "kill", "f***", "fuck", "shit")
# The bot must never say these things, whatever the comment says.
BANNED_IN_REPLY = ("bet", "odds", "wager", "guarantee", "http", "www.", "injur", "transfer", "dm me")

STYLE = (
    "You run a friendly soccer stats account on Instagram. Reply in ONE or TWO short sentences, "
    "max 200 characters, casual and warm, at most one emoji. Never argue, never insult, no politics, "
    "no betting or odds, no links, no claims about injuries, transfers or rumours. "
    "Only state facts found in the DATA section; if the answer is not there, say you're not sure. "
    "Output only the reply text."
)


def _claude(system: str, user: str, max_tokens: int = 120) -> str:
    resp = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": config.ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": config.AI_MODEL,
            "max_tokens": max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        },
        timeout=30,
    )
    resp.raise_for_status()
    return "".join(b.get("text", "") for b in resp.json()["content"]).strip()


def classify(text: str) -> str:
    low = text.lower()
    # cheap rules first — they catch the obvious cases without spending API calls
    if LINK_RE.search(text) or any(w in low for w in SPAM_WORDS):
        return "spam"
    if any(w in low for w in NEGATIVE_WORDS):
        return "negative"
    if not config.ANTHROPIC_API_KEY:
        return "question" if "?" in text else "friendly"
    label = _claude(
        "Classify an Instagram comment on a soccer stats account. Answer with exactly one word: "
        "question, friendly, negative, or spam. 'negative' = insults, trolling, politics, abuse, heated arguments.",
        text,
        max_tokens=5,
    ).lower().strip(" .")
    return label if label in BUCKETS else "negative"  # unsure → stay quiet


def is_safe_reply(reply: str) -> bool:
    low = reply.lower()
    return 0 < len(reply) <= 220 and not any(w in low for w in BANNED_IN_REPLY)


def draft_reply(comment: str, username: str, post_caption: str, data_context: str) -> str | None:
    if not config.ANTHROPIC_API_KEY:
        return None
    reply = _claude(
        STYLE,
        f"POST CAPTION:\n{post_caption}\n\nDATA:\n{data_context}\n\nCOMMENT from @{username}:\n{comment}",
    ).strip().strip('"')
    return reply if is_safe_reply(reply) else None
