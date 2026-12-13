"""Find: Ctrl+K or / opens a box that finds any item by its name, and anything said, across all projects."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from . import find
from .web import page, templates

router = APIRouter()
templates.env.filters["found"] = find.marked


@router.get("/find", response_class=HTMLResponse)
async def find_view(request: Request, q: str = "", part: str = ""):
    context = dict(q=q, ws=find.words(q), names=find.names(q), said=find.said(q))
    if part:
        return templates.TemplateResponse(request, "_find_results.html", context)
    return page(request, "find.html", **context)
