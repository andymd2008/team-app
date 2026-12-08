"""Tests for the API contract in docs/project-brief.md.

Live network is blocked (see conftest.py), so the backend must fall back to
data/sample_standings.json for every league.
"""
from collections import defaultdict
from datetime import datetime

import pytest

from conftest import LEAGUES, sample_teams

TEAM_FIELDS = {
    "id": str,
    "name": str,
    "wins": int,
    "losses": int,
    "ties": int,
    "pct": float,
    "division": str,
    "division_rank": int,
}
TEAM_COUNTS = {"nba": 30, "nfl": 32, "mlb": 30}


def win_pct(team, league):
    games = team["wins"] + team["losses"] + team["ties"]
    if games == 0:
        return 0.0
    if league == "nfl":
        return (team["wins"] + 0.5 * team["ties"]) / games
    return team["wins"] / games


def assert_valid_team(team, league):
    assert set(team) == set(TEAM_FIELDS), f"unexpected fields: {sorted(team)}"
    for field, kind in TEAM_FIELDS.items():
        value = team[field]
        assert not isinstance(value, bool), f"{field} must not be a bool"
        if kind is float:
            assert isinstance(value, (int, float)), f"{field}={value!r}"
        else:
            assert isinstance(value, kind), f"{field}={value!r}"
    assert team["id"].strip() and team["name"].strip() and team["division"].strip()
    assert team["wins"] >= 0 and team["losses"] >= 0 and team["ties"] >= 0
    assert 0.0 <= team["pct"] <= 1.0
    assert team["pct"] == pytest.approx(win_pct(team, league), abs=0.0011)
    assert team["division_rank"] >= 1
    if league != "nfl":
        assert team["ties"] == 0, f"{league} has no ties"


def assert_valid_divisions(teams):
    ranks = defaultdict(list)
    for team in teams:
        ranks[team["division"]].append(team["division_rank"])
    for division, values in ranks.items():
        assert sorted(values) == list(range(1, len(values) + 1)), (
            f"division {division!r} ranks {sorted(values)} are not 1..n"
        )


def get_standings(client, league):
    r = client.get(f"/api/standings/{league}")
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("application/json")
    return r.json()


# --- /api/leagues ---------------------------------------------------------

def test_leagues(client):
    r = client.get("/api/leagues")
    assert r.status_code == 200
    assert r.json() == LEAGUES


# --- /api/standings/{league} ----------------------------------------------

@pytest.mark.parametrize("league", LEAGUES)
def test_standings_shape(client, league):
    body = get_standings(client, league)
    assert set(body) == {"league", "updated", "teams"}
    assert body["league"] == league
    assert isinstance(body["teams"], list)


@pytest.mark.parametrize("league", LEAGUES)
def test_updated_is_iso8601_utc(client, league):
    updated = get_standings(client, league)["updated"]
    assert isinstance(updated, str)
    parsed = datetime.fromisoformat(updated.replace("Z", "+00:00"))
    assert parsed.utcoffset() is not None and parsed.utcoffset().total_seconds() == 0


@pytest.mark.parametrize("league", LEAGUES)
def test_teams_follow_contract(client, league):
    teams = get_standings(client, league)["teams"]
    assert len(teams) == TEAM_COUNTS[league]
    for team in teams:
        assert_valid_team(team, league)


@pytest.mark.parametrize("league", LEAGUES)
def test_team_ids_and_names_unique(client, league):
    teams = get_standings(client, league)["teams"]
    ids = [t["id"] for t in teams]
    names = [t["name"] for t in teams]
    assert len(ids) == len(set(ids))
    assert len(names) == len(set(names))


@pytest.mark.parametrize("league", LEAGUES)
def test_division_ranks(client, league):
    assert_valid_divisions(get_standings(client, league)["teams"])


@pytest.mark.parametrize("league", LEAGUES)
def test_offline_falls_back_to_sample(client, sample, league):
    teams = get_standings(client, league)["teams"]
    by_id = {t["id"]: t for t in teams}
    expected = sample_teams(sample, league)
    assert set(by_id) == {t["id"] for t in expected}
    for team in expected:
        for field in TEAM_FIELDS:
            assert by_id[team["id"]][field] == team[field], (team["id"], field)


@pytest.mark.parametrize("league", LEAGUES)
def test_repeat_request_is_stable(client, league):
    first = get_standings(client, league)
    second = get_standings(client, league)
    assert first["teams"] == second["teams"]


@pytest.mark.parametrize("league", ["nhl", "xyz", "nba2", "all"])
def test_unknown_league_404(client, league):
    assert client.get(f"/api/standings/{league}").status_code == 404


def test_missing_league_not_200(client):
    assert client.get("/api/standings/").status_code in (404, 307)


# --- sample data file -----------------------------------------------------

def test_sample_has_all_leagues(sample):
    for league in LEAGUES:
        assert league in sample


@pytest.mark.parametrize("league", LEAGUES)
def test_sample_teams_follow_contract(sample, league):
    teams = sample_teams(sample, league)
    assert len(teams) == TEAM_COUNTS[league]
    for team in teams:
        assert_valid_team(team, league)
    assert_valid_divisions(teams)


# --- app shell ------------------------------------------------------------

def test_root_serves_frontend(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert "<html" in r.text.lower()


def test_health_still_available(client):
    assert client.get("/health").json() == {"status": "ok"}
