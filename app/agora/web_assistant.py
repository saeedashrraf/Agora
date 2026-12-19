"""The Assistant's box, opened from a button on every page."""

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from . import assistant, config, providers, store
from .web import page

router = APIRouter()


def _panel(request: Request, tab: str = "chat", problem: str = "", pct: int | None = None) -> HTMLResponse:
    plan = assistant.compact_plan(assistant.compact_plan(0)["suggest"] if pct is None else pct) if tab == "compact" else None
    return page(request, "_assistant_panel.html", tab=tab, said=assistant.messages(), state=assistant.state,
                problem=problem or assistant.state["problem"], chosen=assistant.choice(), memory=assistant.memory(),
                spent=assistant.spent(), unpushed=assistant.unpushed(), is_repo=assistant.is_repo(),
                memory_file=str(assistant.memory_path()), provider=config.provider_name(),
                context=assistant.context(), plan=plan)


@router.get("/assistant", response_class=HTMLResponse)
def panel(request: Request, tab: str = "chat", pct: int | None = None):
    return _panel(request, tab, pct=pct)


@router.post("/assistant/say", response_class=HTMLResponse)
async def say(request: Request, text: str = Form(""), page_url: str = Form("")):
    if not text.strip():
        return _panel(request, problem="Write what to change first.")
    try:
        assistant.say(text, page_url)
    except ValueError as error:
        return _panel(request, problem=str(error))
    return _panel(request)


@router.post("/assistant/undo/{message_id}", response_class=HTMLResponse)
async def undo(request: Request, message_id: int):
    try:
        assistant.undo(message_id)
    except ValueError as error:
        return _panel(request, problem=str(error))
    return _panel(request)


@router.post("/assistant/keep", response_class=HTMLResponse)
async def keep(request: Request):
    try:
        assistant.keep()
    except ValueError as error:
        return _panel(request, problem=str(error))
    return _panel(request)


@router.post("/assistant/model", response_class=HTMLResponse)
async def model(request: Request, model: str = Form(""), effort: str = Form("medium")):
    if model:
        store.set_setting("assistant-model", model)
    store.set_setting("assistant-effort", effort)
    store.set_setting("assistant-session", None)           # another model starts from the record
    return _panel(request, "memory")


@router.post("/assistant/memory", response_class=HTMLResponse)
async def memory(request: Request, text: str = Form("")):
    assistant.set_memory(text)
    return _panel(request, "memory")


@router.post("/assistant/reset", response_class=HTMLResponse)
async def reset(request: Request):
    if assistant.state["thinking"]:
        return _panel(request, "memory", "Wait until the Assistant has answered.")
    assistant.reset()
    return _panel(request, "memory")


@router.post("/assistant/compact", response_class=HTMLResponse)
async def compact(request: Request, pct: int = Form(0)):
    try:
        await assistant.compact(pct)
    except (ValueError, providers.ProviderError) as error:
        return _panel(request, "compact", str(error), pct)
    return _panel(request)


@router.post("/assistant/restart", response_class=HTMLResponse)
async def restart(request: Request):
    assistant.restart_now()
    return _panel(request)
