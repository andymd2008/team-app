"""Standings data: ESPN fetch with a 10-minute cache and a sample-data fallback."""

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger(__name__)

LEAGUES = ["nba", "nfl", "mlb"]

_ESPN_PATHS = {
    "nba": "basketball/nba",
    "nfl": "football/nfl",
    "mlb": "baseball/mlb",
}
# level=3 asks ESPN to group standings down to the division level.
_ESPN_URL = "https://site.api.espn.com/apis/v2/sports/{path}/standings?level=3"

CACHE_TTL_SECONDS = 600  # 10 minutes
# Sample data is cached briefly so a short ESPN outage does not pin stale
# fallback data for a full 10 minutes.
FALLBACK_TTL_SECONDS = 60

_REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_FILE = _REPO_ROOT / "data" / "sample_standings.json"

# league -> (expires_at_monotonic, response_payload)
_cache: dict[str, tuple[float, dict[str, Any]]] = {}


def get_standings(league: str) -> dict[str, Any]:
    """Return the API-contract payload for a league, cached for 10 minutes."""
    cached = _cache.get(league)
    if cached is not None and time.monotonic() < cached[0]:
        return cached[1]

    try:
        payload = {
            "league": league,
            "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "teams": _parse_espn(_fetch_espn(league)),
        }
        ttl = CACHE_TTL_SECONDS
    except Exception as exc:
        logger.warning("ESPN standings fetch failed for %s; serving sample data: %s", league, exc)
        payload = _load_sample(league)
        ttl = FALLBACK_TTL_SECONDS

    _cache[league] = (time.monotonic() + ttl, payload)
    return payload


def _fetch_espn(league: str) -> dict[str, Any]:
    url = _ESPN_URL.format(path=_ESPN_PATHS[league])
    response = httpx.get(url, timeout=10.0, follow_redirects=True)
    response.raise_for_status()
    return response.json()


def _parse_espn(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten ESPN's grouped standings into the contract's team list.

    ESPN nests groups (conference -> division) in "children"; teams for a
    group sit in group["standings"]["entries"]. Only leaf groups carry the
    division name we want, so recurse until there are no more children.
    """
    teams: list[dict[str, Any]] = []

    def walk(node: dict[str, Any]) -> None:
        children = node.get("children") or []
        if children:
            for child in children:
                walk(child)
            return
        entries = (node.get("standings") or {}).get("entries") or []
        if not entries:
            return
        division = node.get("name") or node.get("displayName") or ""
        parsed = [_parse_entry(entry, division) for entry in entries]
        # ESPN entries are unordered; playoffSeed applies the official tiebreakers.
        parsed.sort(key=lambda t: (-t["pct"], t.pop("_seed")))
        for rank, team in enumerate(parsed, 1):
            team["division_rank"] = rank
        teams.extend(parsed)

    walk(data)
    if not teams:
        raise ValueError("ESPN payload contained no standings entries")
    return teams


def _parse_entry(entry: dict[str, Any], division: str) -> dict[str, Any]:
    team = entry.get("team") or {}
    stats: dict[str, Any] = {}
    for stat in entry.get("stats") or []:
        key = stat.get("name") or stat.get("type")
        if key is not None and stat.get("value") is not None:
            stats[key] = stat["value"]

    wins = int(stats.get("wins", 0))
    losses = int(stats.get("losses", 0))
    ties = int(stats.get("ties", 0))
    games = wins + losses + ties
    pct = stats.get("winPercent")
    if pct is None:
        pct = (wins + 0.5 * ties) / games if games else 0.0

    return {
        "id": str(team.get("abbreviation") or team.get("id") or "").lower(),
        "name": team.get("displayName") or team.get("name") or "",
        "wins": wins,
        "losses": losses,
        "ties": ties,
        "pct": round(float(pct), 3),
        "division": division,
        "_seed": float(stats.get("playoffSeed", float("inf"))),
    }


def _load_sample(league: str) -> dict[str, Any]:
    with open(SAMPLE_FILE, encoding="utf-8") as f:
        return json.load(f)[league]
