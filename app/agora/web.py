"""The web part: receives every click and returns the right page."""

from urllib.parse import quote
import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, FileResponse, HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup

from . import config, councils, db, past, prompts, providers, repo, runner, say_back, steps, store, work

HERE = Path(__file__).parent
templates = Jinja2Templates(directory=HERE / "templates")
templates.env.globals["read_say_back"] = say_back.read
templates.env.globals["model_name"] = store.model_name
templates.env.globals["parse"] = prompts.parse
# The version of the look and the script: it changes whenever either file does,
# so a browser never keeps using an old copy after an update.
import hashlib as _hashlib
# A feature may bring its own look and script in static/extra/: each file is loaded on every page.
EXTRA = sorted(p.name for p in (HERE / "static" / "extra").glob("*.*") if p.suffix in (".css", ".js"))
templates.env.globals["extra_css"] = [n for n in EXTRA if n.endswith(".css")]
templates.env.globals["extra_js"] = [n for n in EXTRA if n.endswith(".js")]
templates.env.globals["version"] = _hashlib.sha1(b"".join(
    (HERE / "static" / name).read_bytes() for name in ("agora.css", "agora.js", *("extra/" + n for n in EXTRA)))).hexdigest()[:10]
templates.env.filters["from_json"] = lambda text: json.loads(text or "[]")
templates.env.filters["laid_out"] = lambda task: __import__("agora.steps", fromlist=["x"]).laid_out(task)
templates.env.globals["paths_of"] = lambda project_id: past.project_paths(project_id)
templates.env.filters["soft"] = lambda path: Markup("/<wbr>").join(str(path).split("/"))     # a long path breaks after a folder
templates.env.filters["bare"] = lambda name: str(name or "").removeprefix("Council: ")     # in a list of councils the lead-in only repeats

GREEK = "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ"


# A council member's state in the round Agora runs.
SEAT_STATES = {"Thinking": ("Thinking", "go"), "Asks you": ("Has a question", "you"), "Ready": ("Ready", "done"),
               "Spoke": ("Spoke", "done"), "Nothing to add": ("Nothing to add", "off")}


def shown(kind: str, item: dict) -> tuple[str, str]:
    """The state to show for an item, and the stamp's look: go, you, pause, stop, done, off, bad."""
    run = item.get("run") or item.get("state")
    if kind == "project":
        if item["state"] == "Paused" and item.get("paused_reason") == "limit reached":
            return "Limit reached", "pause"
        return item["state"], {"Running": "go", "Paused": "pause", "Stopped": "stop"}.get(item["state"], "done")
    if kind == "task" and item["state"] == "Done":
        return "Done", "done"                       # a finished task stays finished
    if kind == "council":
        if item.get("run") == "Stopped":
            return "Stopped", "stop"
        if item.get("run") == "Paused":
            return "Paused", "pause"
        return {"Setup": ("Setup", "off"), "Ended": ("Ended", "done")}.get(item["state"], ("Running", "go"))
    if kind == "subtask":
        return item["state"], {"Accepted": "done", "Finished": "you", "Saying back": "you",
                               "Working": "go", "Rejected": "stop"}.get(item["state"], "off")
    if kind == "step" and item["state"] == "Finished":
        return "Finished", "done"
    if run == "Stopped":
        return "Stopped", "stop"
    if kind == "agent":
        if run == "Paused":
            if item.get("held") or item.get("paused_reason") == "limit reached":
                return "Limit reached", "pause"
            return ("Pausing" if item["state"] == "Thinking" else "Paused"), "pause"
        if item.get("mode") == "member" and item["state"] in SEAT_STATES:
            return SEAT_STATES[item["state"]]
        return {"Thinking": ("Running", "go"), "Asks you": ("Asks you", "you"), "Queued": ("Queued", "off"),
                "Failed": ("Failed", "bad"), "Done": ("Done", "done"), "Waits": ("Waits for handover", "off"),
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


@app.exception_handler(HTTPException)
async def problem(request: Request, error: HTTPException):
    """A refusal is told in plain words on a page, not as raw data, unless a part of a page asked."""
    if request.headers.get("hx-request") or "text/html" not in request.headers.get("accept", ""):
        return HTMLResponse(str(error.detail), status_code=error.status_code)
    return templates.TemplateResponse(request, "problem.html", {"detail": error.detail, "provider": config.provider_name(),
                                                                "back": request.headers.get("referer") or "/"},
                                      status_code=error.status_code)


@app.middleware("http")
async def in_place(request: Request, call_next):
    """A click answered in place: the page's own script asks with this header,
    and is told where the action leads instead of being sent there, so it can
    update the part of the page that changed without loading the whole page."""
    response = await call_next(request)
    if request.headers.get("x-agora-in-place") and response.status_code in (302, 303, 307):
        return JSONResponse({"go": response.headers.get("location", "/")})
    return response


@app.middleware("http")
async def device_check(request: Request, call_next):
    """Another device opens Agora only after typing the code once. Checked on
    every request, so no data reaches a device that has not."""
    from . import devices
    path = request.url.path
    if path.startswith("/static/") or path == "/device" or \
            devices.allowed(request.client.host if request.client else None, request.cookies.get(devices.COOKIE)):
        return await call_next(request)
    if request.method == "GET" and not path.endswith("/events"):
        return RedirectResponse("/device", status_code=303)
    return HTMLResponse("Type the device code first.", status_code=403)


def inside(back: str, otherwise: str = "/") -> str:
    """Where a form asks to go back to, if that is a page of Agora itself."""
    return back if back.startswith("/") and not back.startswith(("//", "/\\")) else otherwise


def page(request: Request, name: str, **context) -> HTMLResponse:
    context["provider"] = config.provider_name()
    return templates.TemplateResponse(request, name, context)


# ---------- all projects

@app.get("/", response_class=HTMLResponse)
def all_projects(request: Request, part: str = ""):
    projects = [store.project_tree(p["id"]) for p in store.list_projects()]
    return page(request, "_projects_list.html" if part == "list" else "all_projects.html",
                projects=projects, deleted_count=len(past.deleted(kind="project")), clip=past.clipboard())


@app.get("/projects/new", response_class=HTMLResponse)
def new_project(request: Request, imported: str = "", address: str = ""):
    return page(request, "new_project.html", imported=imported, address=address, **_model_fields())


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
        store.save_models(await providers.list_all_models())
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
                         name: str = Form(""), links: str = Form(""), imported: str = Form(""),
                         address: str = Form(""), files: list[UploadFile] = File(default=[])):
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
    if imported:
        try:
            repo.bring_in(made["project_id"], imported, address)
        except ValueError as error:
            raise HTTPException(400, str(error))
    runner.start_turn(made["agent_id"])
    return RedirectResponse(f"/projects/{made['project_id']}/steps/1", status_code=303)


# ---------- the frame: tree on the left, top bar with the path and Pause and Stop

def _frame(project_id: int, level: str, level_id: int, open_step: int | None) -> dict:
    store.herald_of(project_id)                 # a project from before the Herald gets its own here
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
    elif level in ("task", "council"):
        step = steps[open_step]
        up = f"/projects/{project_id}/steps/{step['number']}"
        path += [(tree["name"], f"/projects/{project_id}"), (f"Step {step['number']}", up)]
        if level == "task":
            item = next(t for t in step["tasks"] if t["id"] == level_id)
            path.append((item["name"], None))
        else:
            task = next(t for t in step["tasks"] for c in t["councils"] if c["id"] == level_id)
            item = next(c for c in task["councils"] if c["id"] == level_id)
            path += [(task["name"], f"/tasks/{task['id']}"), (item["name"], None)]
            up = f"/tasks/{task['id']}"
    elif tree.get("herald") and tree["herald"]["id"] == level_id:       # the Herald sits in the project, not in a step
        item, up, open_step = tree["herald"], f"/projects/{project_id}", None
        path += [(tree["name"], up), ("Herald", None)]
    else:
        step = steps[open_step]
        task = next(t for t in step["tasks"] for a in t["agents"] if a["id"] == level_id)
        item = next(a for a in task["agents"] if a["id"] == level_id)
        up = f"/tasks/{task['id']}"
        path += [(tree["name"], f"/projects/{project_id}"), (f"Step {step['number']}", f"/projects/{project_id}/steps/{step['number']}"),
                 (task["name"], up)]
        if item.get("council_id"):
            council = next(c for c in task["councils"] if c["id"] == item["council_id"])
            path.append((council["name"], f"/councils/{council['id']}"))
        path.append((item["name"], None))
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
    return RedirectResponse(inside(back), status_code=303)


# ---------- a project

@app.get("/projects/{project_id}", response_class=HTMLResponse)
def project(request: Request, project_id: int, part: str = ""):
    context = _frame(project_id, "project", project_id, None)
    context.update(files=repo.files_of(project_id), counts=_past_counts(project_id), clip=past.clipboard())
    return _framed(request, "project.html", "_project_live.html", part, context)


# ---------- a step

def _step_context(project_id: int, number: int) -> dict:
    step = store.get_step(project_id, number)
    if not step:
        raise HTTPException(404, "There is no such step.")
    context = _frame(project_id, "step", step["id"], step["id"])
    item = context["item"]
    agent = next((a for t in item["tasks"] if t.get("kind") == "understand" for a in t["agents"]
                  if a["mode"] == "understand"), None)
    planner = next((a for t in item["tasks"] if t.get("kind") == "plan" for a in t["agents"]), None)
    context.update(step=item, agent=agent, row=step, planner=planner,
                   councils=[councils.get(c["id"]) for c in item["councils"]],
                   tasks={t["id"]: work.task(t["id"]) for t in item["tasks"]},
                   has_say_back=bool(agent) and store.latest_say_back(agent["id"]) is not None,
                   plan=steps.plan_of(step), proposed=steps.proposed_of(step),
                   ready=steps.ready_to_finish(step), options=steps.options_of(step),
                   clip=past.clipboard(), files=repo.files_of(project_id, "step", step["id"]),
                   counts=_past_counts(project_id), problem=store.setting(f"problem-{project_id}", ""))
    return context


def _past_counts(project_id: int) -> dict:
    return {"history": len(past.history(project_id)), "deleted": len(past.deleted(project_id))}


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

def talk_open(agent: dict) -> bool:
    """Whether the owner can still write to the agent: not once Understanding
    is confirmed (for its agents) or the step is finished."""
    return agent["step_state"] != "Finished" and not (agent["mode"] == "understand" and agent["step_state"] == "Confirmed")


def _agent_context(agent_id: int) -> dict:
    found = store.get_agent(agent_id)
    if not found:
        raise HTTPException(404, "There is no such agent.")
    context = _frame(found["project_id"], "agent", agent_id, found["step_id"])
    held = next(((lvl, lid) for lvl, lid in store.chain(agent_id)
                 if (store._level_row(lvl, lid) or {}).get("paused_reason") == "limit reached"), None)
    council = councils.get(found["council_id"]) if found["council_id"] else None
    sub = work.subtask(found["subtask_id"]) if found["subtask_id"] and found["mode"] == "work" else None
    mine = {c["id"] for c in council["conversations"] if agent_id in c["members"]} if council else set()
    context.update(agent=found, messages=store.messages(agent_id), costs=store.costs(agent_id=agent_id), talk_open=talk_open(found),
                   held=(held, store.level_name(*held)) if held else None,
                   requests=store.requests_for(agent_id), models=store.saved_models()[0],
                   member_asks=[q for q in council["questions"] if q["agent_id"] == agent_id] if council else [],
                   council=council, prices=dict((p["model_id"], p) for p in store.prices()),
                   council_talk=[t for t in councils.talk(council["id"]) if t["conversation_id"] in mine] if council else [],
                   start_work=sub["id"] if sub and sub["state"] == "Saying back" and found["state"] == "Asks you" else None,
                   paths=past.conversation_paths(agent_id), at_once=runner.at_once(), live=runner._live.get(agent_id) or {},
                   prompt=found["prompt"] or (prompts.PROMPTS["member"] if found["mode"] == "member" else runner.default_prompt(found)),
                   sent=councils.full_prompt(council, found) if council and found["mode"] == "member" else None,
                   given=store.material(found["project_id"]),
                   made=[m for m in store.messages(agent_id) if m["sender"] == "agent" and
                         ("report" in prompts.parse(m["text"]) or any(i["kind"] == "wrote" for i in m["looked_up"]))],
                   changed=repo.files_of(found["project_id"], "agent", agent_id))
    return context


@app.get("/agents/{agent_id}", response_class=HTMLResponse)
def agent(request: Request, agent_id: int, part: str = "", view: str = "", h: int = 0):
    found = store.get_agent(agent_id)
    if found and found["mode"] in ("member", "moderator") and not part:     # a council's member is looked at in its council
        return RedirectResponse(f"/councils/{found['council_id']}?view=members&seat={agent_id}", status_code=303)
    context = _agent_context(agent_id)
    context.update(view=view, full=_full_prompt(context["agent"], context["messages"]))
    if context["agent"]["mode"] == "herald":         # its page is its handovers, one open at a time
        from . import web_herald
        context.update(web_herald.context(context["agent"], h))
        if part in ("hlist", "hone"):
            return page(request, "_herald_list.html" if part == "hlist" else "_herald_one.html", **context)
        return _framed(request, "agent.html", "_herald_live.html", part, context)
    return _framed(request, "agent.html", "_agent_live.html", part, context)


def _full_prompt(agent: dict, messages: list[dict]) -> dict | None:
    """The parts of the agent's full prompt, as the Full prompt tab shows them. A
    council's member has its own, in its council."""
    if agent["mode"] in ("member", "moderator"):
        return None
    from . import context as full
    usual = runner._tools(dict(agent, tools=None))
    return {"instructions": runner._instructions(agent), "own_prompt": bool(agent.get("prompt")),
            "permissions": full.permissions(full.tools_of(agent, usual)), "own_tools": agent.get("tools") is not None,
            "messages": full.messages_text(agent, messages), "edited": bool(agent.get("context"))}


@app.post("/agents/{agent_id}/full-prompt")
async def save_full_prompt(agent_id: int, prompt: str = Form(""), perm: list[str] = Form(default=[]),
                           messages: str = Form(""), shown: str = Form(""), reset: str = Form("")):
    """The owner's edit of an agent's full prompt. It is used from the agent's
    next turn; nothing already sent changes."""
    from . import context as full, sessions
    agent = store.get_agent(agent_id)
    if not agent or agent["mode"] in ("member", "moderator"):
        raise HTTPException(404, "There is no such agent.")
    norm = lambda t: str(t or "").replace("\r\n", "\n").strip()
    if reset:
        own_prompt, tools, edited = None, None, None
    else:
        own_prompt = norm(prompt) if norm(prompt) and norm(prompt) != norm(runner.default_prompt(agent)) else None
        usual = full.usual_tools(runner._tools(dict(agent, tools=None)))
        same = {p["key"] for p in full.permissions(usual) if p["on"]} == set(perm)
        tools = None if same else full.tools_from(perm)     # the usual permissions are not kept as the owner's own
        edited = agent.get("context")
        if norm(messages) != norm(shown):                  # the messages were changed: a fresh start from this text
            edited = norm(messages)
    history = store.messages(agent_id)
    upto = (agent.get("context_upto") if edited == agent.get("context") else None) or (history[-1]["id"] if history else 0)
    from .db import connect
    with connect() as con:
        con.execute("update agents set prompt = ? where id = ?", (own_prompt, agent_id))
    store.set_full_prompt(agent_id, tools, edited, upto)
    if edited != agent.get("context"):
        sessions.drop(agent_id)                            # its next turn starts from the edited text
    runner.tell(agent["project_id"])
    return RedirectResponse(f"/agents/{agent_id}?view=prompt", status_code=303)


def _open_agent(agent_id: int) -> dict:
    agent = store.get_agent(agent_id)
    if not agent:
        raise HTTPException(404, "There is no such agent.")
    if not talk_open(agent):
        raise HTTPException(409, "This conversation is closed: the understanding is confirmed or the step finished.")
    return agent


@app.post("/agents/{agent_id}/messages", response_class=HTMLResponse)
async def reply(request: Request, agent_id: int, text: str = Form(""), kind: str = Form("reply"),
                links: str = Form(""), as_member: str = Form(""), ask_diagram: str = Form(""),
                files: list[UploadFile] = File(default=[])):
    """A message to the agent: a reply, with comments on ticked lines of its
    say-back (one comment each) if any are ticked, or a request to expand the
    ticked lines. Material can come with a reply."""
    agent = _open_agent(agent_id)
    text = text.strip()
    if ask_diagram.strip():                    # a diagram is asked for in the conversation, so the agent draws it and sees it
        text = f"Draw a diagram: {ask_diagram.strip()}" + (f"\n\n{text}" if text else "")
    form = await request.form()
    notes = form.getlist("note")
    ticked = [(line.strip(), (notes[i] if i < len(notes) else "").strip())
              for i, line in enumerate(form.getlist("line")) if line.strip()]
    if kind == "expand":
        if not ticked:
            raise HTTPException(400, "Tick at least one line first.")
        text = say_back.expand_message([line for line, _ in ticked])
    elif kind in ("reply", "comment") and ticked:
        if any(not note for _, note in ticked):
            raise HTTPException(400, "Write a comment under each ticked line, or remove it.")
        text = (text + "\n\n" if text else "") + say_back.comment_message(ticked)
        kind = "comment"
    elif kind not in ("reply", "comment"):
        raise HTTPException(400, "Unknown kind of message.")
    paths = store.add_material(agent["project_id"], await _files(files), _links(links)) if files or links else []
    note = say_back.material_note(paths, _links(links))
    if note:
        text = (text or "I attached more material.") + note
    if not text:
        raise HTTPException(400, "Type a reply first.")
    if as_member:
        member = store.get_agent(int(as_member))
        if not member or not agent["council_id"] or member["council_id"] != agent["council_id"]:
            raise HTTPException(400, "Write as yourself or as a member of the same council.")
        text = f"(Written by the person, as {member['name']})\n{text}"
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
    if not asker:
        raise HTTPException(404, "The agent that asked is no longer there.")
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
    elif level == "council":
        open_step = store._level_row("task", store._level_row("council", level_id)["task_id"])["step_id"]
    context = _frame(project_id, level, level_id, open_step)
    above = None
    if level == "step":
        above = ("the project", context["project"])
    elif level in ("task", "council"):
        step = next(s for s in context["tree"]["steps"] if s["id"] == open_step)
        above = (f"step {step['number']}", step if step.get("model") else context["project"])
    context.update(models=store.saved_models()[0], above=above, settings_of=level,
                   prices=dict((p["model_id"], p) for p in store.prices()))
    if level == "project":                      # what council members can do here
        from . import context as full
        tools, source = councils.tools_of({"project_id": project_id, "member_tools": None}, {"tools": None})
        context.update(member_perms=full.permissions(tools), member_perms_from=source)
    return context


@app.post("/settings/prices/refresh", response_class=HTMLResponse)
async def refresh_prices(request: Request, model: str = Form("")):
    """Read the prices again from where the provider publishes them."""
    problem = ""
    if not store.saved_models()[0]:
        try:
            store.save_models(await providers.list_all_models())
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
    return RedirectResponse(inside(back, f"/settings/{level}/{level_id}"), status_code=303)


@app.post("/settings/project/{project_id}/member-tools")
async def save_member_tools(project_id: int, request: Request):
    """What council members can do in this project, unless a council or a member says otherwise."""
    if not store.get_project(project_id):
        raise HTTPException(404, "There is no such project.")
    form = await request.form()
    councils.set_tools("project", project_id, None if form.get("reset") else form.getlist("perm"))
    runner.tell(project_id)
    return RedirectResponse(f"/settings/project/{project_id}#perms", status_code=303)


@app.get("/settings/fields", response_class=HTMLResponse)
def settings_fields(request: Request, model: str = "", effort: str = "", inherit: str = "", eid: str = ""):
    """The effort box again, for the model just chosen in a Settings form.
    eid: the box's own id, where a page holds more than one."""
    chosen = store.find_model(model)
    return page(request, "_effort_box.html", chosen=chosen, effort=effort, inherit=inherit,
                eid=eid if eid.replace("-", "").isalnum() else "")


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
    from . import devices, keys
    usage, checked_at = store.saved_usage()
    local = (request.client.host if request.client else "") in devices.LOCAL
    context = dict(usage=usage, checked_at=checked_at, at_once=runner.at_once(),
                   rounds=store.setting("council_rounds", config.COUNCIL_ROUNDS), providers=keys.status(),
                   device_code=devices.code() if local else None, devices=devices.listed(),
                   **_prices_context(model=model))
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
    if agent["mode"] in ("member", "moderator"):
        return RedirectResponse(f"/councils/{agent['council_id']}?view=members&seat={agent_id}&tab=model", status_code=303)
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


from . import web_councils, web_more, web_past, web_repo, web_work  # noqa: E402  the other screens

for _screens in (web_work, web_councils, web_past, web_repo, web_more):
    app.include_router(_screens.router)

# A feature's own screens live in their own web_*.py and are found here, so adding one touches no other file.
import importlib as _importlib  # noqa: E402
import pkgutil as _pkgutil  # noqa: E402
import sys as _sys  # noqa: E402
for _info in sorted(_pkgutil.iter_modules([str(HERE)]), key=lambda i: i.name):
    if _info.name.startswith("web_") and _info.name not in ("web_councils", "web_more", "web_past", "web_repo", "web_work"):
        _name = f"{__package__}.{_info.name}"           # loaded again when this module is, so it uses this one's pages
        app.include_router((_importlib.reload(_sys.modules[_name]) if _name in _sys.modules else _importlib.import_module(_name)).router)
