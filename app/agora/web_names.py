"""Name check and the glossary: names are checked as they are typed, and the rules are one click away."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from . import names, prompts
from .web import page

router = APIRouter()


@router.get("/names/check")
async def names_check(name: str = ""):
    return names.check(name)


@router.get("/glossary", response_class=HTMLResponse)
async def glossary_view(request: Request):
    rules, fixes = prompts.glossary()
    return page(request, "glossary.html", rules=rules, fixes=list(reversed(fixes)))
