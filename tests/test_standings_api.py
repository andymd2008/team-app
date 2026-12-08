"""Backend tests for the standings API (written by Claude Code, backend owner).

No network: ESPN fetches are monkeypatched everywhere.
"""

import time

import pytest
from fastapi.testclient import TestClient

from app import standings
from app.main import app

client = TestClient(app)

TEAM_FIELDS = {"id", "name", "wins", "losses", "ties", "pct", "division", "division_rank"}


@pytest.fixture(autouse=True)
def clear_cache():
    standings._cache.clear()
    yield
    standings._cache.clear()


@pytest.fixture
def espn_down(monkeypatch):
    """Make every ESPN fetch fail so the sample fallback is used."""

    def boom(league):
        raise ConnectionError("ESPN unreachable")

    monkeypatch.setattr(standings, "_fetch_espn", boom)


def test_leagues():
    r = client.get("/api/leagues")
    assert r.status_code == 200
    assert r.json() == ["nba", "nfl", "mlb"]


def test_unknown_league_404():
    assert client.get("/api/standings/nhl").status_code == 404


@pytest.mark.parametrize("league", ["nba", "nfl", "mlb"])
def test_standings_contract_from_fallback(espn_down, league):
    r = client.get(f"/api/standings/{league}")
    assert r.status_code == 200
    body = r.json()
    assert body["league"] == league
    assert "updated" in body
    assert body["teams"], "fallback must provide teams"
    for team in body["teams"]:
        assert TEAM_FIELDS <= set(team)
        assert isinstance(team["wins"], int)
        assert isinstance(team["losses"], int)
        assert isinstance(team["ties"], int)
        assert 0.0 <= team["pct"] <= 1.0
        assert team["division_rank"] >= 1


def test_league_is_case_insensitive(espn_down):
    assert client.get("/api/standings/NBA").status_code == 200


def test_fallback_has_full_rosters(espn_down):
    sizes = {"nba": 30, "nfl": 32, "mlb": 30}
    for league, expected in sizes.items():
        teams = client.get(f"/api/standings/{league}").json()["teams"]
        assert len(teams) == expected


def test_espn_payload_is_parsed(monkeypatch):
    payload = {
        "children": [
            {
                "name": "Eastern Conference",
                "children": [
                    {
                        "name": "Atlantic",
                        "standings": {
                            "entries": [
                                {
                                    "team": {"abbreviation": "NY", "displayName": "New York Nines"},
                                    "stats": [
                                        {"name": "wins", "value": 9},
                                        {"name": "losses", "value": 3},
                                        {"name": "ties", "value": 0},
                                        {"name": "winPercent", "value": 0.75},
                                    ],
                                },
                                {
                                    "team": {"abbreviation": "BOS", "displayName": "Boston Bots"},
                                    "stats": [
                                        {"name": "wins", "value": 11},
                                        {"name": "losses", "value": 1},
                                        {"name": "ties", "value": 0},
                                        {"name": "winPercent", "value": 0.917},
                                    ],
                                },
                            ]
                        },
                    }
                ],
            }
        ]
    }
    monkeypatch.setattr(standings, "_fetch_espn", lambda league: payload)

    body = client.get("/api/standings/nba").json()
    teams = {t["id"]: t for t in body["teams"]}
    assert teams["bos"] == {
        "id": "bos",
        "name": "Boston Bots",
        "wins": 11,
        "losses": 1,
        "ties": 0,
        "pct": 0.917,
        "division": "Atlantic",
        "division_rank": 1,
    }
    assert teams["ny"]["division_rank"] == 2


def test_results_cached_for_ten_minutes(monkeypatch):
    calls = []

    def fake_fetch(league):
        calls.append(league)
        raise ConnectionError("ESPN unreachable")

    monkeypatch.setattr(standings, "_fetch_espn", fake_fetch)

    client.get("/api/standings/nba")
    client.get("/api/standings/nba")
    assert calls == ["nba"], "second request within TTL must hit the cache"

    # Simulate the TTL expiring.
    expires_at, payload = standings._cache["nba"]
    standings._cache["nba"] = (time.monotonic() - 1, payload)
    client.get("/api/standings/nba")
    assert calls == ["nba", "nba"]


def test_fallback_cached_shorter_than_live(monkeypatch, espn_down):
    client.get("/api/standings/nba")
    expires_at, _ = standings._cache["nba"]
    remaining = expires_at - time.monotonic()
    assert remaining <= standings.FALLBACK_TTL_SECONDS + 1

    standings._cache.clear()
    monkeypatch.setattr(standings, "_fetch_espn", lambda league: {})
    monkeypatch.setattr(standings, "_parse_espn", lambda data: [{"pct": 0.5}])
    client.get("/api/standings/nba")
    expires_at, _ = standings._cache["nba"]
    remaining = expires_at - time.monotonic()
    assert remaining > standings.FALLBACK_TTL_SECONDS + 1
    assert remaining <= standings.CACHE_TTL_SECONDS + 1


def test_trailing_slash_redirects_api_routes(espn_down):
    r = client.get("/health/", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"].endswith("/health")
    assert client.get("/health/").json() == {"status": "ok"}

    r = client.get("/api/standings/nba/")
    assert r.status_code == 200
    assert r.json()["league"] == "nba"


def test_trailing_slash_unknown_path_still_404():
    assert client.get("/no-such-page/").status_code == 404


def test_frontend_mounted_at_root():
    # frontend/ may not have an index.html yet (Codex owns it); the mount
    # itself must exist so static files are served from "/" once added.
    mounts = [r for r in app.routes if getattr(r, "name", None) == "frontend"]
    assert len(mounts) == 1
    assert mounts[0].path == ""
