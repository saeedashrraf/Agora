"""The web part: receives every click and returns the right page."""

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import config, db, providers, runner, say_back, store

HERE = Path(__file__).parent
templates = Jinja2Templates(directory=HERE / "templates")
templates.env.globals["read_say_back"] = say_back.read
templates.env.globals["model_name"] = store.model_name

GREEK = "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ"


def shown(kind: str, item: dict) -> tuple[str, str]:
    """The state to show for an item, and the stamp's look: go, you, pause, stop, done, off, bad."""
    run = item.get("run") or item.get("state")
    if kind == "project":
        return item["state"], {"Running": "go", "Paused": "pause", "Stopped": "stop"}.get(item["state"], "done")
    if run == "Stopped":
        return "Stopped", "stop"
    if kind == "agent":
        if run == "Paused":
            return ("Pausing" if item["state"] == "Thinking" else "Paused"), "pause"
        return {"Thinking": ("Running", "go"), "Asks you": ("Asks you", "you"),
                "Failed": ("Failed", "bad"), "Done": ("Done", "done"),
                "Idle": ("Not started", "off")}.get(item["state"], (item["state"], "off"))
    if run == "Paused":
        return "Paused", "pause"
    if kind == "step":
        return ("Confirmed", "done") if item["state"] == "Confirmed" else ("Running", "go")
    return {"Done": ("Done", "done"), "Running": ("Running", "go")}.get(item["state"], ("Not started", "off"))


def spend(item: dict, project: dict) -> str:
    if project["limit_unit"] == "tokens":
        return f"{item.get('spent_tokens', 0):,} tokens"
    return f"${item.get('spent_money', 0):.2f}"


templates.env.globals.update(shown=shown, spend=spend, greek=lambda n: GREEK[(n - 1) % len(GREEK)])


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.setup()
    runner.take_up_cut_off_work()
    yield


app = FastAPI(title="Agora", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


def page(request: Request, name: str, **context) -> HTMLResponse:
    context["provider"] = config.provider_name()
    return templates.TemplateResponse(request, name, context)


# ---------- all projects

@app.get("/", response_class=HTMLResponse)
def all_projects(request: Request, part: str = ""):
    projects = [store.project_tree(p["id"]) for p in store.list_projects()]
    return page(request, "_projects_list.html" if part == "list" else "all_projects.html",
                projects=projects)


@app.get("/projects/new", response_class=HTMLResponse)
def new_project(request: Request):
    return page(request, "new_project.html", **_model_fields())


# ---------- the model list: fetched from the provider, never fixed in code

def _model_fields(chosen: str = "", effort: str = "", problem: str = "") -> dict:
    models, fetched_at = store.saved_models()
    model = next((m for m in models if m.id == chosen), models[0] if models else None)
    if model and effort not in model.efforts:
        effort = config.STARTING_EFFORT if config.STARTING_EFFORT in model.efforts else \
            (model.efforts[0] if model.efforts else "")
    return {"models": models, "fetched_at": fetched_at, "model": model,
            "effort": effort, "problem": problem}


@app.get("/models/fields", response_class=HTMLResponse)
def model_fields(request: Request, model: str = "", effort: str = ""):
    """The model and effort boxes again, after another model was chosen."""
    return page(request, "_model_fields.html", **_model_fields(model, effort))


@app.post("/models/refresh", response_class=HTMLResponse)
async def refresh_models(request: Request, model: str = Form(""), effort: str = Form("")):
    """Ask the provider for its models now, and keep the list."""
    problem = ""
    try:
        store.save_models(await providers.list_models())
    except providers.ProviderError as error:
        problem = str(error)
    return page(request, "_model_fields.html", **_model_fields(model, effort, problem))


@app.post("/projects")
async def create_project(idea: str = Form(...), model: str = Form(""), effort: str = Form(""),
                         limit_amount: float = Form(...), limit_unit: str = Form("money"),
                         name: str = Form("")):
    if not idea.strip():
        raise HTTPException(400, "Type an idea first. It can be rough.")
    chosen = next((m for m in store.saved_models()[0] if m.id == model), None)
    if not chosen:
        raise HTTPException(400, "Choose one of the listed models. Press Refresh models if the list is empty.")
    if effort and effort not in chosen.efforts:
        raise HTTPException(400, f"{chosen.name} does not offer the effort {effort}.")
    if limit_unit not in ("money", "tokens") or limit_amount <= 0:
        raise HTTPException(400, "Give a spend limit above zero, in money or tokens.")
    made = store.create_project(idea, model, limit_amount, limit_unit, name, effort or None)
    runner.start_turn(made["agent_id"])
    return RedirectResponse(f"/projects/{made['project_id']}/steps/1", status_code=303)


# ---------- the frame: tree on the left, top bar with the path and Pause and Stop

def _frame(project_id: int, level: str, level_id: int, open_step: int | None) -> dict:
    tree = store.project_tree(project_id)
    if not tree:
        raise HTTPException(404, "There is no such project.")
    steps = {s["id"]: s for s in tree["steps"]}
    path = [("All projects", "/")]
    if level == "project":
        item, up = tree, "/"
        path.append((tree["name"], None))
    elif level == "step":
        item = steps[level_id]
        up = f"/projects/{project_id}"
        path += [(tree["name"], up), (f"Step {item['number']}", None)]
    else:
        step = steps[open_step]
        task = next(t for t in step["tasks"] for a in t["agents"] if a["id"] == level_id)
        item = next(a for a in task["agents"] if a["id"] == level_id)
        up = f"/projects/{project_id}/steps/{step['number']}"
        path += [(tree["name"], f"/projects/{project_id}"), (f"Step {step['number']}", up),
                 (task["name"], None), (item["name"], None)]
    return {"tree": tree, "project": tree, "level": level, "level_id": level_id,
            "here": (level, level_id), "open_step": open_step, "item": item,
            "path": path, "up": up}


def _framed(request: Request, page_name: str, live_name: str, part: str, context: dict):
    names = {"tree": "_tree.html", "bar": "_bar.html", "now": "_now.html",
             "card": "_agent_card.html", "live": live_name}
    return page(request, names.get(part, page_name), **context)


@app.post("/run/{level}/{level_id}/{action}")
async def run(level: str, level_id: int, action: str, back: str = Form("/")):
    """Pause, Resume or Stop a level, acting on everything inside it."""
    if level not in store.LEVELS or action not in ("pause", "resume", "stop"):
        raise HTTPException(404, "There is no such action.")
    if store.project_of(level, level_id) is None:
        raise HTTPException(404, "There is no such item.")
    getattr(runner, action)(level, level_id)
    return RedirectResponse(back if back.startswith("/") else "/", status_code=303)


# ---------- a project

@app.get("/projects/{project_id}", response_class=HTMLResponse)
def project(request: Request, project_id: int, part: str = ""):
    context = _frame(project_id, "project", project_id, None)
    return _framed(request, "project.html", "_project_live.html", part, context)


# ---------- a step

def _step_context(project_id: int, number: int) -> dict:
    step = store.get_step(project_id, number)
    if not step:
        raise HTTPException(404, "There is no such step.")
    context = _frame(project_id, "step", step["id"], step["id"])
    agent = context["item"]["tasks"][1]["agents"][0]
    context.update(step=context["item"], agent=agent,
                   has_say_back=store.latest_say_back(agent["id"]) is not None)
    return context


@app.get("/projects/{project_id}/steps/{number}", response_class=HTMLResponse)
def step(request: Request, project_id: int, number: int, part: str = ""):
    return _framed(request, "step.html", "_step_live.html", part, _step_context(project_id, number))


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
    found = store.get_agent(agent_id)
    if not found:
        raise HTTPException(404, "There is no such agent.")
    context = _frame(found["project_id"], "agent", agent_id, found["step_id"])
    context.update(agent=found, messages=store.messages(agent_id))
    return context


@app.get("/agents/{agent_id}", response_class=HTMLResponse)
def agent(request: Request, agent_id: int, part: str = ""):
    return _framed(request, "agent.html", "_agent_live.html", part, _agent_context(agent_id))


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
    store.clear_draft(agent_id)
    if agent["run"] != "Running":
        store.resume_agent(agent_id)   # a reply to a paused or stopped agent starts it again
    runner.start_turn(agent_id)
    runner.tell(agent["project_id"])
    return page(request, "_agent_live.html", **_agent_context(agent_id))


# ---------- telling the open screens that something changed

@app.get("/events")
async def all_events(request: Request):
    return await events(request, runner.EVERYTHING)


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
