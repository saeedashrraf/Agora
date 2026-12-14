"""The project foundation's screens: its page, and its card on the Understanding step."""

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from . import foundation, runner, store
from .web import _frame, page, templates

templates.env.globals["foundation_of"] = foundation.get
router = APIRouter()


def _project(project_id: int) -> dict:
    project = store.get_project(project_id)
    if not project:
        raise HTTPException(404, "There is no such project.")
    return project


def _back(project_id: int) -> RedirectResponse:
    runner.tell(project_id)
    return RedirectResponse(f"/projects/{project_id}/foundation", status_code=303)


@router.get("/projects/{project_id}/foundation", response_class=HTMLResponse)
def show(request: Request, project_id: int):
    _project(project_id)
    step = store.get_step(project_id, 1)
    context = _frame(project_id, "step", step["id"], step["id"])
    context.update(found=foundation.get(project_id), step=step)
    return page(request, "foundation.html", **context)


@router.post("/projects/{project_id}/foundation/part")
async def save_part(project_id: int, part: str = Form(...), text: str = Form("")):
    """The owner's own text for one part."""
    _project(project_id)
    try:
        foundation.set_part(project_id, part, text)
    except ValueError as error:
        raise HTTPException(400, str(error))
    return _back(project_id)


@router.post("/projects/{project_id}/foundation/ask")
async def ask(project_id: int, thoughts: str = Form("")):
    """Agora drafts the foundation, or drafts it again with the owner's thoughts."""
    _project(project_id)
    listener = store.planner_of(store.get_step(project_id, 1)["id"])
    if not await runner.draft_foundation(project_id, listener, thoughts):
        raise HTTPException(409, "Agora could not draft it this time. Try again.")
    return _back(project_id)


@router.post("/foundation-changes/{change_id}")
async def decide(change_id: int, decision: str = Form("approve")):
    """Approve or decline a change an agent proposed to the foundation."""
    try:
        project_id = foundation.decide(change_id, decision == "approve")
    except ValueError as error:
        raise HTTPException(404, str(error))
    return _back(project_id)
