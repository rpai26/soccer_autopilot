"""Reads new comments, sorts them, and replies (or drafts replies for you to approve).

  python -m bot.comments_job

Order each run:
  1. Read your Telegram answers (ok / skip / edit) and post approved replies.
  2. Scan recent posts for new comments.
  3. Spam -> hide. Negative/trolls -> ignore. Questions -> reply. Friendly -> reply sometimes.
"""
import random
from datetime import datetime, timezone

from . import ai, config, football, instagram, state as st, telegram


def _data_context() -> str:
    """Facts the AI may use when answering questions."""
    try:
        lines = [f"Competition: {config.COMPETITION_NAME}", "Recent results:"]
        for m in football.recent_results(hours=24 * 7)[-10:]:
            lines.append(f"- {m.home} {m.home_goals}-{m.away_goals} {m.away}")
        rows = football.standings(limit=6)
        if rows:
            lines.append("Table top 6: " + ", ".join(f"{r['pos']}. {r['team']} {r['pts']}pts" for r in rows))
        return "\n".join(lines)
    except Exception as exc:
        return f"(data unavailable: {exc})"


class ReplyBudget:
    def __init__(self) -> None:
        self.left = config.MAX_REPLIES_PER_RUN

    def take(self) -> bool:
        if self.left <= 0:
            return False
        self.left -= 1
        return True


def _post_reply(s: dict, comment_id: str, username: str, text: str, how: str) -> None:
    if config.DRY_RUN:
        print(f"[dry-run] reply to @{username}: {text}")
    else:
        instagram.reply(comment_id, text)
    s["reply_log"].append({
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "to": username, "comment_id": comment_id, "reply": text, "how": how,
    })


def process_approvals(s: dict, budget: ReplyBudget) -> None:
    cmds, s["telegram_offset"] = telegram.read_commands(s["telegram_offset"])
    for action, draft_id, extra in cmds:
        d = s["drafts"].get(draft_id)
        if not d or d["status"] != "pending":
            continue
        if action == "skip":
            d["status"] = "skipped"
            continue
        text = extra if action == "edit" and extra else d["reply"]
        if not ai.is_safe_reply(text) and action != "edit":
            d["status"] = "skipped"
            continue
        # Remember the approval in state; Telegram won't resend the message once read.
        d["status"], d["final"], d["how"] = "approved", text, f"approved:{action}"

    # Send approved drafts (including ones held back by the limit on an earlier run).
    for draft_id, d in s["drafts"].items():
        if d["status"] != "approved":
            continue
        if not budget.take():
            telegram.send("Reply limit reached — remaining approved drafts will go out next run.")
            break
        _post_reply(s, d["comment_id"], d["username"], d["final"], d["how"])
        d["status"] = "sent"


def scan_comments(s: dict, budget: ReplyBudget) -> None:
    if config.REPLY_MODE == "off":
        return
    me = instagram.own_username().lower()
    seen = set(s["seen_comments"])
    context = None
    for media in instagram.recent_media(config.MEDIA_TO_SCAN):
        for c in instagram.comments(media["id"]):
            cid, text, user = c["id"], c.get("text", ""), c.get("username", "")
            if cid in seen:
                continue
            seen.add(cid)
            s["seen_comments"].append(cid)
            if user.lower() == me or not text.strip():
                continue

            bucket = ai.classify(text)
            print(f"@{user}: {text!r} -> {bucket}")

            if bucket == "spam":
                if config.HIDE_SPAM and not config.DRY_RUN:
                    instagram.hide(cid)
                continue
            if bucket == "negative":
                continue  # never feed the trolls
            if bucket == "friendly" and random.random() > config.FRIENDLY_REPLY_CHANCE:
                continue  # leave some comments unanswered — looks human, avoids spam flags

            if context is None:
                context = _data_context()
            reply = ai.draft_reply(text, user, media.get("caption", ""), context)
            if not reply:
                continue

            if config.REPLY_MODE == "auto":
                if budget.take():
                    _post_reply(s, cid, user, reply, f"auto:{bucket}")
            else:  # draft mode: ask you first
                draft_id = str(s["next_draft_id"])
                s["next_draft_id"] += 1
                s["drafts"][draft_id] = {
                    "comment_id": cid, "username": user, "text": text,
                    "reply": reply, "status": "pending",
                }
                telegram.send(
                    f"Draft #{draft_id} ({bucket})\n@{user}: {text}\n\nReply: {reply}\n\n"
                    f"Answer: ok {draft_id} | skip {draft_id} | edit {draft_id} <text>"
                )


def main() -> None:
    s = st.load()
    budget = ReplyBudget()
    try:
        process_approvals(s, budget)
        scan_comments(s, budget)
    finally:
        st.save(s)


if __name__ == "__main__":
    main()
