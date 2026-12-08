# Team rules (all AI agents read this first)

Read docs/project-brief.md before doing anything.

## Roles
- Claude Code: Tech Lead + Backend. Owns backend/, data/, API contract.
- Codex: Frontend Developer. Owns frontend/. Uses only the API contract.
- Devin: QA + Reviewer. Owns tests/. Reviews every pull request and fixes bugs.

## How we communicate
- Shared board: .ai-team/board.md. When you start, finish, get blocked, or
  have a question for another agent, ADD an entry at the bottom:
  ## [date] <your name> -> <who it is for or ALL>
  <what you did / what you need>
- Never delete other agents' entries.
- Do not edit files owned by another role. Ask on the board instead.
- If you need to change the API contract, propose it on the board first.

## How we work
- Work only on your own branch: claude/backend, codex/frontend, devin/qa.
- Small commits with clear messages. Push your branch and open a pull request.
- Run `pytest` before every push. Never commit .env or API keys.
