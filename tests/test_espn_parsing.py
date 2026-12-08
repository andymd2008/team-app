"""ESPN parsing vs. the offline sample, using trimmed real ESPN payloads.

Live and fallback data must use the same team ids and division names, or a
user's saved picks (stored by id) vanish whenever the backend switches source.
"""
import json
from pathlib import Path

import pytest

from app import standings

FIXTURES = Path(__file__).parent / "fixtures"
LEAGUES = ["nba", "nfl", "mlb"]


def espn_payload(league):
    return json.loads((FIXTURES / f"espn_{league}.json").read_text(encoding="utf-8"))


def sample(league):
    return json.loads(standings.SAMPLE_FILE.read_text(encoding="utf-8"))[league]["teams"]


@pytest.mark.parametrize("league", LEAGUES)
def test_live_ids_match_sample(league):
    live = {t["id"] for t in standings._parse_espn(espn_payload(league))}
    assert live == {t["id"] for t in sample(league)}


@pytest.mark.parametrize("league", LEAGUES)
def test_live_divisions_match_sample(league):
    live = {(t["id"], t["division"]) for t in standings._parse_espn(espn_payload(league))}
    assert live == {(t["id"], t["division"]) for t in sample(league)}


@pytest.mark.parametrize("league", LEAGUES)
def test_parsed_teams_have_only_contract_fields(league):
    fields = {"id", "name", "wins", "losses", "ties", "pct", "division", "division_rank"}
    for team in standings._parse_espn(espn_payload(league)):
        assert set(team) == fields


def entry(abbr, wins, losses, seed):
    return {
        "team": {"abbreviation": abbr, "displayName": abbr},
        "stats": [
            {"name": "wins", "value": wins},
            {"name": "losses", "value": losses},
            {"name": "playoffSeed", "value": seed},
        ],
    }


def test_equal_pct_ranked_by_playoff_seed():
    payload = {"children": [{"name": "AFC West", "standings": {"entries": [
        entry("LV", 5, 7, 10), entry("KC", 9, 3, 2), entry("DEN", 9, 3, 5),
    ]}}]}
    ranks = {t["id"]: t["division_rank"] for t in standings._parse_espn(payload)}
    assert ranks == {"kc": 1, "den": 2, "lv": 3}
