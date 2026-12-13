"""Ask: a box to ask about the project, and every answer with its numbered sources."""

import re
from urllib.parse import quote

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from markupsafe import Markup, escape

from . import ask, providers, store
from .web import _frame, page, templates

router = APIRouter()


def cites(text: str, ask_id: int) -> Markup:
    """An answer as plain lines, each [n] a link to its source below."""
    html = str(escape(text or "")).replace("\n", "<br>")
    return Markup(re.sub(r"\[(\d+)\]", lambda m: f'<a class="cite" href="#a{ask_id}s{m.group(1)}">{m.group(1)}</a>', html))


templates.env.filters["cites"] = cites


@router.get("/projects/{project_id}/ask", response_class=HTMLResponse)
async def ask_view(request: Request, project_id: int):
    if not store.get_project(project_id):
        raise HTTPException(404, "There is no such project.")
    context = _frame(project_id, "project", project_id, None)
    context.update(asked=ask.asked(project_id), problem=request.query_params.get("problem"))
    return page(request, "ask.html", **context)


@router.post("/projects/{project_id}/ask")
async def ask_post(project_id: int, question: str = Form("")):
    if not store.get_project(project_id):
        raise HTTPException(404, "There is no such project.")
    if not question.strip():
        raise HTTPException(400, "Write a question.")
    try:
        made = await ask.ask(project_id, question)
    except providers.ProviderError as error:
        return RedirectResponse(f"/projects/{project_id}/ask?problem={quote(str(error))}", status_code=303)
    return RedirectResponse(f"/projects/{project_id}/ask#a{made}", status_code=303)
