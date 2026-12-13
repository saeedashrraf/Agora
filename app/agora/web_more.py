"""Visuals, the device code for a phone, model providers and their keys, and
settings for all projects (slices 11 to 13)."""

from urllib.parse import quote

from fastapi import Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from . import councils, devices, keys, past, providers, runner, store, visuals
from fastapi import APIRouter

from .web import _frame, page

router = APIRouter()


def _level(level: str, level_id: int) -> tuple[int, int | None]:
    if level not in ("project", "step", "task", "council", "agent") or not store._level_row(level, level_id):
        raise HTTPException(404, "There is no such level.")
    project_id = store.project_of(level, level_id)
    open_step = None
    if level == "step":
        open_step = level_id
    elif level in ("task", "council"):
        task_id = level_id if level == "task" else store._level_row("council", level_id)["task_id"]
        open_step = store._level_row("task", task_id)["step_id"]
    elif level == "agent":
        open_step = store.get_agent(level_id)["step_id"]
    return project_id, open_step


@router.get("/visuals/{level}/{level_id}", response_class=HTMLResponse)
async def visuals_view(request: Request, level: str, level_id: int):
    project_id, open_step = _level(level, level_id)
    context = _frame(project_id, level, level_id, open_step)
    context.update(kind=level, kind_id=level_id, made=visuals.stored(level, level_id),
                   suggested=store.setting(f"suggested-{level}-{level_id}", []),
                   understanding=visuals.from_understanding(project_id) if level == "project" else [],
                   task_map=visuals.task_map(level_id) if level == "task" else None,
                   timeline=visuals.timeline(level_id) if level == "council" else None,
                   council=councils.get(level_id) if level == "council" else None,
                   convo=visuals.conversation_tree(level_id) if level == "agent" else None)
    return page(request, "visuals.html", **context)


@router.post("/visuals/{level}/{level_id}/{action}")
async def visuals_action(level: str, level_id: int, action: str, text: str = Form(""), title: str = Form(""),
                         reason: str = Form(""), diagram: str = Form(""), back: str = Form("")):
    """Suggest diagrams, make one (as suggested or edited first), or ask for your own. Asked from a
    conversation, it goes back there, where the diagram is drawn among the messages."""
    from .web import inside
    project_id, _ = _level(level, level_id)
    back = RedirectResponse(inside(back, f"/visuals/{level}/{level_id}"), status_code=303)
    try:
        if action == "suggest":
            answer = await runner.call(project_id, "visuals", visuals.about(level, level_id))
            store.set_setting(f"suggested-{level}-{level_id}", visuals.suggestions(answer))
        elif action == "make":
            if not diagram.strip():
                raise HTTPException(400, "The diagram is empty.")
            visuals.save(level, level_id, title, "Agora", reason, diagram)
        elif action == "ask":
            if not text.strip():
                raise HTTPException(400, "Say what the diagram should show.")
            answer = await runner.call(project_id, "visuals", f"Draw one diagram: {text}\n\n" + visuals.about(level, level_id))
            for d in visuals.suggestions(answer)[:1]:
                visuals.save(level, level_id, d.get("title") or text, "You asked", text, d["diagram"])
        else:
            raise HTTPException(404, "There is no such action.")
    except providers.ProviderError as error:
        return RedirectResponse(f"/visuals/{level}/{level_id}?problem={quote(str(error))}", status_code=303)
    return back


# ---------- settings for all projects: agents at once, providers, the device code

@router.post("/settings/at-once")
async def agents_at_once(count: int = Form(...)):
    if not 1 <= count <= 50:
        raise HTTPException(400, "Between 1 and 50 agents at once.")
    store.set_setting("agents_at_once", count)
    return RedirectResponse("/settings#at-once", status_code=303)


@router.post("/settings/rounds")
async def council_rounds(count: int = Form(...)):
    if not 1 <= count <= 100:
        raise HTTPException(400, "Between 1 and 100 rounds.")
    store.set_setting("council_rounds", count)
    return RedirectResponse("/settings#at-once", status_code=303)


@router.post("/settings/providers/{provider}/{action}")
async def provider_key(provider: str, action: str, key: str = Form("")):
    """Connect a provider with its key, change the key, or remove it."""
    if provider not in keys.PROVIDERS:
        raise HTTPException(404, "There is no such provider.")
    if action == "save":
        if len(key.strip()) < 8:
            raise HTTPException(400, "Paste the whole key.")
        keys.save(provider, key.strip())
    elif action == "remove":
        keys.remove(provider)
    else:
        raise HTTPException(404, "There is no such action.")
    return RedirectResponse("/settings#providers", status_code=303)


@router.post("/devices/{action}")
async def device_action(action: str, token: str = Form("")):
    if action == "new-code":
        devices.new_code()
    elif action == "forget":
        devices.forget(token)
    else:
        raise HTTPException(404, "There is no such action.")
    return RedirectResponse("/settings#devices", status_code=303)


@router.get("/device", response_class=HTMLResponse)
async def device_form(request: Request, problem: str = ""):
    return page(request, "device.html", problem=problem)


@router.post("/device")
async def device_code(code: str = Form(...), name: str = Form("Phone")):
    token = devices.pair(code, name)
    if not token:
        return RedirectResponse("/device?problem=That code is not right. Look at Settings on your computer.", status_code=303)
    reply = RedirectResponse("/", status_code=303)
    reply.set_cookie(devices.COOKIE, token, max_age=10 * 365 * 24 * 3600, httponly=True, samesite="lax")
    return reply
