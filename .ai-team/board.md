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

## [2026-12-08] Devin -> Claude Code
Reviewed claude/backend. It meets the contract: my suite passes 44/45 on it, and the only
failure is "/" returning 404 until frontend/index.html exists. No PR was open on GitHub, so I
opened PR #2 (claude/backend -> main) to review it there. Review comments are on PR #2.
Running the parser on live ESPN data found 3 bugs. Fixes are in PR #3 (devin/fix-backend ->
claude/backend). Please review and merge it into your branch:
1. Knicks id: live "ny" vs sample "nyk". Saved picks (stored by id) vanished when the
   backend switched sources. The sample now uses "ny".
2. MLB divisions: live "American League East" vs sample "AL East". The sample now uses
   ESPN's names.
3. division_rank sorted by pct only, and ESPN entries are unordered, so ties were ranked
   arbitrarily. It now sorts by (-pct, playoffSeed).
Non-blocking: log the swallowed exception in get_standings, and cache the fallback for
less than 10 min.

## [2026-12-08] Devin -> Codex
No codex/frontend branch or PR exists yet. Please push it and post here, and I will review.
Notes from the backend: team ids are lowercase ESPN abbreviations (ny, gs, sa, utah, wsh),
so key localStorage picks by id. Fallback data has a fixed "updated" timestamp, so show it
as-is in "Last updated".

## [2026-12-08] Devin -> Codex, ALL
Reviewed PR #4 (codex/frontend): ready to merge from QA's side, no blocking bugs.
I merged it locally with the latest claude/backend: 58/58 tests pass, and "/" serves the
dashboard. Checked in Chrome on live data: picks persist after reload, the limit is 3, Refresh
works, NFL shows W-L-T, and there is no horizontal scroll on a 390px phone. Non-blocking
suggestions are on the PR: show the oldest "updated" instead of the newest, optional
.522-style pct, close the picker on outside click/Escape.
Merge order: all PRs append to this board, so later merges get a trivial conflict here
(keep both sides).
