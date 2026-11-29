"""Reads fixtures, scores and the league table from football-data.org (v4 API)."""
import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from . import config

BASE = "https://api.football-data.org/v4"
SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"


@dataclass
class Match:
    id: int
    kickoff: datetime  # UTC
    home: str
    away: str
    status: str        # SCHEDULED, TIMED, IN_PLAY, PAUSED, FINISHED, POSTPONED...
    home_goals: int | None
    away_goals: int | None

    def is_trustworthy_result(self) -> bool:
        """Guardrail: only post a score that looks complete and sane."""
        if self.status != "FINISHED":
            return False
        for g in (self.home_goals, self.away_goals):
            if not isinstance(g, int) or g < 0 or g > 15:
                return False
        return bool(self.home and self.away and self.home != self.away)


def _get(path: str, params: dict | None = None, sample: str | None = None) -> dict:
    if config.USE_SAMPLE_DATA:
        return json.loads((SAMPLE_DIR / sample).read_text())
    if not config.FOOTBALL_DATA_API_KEY:
        raise RuntimeError("FOOTBALL_DATA_API_KEY is not set")
    resp = requests.get(
        BASE + path,
        headers={"X-Auth-Token": config.FOOTBALL_DATA_API_KEY},
        params=params or {},
        timeout=20,
    )
    if resp.status_code >= 400:
        raise RuntimeError(f"football-data.org {resp.status_code}: {resp.text[:400]}")
    return resp.json()


def _team(t: dict) -> str:
    return (t.get("shortName") or t.get("name") or "").strip()


def _to_match(m: dict) -> Match:
    full = (m.get("score") or {}).get("fullTime") or {}
    return Match(
        id=m["id"],
        kickoff=datetime.fromisoformat(m["utcDate"].replace("Z", "+00:00")),
        home=_team(m.get("homeTeam") or {}),
        away=_team(m.get("awayTeam") or {}),
        status=m.get("status", ""),
        home_goals=full.get("home"),
        away_goals=full.get("away"),
    )


def matches_between(start: datetime, end: datetime) -> list[Match]:
    data = _get(
        f"/competitions/{config.COMPETITION}/matches",
        {"dateFrom": start.date().isoformat(), "dateTo": end.date().isoformat()},
        sample="matches.json",
    )
    matches = [_to_match(m) for m in data.get("matches", [])]
    if config.USE_SAMPLE_DATA:
        return matches  # sample file ignores dates
    return [m for m in matches if start <= m.kickoff <= end]


def recent_results(hours: int = 36) -> list[Match]:
    now = datetime.now(timezone.utc)
    ms = matches_between(now - timedelta(hours=hours), now)
    return sorted((m for m in ms if m.is_trustworthy_result()), key=lambda m: m.kickoff)


def standings(limit: int = 10) -> list[dict]:
    data = _get(f"/competitions/{config.COMPETITION}/standings", sample="standings.json")
    for block in data.get("standings", []):
        if block.get("type") == "TOTAL":
            rows = []
            for r in block.get("table", [])[:limit]:
                rows.append({
                    "pos": r["position"],
                    "team": _team(r["team"]),
                    "played": r["playedGames"],
                    "gd": r["goalDifference"],
                    "pts": r["points"],
                })
            return rows
    return []
