"""The web part: receives every click and returns the right page."""

from urllib.parse import quote
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, StreamingResponse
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
        if item["state"] == "Paused" and item.get("paused_reason") == "limit reached":
            return "Limit reached", "pause"
        return item["state"], {"Running": "go", "Paused": "pause", "Stopped": "stop"}.get(item["state"], "done")
    if kind == "task" and item["state"] == "Done":
        return "Done", "done"                       # a finished task stays finished
    if run == "Stopped":
        return "Stopped", "stop"
    if kind == "agent":
        if run == "Paused":
            if item.get("held") or item.get("paused_reason") == "limit reached":
                return "Limit reached", "pause"
            return ("Pausing" if item["state"] == "Thinking" else "Paused"), "pause"
        return {"Thinking": ("Running", "go"), "Asks you": ("Asks you", "you"),
                "Failed": ("Failed", "bad"), "Done": ("Done", "done"),
                "Idle": ("Not started", "off")}.get(item["state"], (item["state"], "off"))
    if run == "Paused":
        held = item.get("held") or item.get("paused_reason") == "limit reached"
        return ("Limit reached" if held else "Paused"), "pause"
    if kind == "step":
        return ("Confirmed", "done") if item["state"] == "Confirmed" else ("Running", "go")
    return {"Done": ("Done", "done"), "Running": ("Running", "go")}.get(item["state"], ("Not started", "off"))


def spend(item: dict, project: dict, unit: str | None = None) -> str:
    if (unit or project["limit_unit"]) == "tokens":
        return f"{item.get('spent_tokens', 0):,} tokens"
    return f"${item.get('spent_money', 0):.2f}"


def amount(value: float, unit: str) -> str:
    if unit == "tokens":
        return f"{int(value):,} token" + ("" if int(value) == 1 else "s")
    return f"${value:g}"


def limit_of(item: dict) -> tuple[float, str] | None:
    return (item["limit_amount"], item["limit_unit"] or "money") if item.get("limit_amount") else None


templates.env.globals.update(shown=shown, spend=spend, amount=amount, limit_of=limit_of,
                             greek=lambda n: GREEK[(n - 1) % len(GREEK)])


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
            "effort": effort, "problem": problem, "price": store.price_of(model.id) if model else (0, 0)}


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
    if not problem and (store.models_without_price() or not store.prices_checked()[0]):
        try:   # the first time, fetch the published prices too
            store.save_published_prices(await providers.published_prices())
        except providers.ProviderError:
            pass   # Settings for all projects shows why, with Refresh
    return page(request, "_model_fields.html", **_model_fields(model, effort, problem))


def _links(text: str) -> list[str]:
    """Links typed one to a line. Only web addresses are kept."""
    return [line.strip() for line in text.splitlines() if line.strip().startswith(("http://", "https://"))]


async def _files(uploads: list[UploadFile]) -> list[tuple[str, bytes]]:
    return [(u.filename, await u.read()) for u in uploads if u.filename]


@app.post("/projects")
async def create_project(idea: str = Form(...), model: str = Form(""), effort: str = Form(""),
                         limit_amount: float = Form(...), limit_unit: str = Form("money"),
                         name: str = Form(""), links: str = Form(""),
                         files: list[UploadFile] = File(default=[])):
    if not idea.strip():
        raise HTTPException(400, "Type an idea first. It can be rough.")
    chosen = next((m for m in store.saved_models()[0] if m.id == model), None)
    if not chosen:
        raise HTTPException(400, "Choose one of the listed models. Press Refresh models if the list is empty.")
    if effort and effort not in chosen.efforts:
        raise HTTPException(400, f"{chosen.name} does not offer the effort {effort}.")
    if limit_unit not in ("money", "tokens") or limit_amount <= 0:
        raise HTTPException(400, "Give a spend limit above zero, in money or tokens.")
    made = store.create_project(idea, model, limit_amount, limit_unit, name, effort or None,
                                files=await _files(files), links=_links(links))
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
    elif level == "task":
        step = steps[open_step]
        item = next(t for t in step["tasks"] if t["id"] == level_id)
        up = f"/projects/{project_id}/steps/{step['number']}"
        path += [(tree["name"], f"/projects/{project_id}"), (f"Step {step['number']}", up), (item["name"], None)]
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
             "card": "_agent_card.html", "council": "_council_card.html", "live": live_name}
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
                   councils=[store.council(c["id"]) for c in context["item"]["councils"]],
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
    held = next(((lvl, lid) for lvl, lid in store.chain(agent_id)
                 if (store._level_row(lvl, lid) or {}).get("paused_reason") == "limit reached"), None)
    context.update(agent=found, messages=store.messages(agent_id),
                   held=(held, store.level_name(*held)) if held else None,
                   requests=store.requests_for(agent_id), models=store.saved_models()[0],
                   council=store.council(found["council_id"]) if found["council_id"] else None,
                   prices=dict((p["model_id"], p) for p in store.prices()))
    return context


@app.get("/agents/{agent_id}", response_class=HTMLResponse)
def agent(request: Request, agent_id: int, part: str = ""):
    return _framed(request, "agent.html", "_agent_live.html", part, _agent_context(agent_id))


def _open_agent(agent_id: int) -> dict:
    agent = store.get_agent(agent_id)
    if not agent:
        raise HTTPException(404, "There is no such agent.")
    if agent["step_state"] == "Confirmed":
        raise HTTPException(409, "The understanding is confirmed. This conversation is closed.")
    return agent


@app.post("/agents/{agent_id}/messages", response_class=HTMLResponse)
async def reply(request: Request, agent_id: int, text: str = Form(""), kind: str = Form("reply"),
                links: str = Form(""), files: list[UploadFile] = File(default=[])):
    """A message to the agent: a reply, comments on ticked lines of its
    say-back (one comment each), or a request to expand ticked lines.
    Material can come with a reply."""
    agent = _open_agent(agent_id)
    text = text.strip()
    if kind in ("expand", "comment"):
        form = await request.form()
        ticked = [(form.get(f"line-{i}", "").strip(), form.get(f"note-{i}", "").strip())
                  for i in form.getlist("pick")]
        ticked = [(line, note) for line, note in ticked if line]
        problem = ""
        if not ticked:
            problem = "Tick at least one line first."
        elif kind == "comment" and any(not note for _, note in ticked):
            problem = "Write a comment under each ticked line, or untick it."
        if problem:
            return page(request, "_agent_live.html", problem=problem, **_agent_context(agent_id))
        text = (say_back.expand_message([line for line, _ in ticked]) if kind == "expand"
                else say_back.comment_message(ticked))
    elif kind != "reply":
        raise HTTPException(400, "Unknown kind of message.")
    paths = store.add_material(agent["project_id"], await _files(files), _links(links)) if files or links else []
    note = say_back.material_note(paths, _links(links))
    if note:
        text = (text or "I attached more material.") + note
    if not text:
        raise HTTPException(400, "Type a reply first.")
    store.add_message(agent_id, "owner", text, kind=kind)
    store.clear_draft(agent_id)
    if agent["run"] != "Running":
        store.resume_agent(agent_id)   # a reply to a paused or stopped agent starts it again
    runner.start_turn(agent_id)
    runner.tell(agent["project_id"])
    return page(request, "_agent_live.html", **_agent_context(agent_id))


@app.post("/agents/{agent_id}/suggest", response_class=HTMLResponse)
async def suggest(request: Request, agent_id: int):
    """Draft an answer to the agent's question into the send box, for the owner to check."""
    agent = _open_agent(agent_id)
    try:
        text = await runner.suggest_answer(agent_id)
    except providers.ProviderError as error:
        return HTMLResponse(f'<p class="fail">No suggestion: {error}</p>')
    return page(request, "_compose_box.html", agent=agent, draft=text, suggested=True)


@app.post("/requests/{request_id}/{decision}")
async def decide(request_id: int, decision: str, name: str = Form(""), role: str = Form(""),
                 background: str = Form(""), model: str = Form(""), effort: str = Form("")):
    """Approve, with the setup as edited, or decline an agent's request to add an agent."""
    asked = store.get_request(request_id)
    if not asked or asked["state"] != "Waiting":
        raise HTTPException(404, "There is no such request waiting.")
    asker = store.get_agent(asked["agent_id"])
    if decision == "decline":
        store.decline_request(request_id)
    elif decision == "approve":
        chosen = store.find_model(model)
        if not chosen:
            raise HTTPException(400, "Choose one of the listed models.")
        if effort and effort not in chosen.efforts:
            raise HTTPException(400, f"{chosen.name} does not offer the effort {effort}.")
        if not name.strip() or not role.strip():
            raise HTTPException(400, "Give the new agent a name and a role.")
        new_id = store.approve_request(request_id, name.strip(), role.strip(), background.strip(),
                                       model, effort or None)
        runner.start_turn(new_id)
    else:
        raise HTTPException(404, "There is no such decision.")
    runner.tell(asker["project_id"])
    return RedirectResponse(f"/agents/{asker['id']}", status_code=303)


@app.get("/projects/{project_id}/files/{path:path}")
def project_file(project_id: int, path: str):
    """A file in the project's folder, such as attached material, to open from a link."""
    found = store.material_file(project_id, path)
    if not found:
        raise HTTPException(404, "There is no such file in the project.")
    return FileResponse(found)


# ---------- settings on a level, and the agent's own

def _settings_context(level: str, level_id: int) -> dict:
    project_id = store.project_of(level, level_id) if level in store.LEVELS else None
    if not project_id or level == "agent":
        raise HTTPException(404, "There is no such level.")
    open_step = None
    if level == "step":
        open_step = level_id
    elif level == "task":
        open_step = store._level_row("task", level_id)["step_id"]
    context = _frame(project_id, level, level_id, open_step)
    above = None
    if level == "step":
        above = ("the project", context["project"])
    elif level == "task":
        step = next(s for s in context["tree"]["steps"] if s["id"] == open_step)
        above = (f"step {step['number']}", step if step.get("model") else context["project"])
    context.update(models=store.saved_models()[0], above=above, settings_of=level,
                   prices=dict((p["model_id"], p) for p in store.prices()))
    return context


@app.post("/settings/prices/refresh", response_class=HTMLResponse)
async def refresh_prices(request: Request, model: str = Form("")):
    """Read the prices again from where the provider publishes them."""
    problem = ""
    if not store.saved_models()[0]:
        try:
            store.save_models(await providers.list_models())
        except providers.ProviderError as error:
            problem = str(error)
    if not problem:
        try:
            store.save_published_prices(await providers.published_prices())
        except providers.ProviderError as error:
            problem = str(error)
    return page(request, "_prices.html", **_prices_context(problem, model))


@app.get("/settings/{level}/{level_id}", response_class=HTMLResponse)
def settings(request: Request, level: str, level_id: int, part: str = ""):
    return _framed(request, "settings.html", "settings.html", part, _settings_context(level, level_id))


def _limit(amount_text: str, unit: str) -> tuple[float | None, str]:
    if unit not in ("money", "tokens"):
        raise HTTPException(400, "A limit is in money or in tokens.")
    if not amount_text.strip():
        return None, unit
    try:
        value = float(amount_text)
    except ValueError:
        raise HTTPException(400, "Give the limit as a number.")
    if value <= 0:
        raise HTTPException(400, "Give a spend limit above zero.")
    return value, unit


def _model_and_effort(model: str, effort: str) -> tuple[str | None, str | None]:
    if not model:
        return None, None
    chosen = store.find_model(model)
    if not chosen:
        raise HTTPException(400, "Choose one of the listed models.")
    if effort and effort not in chosen.efforts:
        raise HTTPException(400, f"{chosen.name} does not offer the effort {effort}.")
    return model, effort or None


@app.post("/settings/{level}/{level_id}")
async def save_settings(level: str, level_id: int, limit_amount: str = Form(""), limit_unit: str = Form("money"),
                        model: str = Form(""), effort: str = Form(""), name: str = Form(""),
                        back: str = Form("")):
    project_id = store.project_of(level, level_id) if level in store.LEVELS else None
    if not project_id:
        raise HTTPException(404, "There is no such level.")
    value, unit = _limit(limit_amount, limit_unit)
    chosen, chosen_effort = _model_and_effort(model, effort)
    if level == "project" and (value is None or chosen is None):
        raise HTTPException(400, "A project keeps a spend limit and a model.")
    store.save_settings(level, level_id, value, unit, chosen, chosen_effort, name or None)
    runner.tell(project_id)
    return RedirectResponse(back if back.startswith("/") else f"/settings/{level}/{level_id}", status_code=303)


@app.get("/settings/fields", response_class=HTMLResponse)
def settings_fields(request: Request, model: str = "", effort: str = "", inherit: str = ""):
    """The effort box again, for the model just chosen in a Settings form."""
    chosen = store.find_model(model)
    return page(request, "_effort_box.html", chosen=chosen, effort=effort, inherit=inherit)


# ---------- settings for all projects: prices and the plan's usage

def _prices_context(problem: str = "", model: str = "") -> dict:
    """The price card shows one model at a time: the one asked for, else the
    newest project's, else the first in the list."""
    checked, checked_at = store.prices_checked()
    models = store.saved_models()[0]
    ids = [m.id for m in models]
    if model not in ids:
        model = store.last_used_model()
    if model not in ids:
        model = ids[0] if ids else ""
    return dict(models=models, chosen=store.find_model(model), price=store.prices_for(model) if model else None,
                prices_info=checked, prices_at=checked_at, prices_problem=problem,
                source=providers.CLAUDE_PRICES_URL, priced_any=bool(store.prices()))


@app.get("/settings", response_class=HTMLResponse)
def all_settings(request: Request, part: str = "", model: str = ""):
    usage, checked_at = store.saved_usage()
    context = dict(usage=usage, checked_at=checked_at, **_prices_context(model=model))
    template = {"usage": "_usage.html", "prices": "_prices.html"}.get(part, "all_settings.html")
    return page(request, template, **context)


@app.post("/settings/prices")
async def save_prices(model: str = Form(...), price_in: str = Form(...), price_out: str = Form(...)):
    """The owner's own price for one model."""
    if not store.find_model(model):
        raise HTTPException(404, "No such model in the list.")
    try:
        given_in, given_out = float(price_in), float(price_out)
    except ValueError:
        raise HTTPException(400, "Give each price as a number.")
    if given_in < 0 or given_out < 0:
        raise HTTPException(400, "A price cannot be below zero.")
    now = store.prices_for(model)
    if not now or (given_in, given_out) != (now["input_per_m"], now["output_per_m"]):
        store.set_price(model, given_in, given_out)
    return RedirectResponse(f"/settings?model={quote(model)}#prices", status_code=303)


@app.post("/settings/usage", response_class=HTMLResponse)
async def refresh_usage(request: Request):
    problem = ""
    try:
        store.save_usage(await providers.plan_usage())
    except providers.ProviderError as error:
        problem = str(error)
    usage, checked_at = store.saved_usage()
    return page(request, "_usage.html", usage=usage, checked_at=checked_at, problem=problem)


@app.post("/agents/{agent_id}/settings")
async def save_agent_settings(agent_id: int, limit_amount: str = Form(""), limit_unit: str = Form("money"),
                              model: str = Form(""), effort: str = Form("")):
    """The agent's own model, effort and limit, from its ID card. A new model
    is used from its next answer."""
    agent = store.get_agent(agent_id)
    if not agent:
        raise HTTPException(404, "There is no such agent.")
    value, unit = _limit(limit_amount, limit_unit)
    chosen, chosen_effort = _model_and_effort(model, effort)
    if not chosen:
        raise HTTPException(400, "An agent keeps a model.")
    store.save_settings("agent", agent_id, value, unit, chosen, chosen_effort)
    runner.tell(agent["project_id"])
    return RedirectResponse(f"/agents/{agent_id}", status_code=303)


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
