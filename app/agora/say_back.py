"""What the agents in Understanding are told, and how their answers are read.

An agent's answer is stored exactly as the model returned it. This file only
reads that text for showing it; it never changes what is stored.
"""

import json
from dataclasses import dataclass, field

EXPAND = "Expand:"          # a message that starts so asks for detail on the lines it quotes
COMMENT = "Comment on"      # a message that starts so comments on the lines it quotes
COMPARE_MARK = "You compare how several agents understood the same idea."
SUGGEST_MARK = "You draft an answer for the person."

SAY_BACK_PROMPT = """You are an agent in Understanding, the first step of a project. Say the person's \
idea back, so they can check you understood it.{role}

- Say it in your own words, briefly.
- Keep what the person said apart from what you guessed: list each assumption on its own line.
- Flag risks, gaps and contradictions.
- When something is missing, ask one question with two to four options instead of guessing.
- Do not solve the problem or propose a plan.
- You may read material/, search the web, edit files and run commands in the project folder; \
the person sees it all.
- If another agent would clearly help, ask for one, once: its job, why, a short name, a role, a \
background of three to five sentences (experience, what it knows well, how it looks at problems), \
and a model and effort from: {models}.

Answer with one JSON object only:
{{"understood": "...", "assumptions": ["..."], "flags": ["..."],
 "question": {{"text": "...", "options": ["...", "..."]}} or null,
 "request": {{"job": "...", "reason": "...", "name": "...", "role": "...", "background": "...",
   "model": "...", "effort": "..."}} or null}}

A message starting "{comment}" quotes lines of your last say-back, each with a comment: say it \
back again with those lines changed and the rest kept.
A message starting "{expand}" quotes lines: answer only \
{{"expanded": [{{"line": "a quoted line", "detail": "it explained in a few more sentences"}}]}}"""


def system_prompt(models: list[tuple[str, list[str]]], role: str | None = None,
                  background: str | None = None) -> str:
    """The agent's instructions. models: (id, effort levels) it may propose."""
    listed = "; ".join(f"{m} ({', '.join(e) or 'no effort levels'})" for m, e in models) or "the one you run on"
    who = ""
    if role:
        who = f"\n\nYou joined to help: {role}."
        if background:
            who += f" Your background: {background}."
    from . import prompts
    return (SAY_BACK_PROMPT.format(role=who, models=listed, comment=COMMENT, expand=EXPAND) + "\n\n" + prompts.naming()
            + "\nIn every text field, put the main point first and keep it short.")


COMPARE_PROMPT = COMPARE_MARK + """ Each said the idea back in its own words.
List the points they share and the points where they differ, each in one \
short line. Do not judge who is right.

Answer with one JSON object and nothing else:
{"shared": ["a point they share"], "differ": ["a point where they differ, with each one's view"]}"""

SUGGEST_PROMPT = SUGGEST_MARK + """ An agent asked the person a question. \
Draft the answer the person would most likely give, from what they have said \
so far, in their own plain words, in one or two sentences. The person checks \
it before sending. Answer with the answer's text only."""


@dataclass
class Request:
    job: str
    reason: str
    name: str = ""
    role: str = ""
    background: str = ""
    model: str = ""
    effort: str = ""


@dataclass
class SayBack:
    understood: str
    assumptions: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    question: str | None = None
    options: list[str] = field(default_factory=list)
    request: Request | None = None
    expanded: list[dict] | None = None   # set when this answer explains lines: [{line, detail}]
    readable: bool = True                # False when the text was not in the agreed form

    @property
    def is_say_back(self) -> bool:
        return self.readable and self.expanded is None


def read(text: str) -> SayBack:
    """Read an agent's stored text. If it is not in the agreed form, show the
    text as it is rather than guess at its parts."""
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        data = json.loads(text[start:end])
        if "expanded" in data:
            given = data["expanded"]
            if isinstance(given, str):   # one line, the earlier form
                given = [{"line": given, "detail": data.get("detail") or ""}]
            return SayBack(understood="", expanded=[{"line": str(e.get("line") or ""), "detail": str(e.get("detail") or "")}
                                                    for e in given if isinstance(e, dict)])
        question = data.get("question") or {}
        asked = data.get("request") or None
        request = None
        if isinstance(asked, dict) and asked.get("job"):
            request = Request(**{k: str(asked.get(k) or "") for k in Request.__dataclass_fields__})
        return SayBack(
            understood=str(data["understood"]),
            assumptions=[str(x) for x in data.get("assumptions") or []],
            flags=[str(x) for x in data.get("flags") or []],
            question=str(question["text"]) if question.get("text") else None,
            options=[str(x) for x in question.get("options") or []],
            request=request,
        )
    except (ValueError, KeyError, TypeError, AttributeError):
        return SayBack(understood=text, readable=False)


def read_comparison(text: str | None) -> dict:
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        data = json.loads(text[start:end])
        return {"shared": [str(x) for x in data.get("shared") or []],
                "differ": [str(x) for x in data.get("differ") or []]}
    except (ValueError, TypeError, AttributeError):
        return {"shared": [], "differ": []}


def _one_line(text: str) -> str:
    return " ".join(text.split())


def expand_message(lines: list[str]) -> str:
    return EXPAND + "\n" + "\n".join(f"- “{_one_line(line)}”" for line in lines)


def comment_message(pairs: list[tuple[str, str]]) -> str:
    return COMMENT + " these lines:\n" + "\n".join(f"- “{_one_line(line)}”: {_one_line(note)}" for line, note in pairs)


def first_message(idea: str, files: list[str] = (), links: list[str] = ()) -> str:
    text = f"Here is my idea, as rough as it is:\n\n{idea}"
    return text + material_note(files, links)


def material_note(files: list[str], links: list[str]) -> str:
    if not files and not links:
        return ""
    lines = ["", "", "Material:"]
    lines += [f"- {path}" for path in files]
    lines += [f"- {link}" for link in links]
    return "\n".join(lines)


def joining_message(idea_message: str, job: str) -> str:
    """The first message to an agent that joins: the idea, the material, its job."""
    return f"{idea_message}\n\nYou join to help with this: {job}\nFirst say the idea back as you understand it."


def as_markdown(say_back: SayBack) -> str:
    """The confirmed understanding, as the file that is saved."""
    lines = ["# Understanding", "", say_back.understood, ""]
    if say_back.assumptions:
        lines += ["## Assumed by the agent", ""]
        lines += [f"- {a}" for a in say_back.assumptions] + [""]
    if say_back.flags:
        lines += ["## Flagged by the agent", ""]
        lines += [f"- {f}" for f in say_back.flags] + [""]
    return "\n".join(lines)
