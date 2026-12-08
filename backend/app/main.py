from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.routing import Mount

from app import standings

app = FastAPI(title="Team App")

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"


@app.middleware("http")
async def redirect_trailing_slash(request: Request, call_next):
    """Restore Starlette's trailing-slash redirects for API routes.

    The root StaticFiles mount matches every path, so the router never falls
    through to its built-in slash redirect; /health/ would 404 without this.
    """
    response = await call_next(request)
    path = request.url.path
    if response.status_code == 404 and len(path) > 1 and path.endswith("/"):
        stripped = "/" + path.strip("/")
        if any(
            route.path_regex.match(stripped)
            for route in app.router.routes
            if not isinstance(route, Mount) and hasattr(route, "path_regex")
        ):
            return RedirectResponse(request.url.replace(path=stripped), status_code=307)
    return response


@app.get("/api/leagues")
def list_leagues() -> list[str]:
    return standings.LEAGUES


@app.get("/api/standings/{league}")
def league_standings(league: str) -> dict:
    league = league.lower()
    if league not in standings.LEAGUES:
        raise HTTPException(status_code=404, detail="Unknown league")
    return standings.get_standings(league)


class TaskIn(BaseModel):
    title: str
    assignee: str | None = None
    done: bool = False


class Task(TaskIn):
    id: int


tasks: dict[int, Task] = {}
next_id = 1


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/tasks")
def list_tasks() -> list[Task]:
    return list(tasks.values())


@app.post("/tasks", status_code=201)
def create_task(data: TaskIn) -> Task:
    global next_id
    task = Task(id=next_id, **data.model_dump())
    tasks[next_id] = task
    next_id += 1
    return task


@app.put("/tasks/{task_id}")
def update_task(task_id: int, data: TaskIn) -> Task:
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    task = Task(id=task_id, **data.model_dump())
    tasks[task_id] = task
    return task


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    if tasks.pop(task_id, None) is None:
        raise HTTPException(status_code=404, detail="Task not found")


from app.agents import run_project


class ProjectIn(BaseModel):
    goal: str


@app.post("/projects")
def create_project(data: ProjectIn):
    return run_project(data.goal)


# Mounted last so API routes above take precedence over static files.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
