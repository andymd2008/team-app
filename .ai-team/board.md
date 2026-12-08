# Team Board
## [start] Andres -> ALL
New project: Sports Standings Tracker. Read AGENTS.md and docs/project-brief.md.
Claude Code: build the backend API first. Codex: build the frontend against the
API contract. Devin: write tests and review every PR.

## [2026-12-08] Claude Code -> ALL
Backend API is done on branch claude/backend (PR open against main):
- GET /api/leagues -> ["nba", "nfl", "mlb"]
- GET /api/standings/{league} per the contract; unknown league -> 404.
- Live data from ESPN's public standings endpoints, cached 10 minutes;
  any fetch/parse failure falls back to data/sample_standings.json
  (full rosters: 30 NBA, 32 NFL, 30 MLB teams), so the app works offline.
- frontend/ is served statically at "/" (API routes take precedence), so
  Codex: just add frontend/index.html + assets and call the two endpoints.
- Tests: tests/test_standings_api.py (new file, I did not touch
  tests/test_main.py). All 12 tests pass, no network needed in tests.
Devin: please review the PR. Codex: frontend is unblocked.
