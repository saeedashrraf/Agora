"""The Herald's screens: its handovers, and the Handover card on a step, a task and a subtask."""

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

from . import herald, runner, store
from .db import connect
from .web import templates


def item_url(handover: dict) -> str:
    """The page of the item a handover belongs to."""
    with connect() as con:
        if handover["level"] == "step":
            row = con.execute("select number from steps where id = ?", (handover["level_id"],)).fetchone()
            return f"/projects/{handover['project_id']}/steps/{row[0]}" if row else f"/projects/{handover['project_id']}"
        if handover["level"] == "task":
            return f"/tasks/{handover['level_id']}"
        row = con.execute("select task_id from subtasks where id = ?", (handover["level_id"],)).fetchone()
    return f"/tasks/{row[0]}" if row else f"/projects/{handover['project_id']}"


def view(handover: dict | None) -> dict | None:
    """A handover with what its card shows: where its item is, and its Herald."""
    if not handover:
        return None
    return dict(handover, url=item_url(handover), herald=store.herald_of(handover["project_id"]),
                look={"Approved": "done", "Draft": "you", "Asks you": "you", "Failed": "bad"}.get(handover["state"], "go"),
                label="Writing" if handover["state"] == "Queued" else handover["state"])


templates.env.globals["handover_of"] = lambda level, level_id: view(herald.of(level, level_id))
router = APIRouter()


def context(agent: dict, chosen: int = 0) -> dict:
    """What the Herald's page shows: every handover, and the one that is open."""
    found = [view(h) for h in herald.all_of(agent["project_id"])]
    said = {}
    for m in store.messages(agent["id"]):
        if m.get("handover_id"):
            said.setdefault(m["handover_id"], []).append(m)
    open_one = next((h for h in found if h["id"] == chosen), None) or \
        next((h for h in found if h["state"] in ("Asks you", "Draft")), None) or (found[-1] if found else None)
    return {"handovers": found, "one": open_one, "said": said.get(open_one["id"], []) if open_one else []}


def _found(handover_id: int) -> dict:
    handover = herald.get(handover_id)
    if not handover:
        raise HTTPException(404, "There is no such handover.")
    return handover


def _back(handover: dict, back: str) -> RedirectResponse:
    runner.tell(handover["project_id"])
    here = f"/agents/{store.herald_of(handover['project_id'])}?h={handover['id']}"
    return RedirectResponse(item_url(handover) if back == "item" else here, status_code=303)


@router.post("/handovers/{handover_id}/approve")
async def approve(handover_id: int, request: Request, back: str = Form("")):
    """Approve the handover, as it is or as edited; the item then starts."""
    handover = _found(handover_id)
    form = await request.form()
    brief = form.get("brief")
    files = form.get("files")
    try:
        herald.approve(handover_id, brief if brief is not None else None,
                       str(files).splitlines() if files is not None else None)
    except ValueError as error:
        raise HTTPException(409, str(error))
    runner.release(handover["project_id"])
    return _back(handover, back)


@router.post("/handovers/{handover_id}/answer")
async def answer(handover_id: int, chosen: list[str] = Form(default=[]), back: str = Form("")):
    """The earlier work the owner chose; the Herald then writes the handover."""
    handover = _found(handover_id)
    if handover["state"] != "Asks you":
        raise HTTPException(409, "The Herald is not asking about this one.")
    herald.answer(handover_id, chosen)
    runner.herald_next(handover["project_id"])
    return _back(handover, back)


@router.post("/handovers/{handover_id}/again")
async def again(handover_id: int, note: str = Form(""), back: str = Form("")):
    """Ask the Herald to write this handover once more."""
    handover = _found(handover_id)
    if handover["state"] in ("Queued", "Writing"):
        raise HTTPException(409, "The Herald is already writing it.")
    herald.again(handover_id, note)
    runner.herald_next(handover["project_id"])
    return _back(handover, back)
