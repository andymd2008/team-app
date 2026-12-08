import json
import os
from datetime import datetime
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
AGENTS_DIR = ROOT / ".ai-team" / "agents"
RUNS_DIR = ROOT / ".ai-team" / "runs"

load_dotenv(ROOT / ".env")
MODEL = os.getenv("AI_MODEL", "claude-sonnet-5-5")


def load_agents():
    return {p.stem: p.read_text(encoding="utf-8") for p in AGENTS_DIR.glob("*.md")}


def ask(system, prompt, max_tokens=4000):
    client = Anthropic()
    resp = client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(b.text for b in resp.content if b.type == "text")


def board_text(board):
    return "\n\n".join(f"### {m['from']}\n{m['text']}" for m in board)


def run_project(goal):
    agents = load_agents()
    workers = [name for name in agents if name != "manager"]
    board = [{"from": "client", "text": goal}]

    print("-> manager planning...")
    raw = ask(
        agents["manager"],
        f"Project from the client:\n{goal}\n\nYour team: {', '.join(workers)}.\n"
        "Break it into 2-6 tasks. Reply with JSON only, like this:\n"
        '{"tasks": [{"agent": "researcher", "instruction": "..."}]}',
    )
    plan = json.loads(raw[raw.find("{"): raw.rfind("}") + 1])
    board.append({"from": "manager (plan)", "text": json.dumps(plan, indent=2)})

    for task in plan["tasks"]:
        name = task["agent"]
        if name not in agents:
            continue
        print(f"-> {name} working...")
        reply = ask(
            agents[name],
            f"Team board so far:\n{board_text(board)}\n\n"
            f"Your task from the manager:\n{task['instruction']}",
        )
        board.append({"from": name, "text": reply})

    print("-> manager writing final report...")
    final = ask(
        agents["manager"],
        f"Team board:\n{board_text(board)}\n\nWrite the final deliverable for the "
        "client. Combine the team's work, fix any issues the reviewer raised, "
        "and end with clear next steps.",
        max_tokens=8000,
    )
    board.append({"from": "manager (final)", "text": final})

    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    log_file = RUNS_DIR / f"{datetime.now():%Y%m%d-%H%M%S}.md"
    log_file.write_text(f"# Project\n{goal}\n\n{board_text(board)}", encoding="utf-8")
    return {"final": final, "log_file": str(log_file)}
