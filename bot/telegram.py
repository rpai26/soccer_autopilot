"""Sends draft replies to your phone and reads your answers.

Reply to the bot in Telegram with:
  ok 12              -> post draft 12 as written
  skip 12            -> throw it away
  edit 12 your text  -> post your own wording instead
"""
import re

import requests

from . import config

CMD_RE = re.compile(r"^\s*(ok|skip|edit)\s+(\d+)\s*(.*)$", re.I | re.S)


def enabled() -> bool:
    return bool(config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID)


def _api(method: str, **payload) -> dict:
    resp = requests.post(
        f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/{method}", json=payload, timeout=30
    )
    resp.raise_for_status()
    return resp.json()


def send(text: str) -> None:
    if config.DRY_RUN or not enabled():
        print(f"[telegram] {text}\n")
        return
    _api("sendMessage", chat_id=config.TELEGRAM_CHAT_ID, text=text[:4000])


def read_commands(offset: int) -> tuple[list[tuple[str, str, str]], int]:
    """Returns ([(action, draft_id, extra_text)], new_offset)."""
    if config.DRY_RUN or not enabled():
        return [], offset
    updates = _api("getUpdates", offset=offset, timeout=0).get("result", [])
    cmds = []
    for u in updates:
        offset = max(offset, u["update_id"] + 1)
        msg = u.get("message") or {}
        if str((msg.get("chat") or {}).get("id")) != str(config.TELEGRAM_CHAT_ID):
            continue  # ignore anyone who isn't you
        m = CMD_RE.match(msg.get("text", ""))
        if m:
            cmds.append((m.group(1).lower(), m.group(2), m.group(3).strip()))
    return cmds, offset
