"""The web part: receives every click and returns the right page."""

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import config, db, runner, say_back, store

HERE = Path(__file__).parent
templates = Jinja2Templates(directory=HERE / "templates")
templates.env.globals["read_say_back"] = say_back.read


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.setup()
    runner.resume()          # take up work that was cut off
    yield


app = FastAPI(title="Agora", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


def page(request: Request, name: str, **context) -> HTMLResponse:
    context["provider"] = config.provider_name()
    return templates.TemplateResponse(request, name, context)


# ---------- all projects

@app.get("/", response_class=HTMLResponse)
def all_projects(request: Request):
    return page(request, "all_projects.html", projects=store.list_projects())


@app.get("/projects/new", response_class=HTMLResponse)
def new_project(request: Request):
    return page(request, "new_project.html", models=list(config.MODELS))


@app.post("/projects")
async def create_project(idea: str = Form(...), model: str = Form(...),
                         limit_amount: float = Form(...), limit_unit: str = Form("money"),
                         name: str = Form("")):
    if not idea.strip():
        raise HTTPException(400, "Type an idea first. It can be rough.")
    if model not in config.MODELS:
        raise HTTPException(400, "Choose one of the listed models.")
    if limit_unit not in ("money", "tokens") or limit_amount <= 0:
        raise HTTPException(400, "Give a spend limit above zero, in money or tokens.")
    made = store.create_project(idea, model, limit_amount, limit_unit, name)
    runner.start_turn(made["agent_id"])
    return RedirectResponse(f"/projects/{made['project_id']}/steps/1", status_code=303)


# ---------- a step

def _step_context(project_id: int, number: int) -> dict:
    project = store.get_project(project_id)
    step = store.get_step(project_id, number) if project else None
    if not step:
        raise HTTPException(404, "There is no such step.")
    agent = step["tasks"][1]["agents"][0]
    return {"project": project, "step": step, "agent": agent,
            "has_say_back": store.latest_say_back(agent["id"]) is not None}


@app.get("/projects/{project_id}/steps/{number}", response_class=HTMLResponse)
def step(request: Request, project_id: int, number: int):
    return page(request, "step.html", **_step_context(project_id, number))


@app.get("/projects/{project_id}/steps/{number}/live", response_class=HTMLResponse)
def step_live(request: Request, project_id: int, number: int):
    return page(request, "_step_live.html", **_step_context(project_id, number))


@app.post("/projects/{project_id}/steps/1/confirm")
def confirm(project_id: int):
    if not store.get_project(project_id):
        raise HTTPException(404, "There is no such project.")
    try:
        store.confirm_understanding(project_id)
    except ValueError as error:
        raise HTTPException(409, str(error))
    runner.tell(project_id)
    return RedirectResponse(f"/projects/{project_id}/steps/1", status_code=303)


# ---------- an agent

def _agent_context(agent_id: int) -> dict:
    agent = store.get_agent(agent_id)
    if not agent:
        raise HTTPException(404, "There is no such agent.")
    return {"agent": agent, "messages": store.messages(agent_id),
            "project": store.get_project(agent["project_id"])}


@app.get("/agents/{agent_id}", response_class=HTMLResponse)
def agent(request: Request, agent_id: int):
    return page(request, "agent.html", **_agent_context(agent_id))


@app.get("/agents/{agent_id}/live", response_class=HTMLResponse)
def agent_live(request: Request, agent_id: int):
    return page(request, "_agent_live.html", **_agent_context(agent_id))


@app.post("/agents/{agent_id}/messages", response_class=HTMLResponse)
async def reply(request: Request, agent_id: int, text: str = Form(...)):
    agent = store.get_agent(agent_id)
    if not agent:
        raise HTTPException(404, "There is no such agent.")
    if agent["step_state"] == "Confirmed":
        raise HTTPException(409, "The understanding is confirmed. This conversation is closed.")
    if not text.strip():
        raise HTTPException(400, "Type a reply first.")
    store.add_message(agent_id, "owner", text.strip())
    runner.start_turn(agent_id)
    return page(request, "_agent_live.html", **_agent_context(agent_id))


# ---------- telling the open screens that something changed

@app.get("/projects/{project_id}/events")
async def events(request: Request, project_id: int):
    queue = runner.listen(project_id)

    async def stream():
        try:
            yield "retry: 2000\n\n"
            while not await request.is_disconnected():
                try:
                    await asyncio.wait_for(queue.get(), timeout=15)
                    yield "data: changed\n\n"
                except asyncio.TimeoutError:
                    yield ": still here\n\n"
        finally:
            runner.stop_listening(project_id, queue)

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache"})
