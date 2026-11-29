"""Plain template captions — predictable, factual, and cheap (no AI needed)."""
from zoneinfo import ZoneInfo

from . import config
from .football import Match


def _tags() -> str:
    return f"\n\n{config.HASHTAGS}"


def fixtures(matches: list[Match], day_label: str) -> str:
    tz = ZoneInfo(config.DISPLAY_TZ)
    lines = [f"⚽ {config.COMPETITION_NAME} today — {day_label}", ""]
    for m in matches:
        t = m.kickoff.astimezone(tz).strftime("%-I:%M %p %Z")
        lines.append(f"{t}  {m.home} vs {m.away}")
    lines += ["", "Who are you backing today? 👇"]
    return "\n".join(lines) + _tags()


def result(m: Match) -> str:
    return (
        f"FT: {m.home} {m.home_goals}–{m.away_goals} {m.away} ({config.COMPETITION_NAME})\n\n"
        "Fair result? Tell us below 👇" + _tags()
    )


def table(rows: list[dict]) -> str:
    if not rows:
        return "League table update" + _tags()
    top = rows[0]
    return (
        f"📊 {config.COMPETITION_NAME} top 10 this week.\n"
        f"{top['team']} lead on {top['pts']} points.\n\n"
        "Who finishes top-4? 👇" + _tags()
    )
