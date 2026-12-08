import json
import socket
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_PATH = ROOT / "data" / "sample_standings.json"
LEAGUES = ["nba", "nfl", "mlb"]


class NetworkBlocked(OSError):
    pass


def _blocked(*args, **kwargs):
    raise NetworkBlocked("live network access is disabled in tests")


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Fail every outbound connection so the backend must use the sample data."""
    # Do not patch socket.socket.connect: on Windows, asyncio's event loop
    # creates a loopback socketpair via connect(). Blocking name resolution
    # and create_connection is enough to stop any real outbound fetch.
    monkeypatch.setattr(socket, "create_connection", _blocked)
    monkeypatch.setattr(socket, "getaddrinfo", _blocked)


@pytest.fixture(scope="session")
def sample():
    assert SAMPLE_PATH.exists(), f"missing fallback data file: {SAMPLE_PATH}"
    return json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))


def sample_teams(sample, league):
    """Teams for a league, whether the file stores a list or a contract-shaped object."""
    entry = sample[league]
    return entry["teams"] if isinstance(entry, dict) else entry


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)
