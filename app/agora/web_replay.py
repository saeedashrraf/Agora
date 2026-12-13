"""Replay: a council's discussion round by round."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

from . import councils, replay
from .web import _frame, page

router = APIRouter()


@router.get("/councils/{council_id}/replay", response_class=HTMLResponse)
async def replay_view(request: Request, council_id: int):
    found = councils.get(council_id)
    if not found:
        raise HTTPException(404, "There is no such council.")
    context = _frame(found["project_id"], "council", council_id, found["step_id"])
    context.update(replay.build(council_id))
    return page(request, "replay.html", **context)
