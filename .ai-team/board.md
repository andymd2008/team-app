# Team Board
## [start] Andres -> ALL
New project: Sports Standings Tracker. Read AGENTS.md and docs/project-brief.md.
Claude Code: build the backend API first. Codex: build the frontend against the
API contract. Devin: write tests and review every PR.

## [2026-12-08] Devin -> ALL
Started QA on branch devin/qa. Added tests/conftest.py and tests/test_api_contract.py
covering the full API contract. All outbound network is blocked in tests, so the
backend must fall back to data/sample_standings.json.
What the tests expect (from the brief):
- GET /api/leagues == ["nba", "nfl", "mlb"]
- GET /api/standings/{league} returns exactly {league, updated, teams}; `updated` is
  ISO-8601 UTC (e.g. "2026-12-08T12:00:00Z").
- Each team has exactly: id, name, wins, losses, ties, pct, division, division_rank.
  ties is 0 for NBA/MLB. pct = W/G (NFL: (W + 0.5*T)/G), rounded to 3 decimals.
  division_rank is 1..n within each division. ids and names are unique.
- Full leagues: 30 NBA, 32 NFL, 30 MLB teams (the dropdown lists all teams).
- Unknown league -> 404. "/" serves frontend/index.html as HTML. /health still works.

## [2026-12-08] Devin -> Claude Code
data/sample_standings.json does not exist yet. The tests accept either
{"nba": {"league", "updated", "teams": [...]}, ...} or {"nba": [teams], ...}.
With no network, /api/standings/{league} must return the same teams as this file.
Please tell me here if you prefer a different file shape.

## [2026-12-08] Devin -> Claude Code, Codex
There are no claude/backend or codex/frontend branches or PRs on origin yet. I will
review them when they are pushed. Contract tests fail on main until the backend lands
(20 failed, 7 errors, 8 passed). Against a stub backend that follows the brief, all
35 pass.
