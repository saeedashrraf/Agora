"""Prompt rules: how Agora writes to agents, and how long each of its own prompts is."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from . import prompts, say_back
from .web import page

router = APIRouter()

# Agora's own prompts, by the name the person knows them by.
NAMES = {"plan": "Plan", "options": "Next step options", "work": "Work", "check": "Second check",
         "ways": "Ways of joining", "join": "Join", "whole": "Check the whole", "member": "Member",
         "moderator": "Summarizer", "outcome": "Result", "setup": "Council setup", "shared": "Shared prompt",
         "rules": "Way from a description", "seat": "Member instructions", "visuals": "Diagrams"}


def measured() -> list[dict]:
    """Each of Agora's own prompts with its words against the Instructions budget."""
    budget = prompts.prompting()["budgets"]["Instructions"]
    out = [{"name": NAMES.get(mode, mode.capitalize()), "words": prompts.words(prompts.system(mode).split("\n", 1)[1])}
           for mode in prompts.PROMPTS]
    out.append({"name": "Say-back", "words": prompts.words(say_back.system_prompt([]))})
    for row in out:
        row["over"] = row["words"] > budget
    return sorted(out, key=lambda r: -r["words"])


@router.get("/prompting", response_class=HTMLResponse)
async def prompting_view(request: Request):
    return page(request, "prompting.html", rules=prompts.prompting(), measured=measured(),
                budget=prompts.prompting()["budgets"]["Instructions"])
