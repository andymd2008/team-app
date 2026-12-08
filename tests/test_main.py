from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_create_and_list_task():
    r = client.post("/tasks", json={"title": "Write docs", "assignee": "Andres"})
    assert r.status_code == 201
    task_id = r.json()["id"]
    titles = [t["title"] for t in client.get("/tasks").json()]
    assert "Write docs" in titles

    r = client.put(f"/tasks/{task_id}", json={"title": "Write docs", "done": True})
    assert r.json()["done"] is True

    assert client.delete(f"/tasks/{task_id}").status_code == 204
    assert client.delete(f"/tasks/{task_id}").status_code == 404
