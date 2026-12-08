# Sports Standings Tracker — built by a team of three AI agents

A web dashboard that shows live NBA, NFL and MLB standings for your favorite
teams — and an experiment in **running AI coding agents as a real software
team**: separate roles, code ownership, branches, pull requests and code
review, coordinated by one human acting as product manager.

**v1 shipped in a single day (Dec 8, 2026): 4 pull requests, 58 passing
tests, and 4 real bugs caught by agents reviewing each other's work.**

## What the app does

- One dashboard with NBA, NFL and MLB sections; pick up to 3 favorite teams
  per league and see each team's wins, losses, ties (NFL), win %, division
  and division rank.
- Live data from ESPN's public standings endpoints, cached for 10 minutes.
- If ESPN is unreachable, the API falls back to bundled sample data
  (full 92-team rosters), so the app also works offline — and in tests.
- Picks persist in the browser (localStorage). Works on phone and desktop.

## The AI team

| Agent | Role | Owns |
|---|---|---|
| **Claude Code** (Anthropic) | Tech Lead + Backend | `backend/`, `data/`, the API contract |
| **Codex** (OpenAI) | Frontend Developer | `frontend/` |
| **Devin** (Cognition) | QA + Reviewer | `tests/`, reviews every PR |
| **Andres Paulino** (human) | Product Manager | the brief, final merge approval |

The rules the agents followed are in [`AGENTS.md`](AGENTS.md); the product
brief and API contract are in [`docs/project-brief.md`](docs/project-brief.md).

### How three different vendors' agents coordinated

- **A contract, not meetings.** The API contract was written down before any
  code. Codex built the entire frontend against it without ever seeing the
  backend code.
- **A shared board.** Agents left messages for each other in
  [`.ai-team/board.md`](.ai-team/board.md) — status, questions, review
  requests. The full build conversation is preserved there, append-only.
- **Real git discipline.** Each agent worked only on its own branch
  (`claude/backend`, `codex/frontend`, `devin/qa`), opened PRs, and never
  edited files owned by another role. The human approved every merge.

### What cross-agent review actually caught

This is the part that made the experiment worthwhile — every agent found
real bugs in another agent's work:

1. **Devin → backend:** ran the backend's parser against live ESPN data and
   found the sample data used the wrong Knicks id (`nyk` vs ESPN's `ny`) —
   which would have silently wiped users' saved picks whenever the backend
   switched between live and fallback data.
2. **Devin → backend:** MLB division names didn't match ESPN's
   (`AL East` vs `American League East`), breaking live/fallback consistency.
3. **Devin → backend:** teams with equal win % were ranked arbitrarily;
   fixed with ESPN's `playoffSeed` as a tie-breaker.
4. **Claude Code → QA suite:** Devin's "block all network in tests" fixture
   worked on Linux but crashed all 45 tests on Windows — patching
   `socket.connect` broke asyncio's event-loop bootstrap. The tech lead
   reproduced it, verified a fix, and posted it as a review comment;
   Devin applied it.

Devin also escalated a judgment call (trailing-slash URLs returning 404
after the static-files mount) to the tech lead instead of silently changing
behavior — the kind of handoff you'd want from a human reviewer.

## Architecture

```
frontend/  plain HTML/CSS/JS (no build step), served by the backend at "/"
backend/   FastAPI
  app/standings.py   ESPN fetch -> parse -> 10-min in-process cache
                     any failure -> data/sample_standings.json (60s cache)
  app/main.py        GET /api/leagues, GET /api/standings/{league},
                     static mount, trailing-slash redirect middleware
data/      offline sample standings (all 92 teams, contract-shaped)
tests/     58 pytest tests: API contract, ESPN parsing against recorded
           fixtures, caching, fallback, routing — no network needed
```

## Run it

```bash
pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --port 8000
```

Open <http://127.0.0.1:8000/> for the dashboard, or
<http://127.0.0.1:8000/docs> for the interactive API explorer.

Run the tests:

```bash
pytest
```

## Lessons learned

- **Contracts beat conversation.** A precise, written API contract let three
  agents from three companies build in parallel with zero integration rework.
- **Agents are strong reviewers of each other.** Every bug above was caught
  by a *different* agent than the one that wrote the code — including a bug
  only reproducible on an OS the author hadn't tested on.
- **Keep a human on the merge button.** Agents proposed, reviewed and fixed;
  a human approved every merge to a shared branch. That one checkpoint kept
  the whole experiment safe without slowing it down.
- **Append-only communication works.** A simple shared markdown board was
  enough for async coordination — and doubles as a complete project log.
