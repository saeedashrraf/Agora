"""Brief: the project on one page, and a button to save it to the repo now."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from . import brief, store
from .web import _frame, page

router = APIRouter()


@router.get("/projects/{project_id}/brief", response_class=HTMLResponse)
async def brief_view(request: Request, project_id: int):
    if not store.get_project(project_id):
        raise HTTPException(404, "There is no such project.")
    context = _frame(project_id, "project", project_id, None)
    context.update(brief=brief.build(project_id))
    return page(request, "brief.html", **context)


@router.post("/projects/{project_id}/brief/save")
async def brief_save(project_id: int):
    if not store.get_project(project_id):
        raise HTTPException(404, "There is no such project.")
    brief.save(project_id)
    return RedirectResponse(f"/projects/{project_id}/brief?saved=1", status_code=303)
