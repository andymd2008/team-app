# Project: Sports Standings Tracker

## Goal
A web app where the user picks their top 3 teams in the NBA, NFL and MLB and
sees each team's current standing (wins, losses, ties if NFL, win %, rank in
its division) on one dashboard.

## Features (v1)
1. Dashboard page with three sections: NBA, NFL, MLB.
2. Each section shows the user's 3 favorite teams as cards: team name,
   W-L(-T), win %, division and division rank.
3. A "Pick teams" option per league with a dropdown of all teams in that
   league. Choices are saved in the browser (localStorage).
4. A "Last updated" time and a Refresh button.
5. Works on phone and desktop.

## Data
- Backend fetches standings from ESPN's public standings endpoints
  (unofficial, no key needed) and caches them for 10 minutes.
- If the fetch fails, fall back to data/sample_standings.json so the app
  always works offline and in tests.

## API contract (backend and frontend must both follow this)
GET /api/leagues -> ["nba", "nfl", "mlb"]
GET /api/standings/{league} ->
{
  "league": "nba",
  "updated": "2026-12-08T12:00:00Z",
  "teams": [
    {"id": "bos", "name": "Boston Celtics", "wins": 18, "losses": 5,
     "ties": 0, "pct": 0.783, "division": "Atlantic", "division_rank": 1}
  ]
}
Unknown league -> 404.

## Tech
- Backend: Python FastAPI in backend/app (already exists). Serve the
  frontend from frontend/ at "/" and move the existing JSON "/" route.
- Frontend: plain HTML, CSS, JavaScript in frontend/ (no build step).
- Tests: pytest in tests/. All tests must pass before merging.
