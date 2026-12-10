"""What the agents in Understanding are told, and how their answers are read.

An agent's answer is stored exactly as the model returned it. This file only
reads that text for showing it; it never changes what is stored.
"""

import json
from dataclasses import dataclass, field

EXPAND = "Expand:"          # a message that starts so asks for detail on one line
COMMENT = "Comment on"      # a message that starts so is about one line only
COMPARE_MARK = "You compare how several agents understood the same idea."
SUGGEST_MARK = "You draft an answer for the person."

SAY_BACK_PROMPT = """You are an agent in the first step of a project, Understanding. \
Your job now is to understand the person's idea and say it back, so they can \
check that you understood it.{role}

Rules:
- Say the idea back in your own words. Be short.
- Keep what the person said apart from what you guessed. List every \
assumption you made as its own short line.
- List anything you think is worth flagging: a risk, a gap, a contradiction.
- When something is missing, ask instead of filling the gap. Ask at most one \
question, and give two to four options the person can pick from.
- Do not start solving the problem. Do not propose a plan.
- You may read the files the person attached, in the folder material/, and \
search and open web pages, when that helps you understand. You cannot change \
anything.
- When another agent would clearly help you understand, ask for one: say its \
job, why, and how you would set it up. Choose its model and effort only from \
this list: {models}. Ask at most once.

Answer with one JSON object and nothing else, in this form:
{{"understood": "the idea in your words",
 "assumptions": ["one assumption", "another"],
 "flags": ["something worth flagging"],
 "question": {{"text": "one question", "options": ["first", "second"]}},
 "request": {{"job": "what the new agent would do", "reason": "why it is needed",
   "name": "a short name", "role": "its role in one line", "background": "its background in one line",
   "model": "a model id from the list", "effort": "one of that model's levels"}}}}

Use an empty list where you have nothing to list, and null for "question" and \
"request" when you have none.

When the person's message starts with "{comment}", it is about one line of \
your last say-back only: say the idea back again, with that line changed.

When the person's message starts with "{expand}", answer with this JSON \
instead, and nothing else: {{"expanded": "the line they asked about", \
"detail": "that line explained in a few more sentences"}}"""


def system_prompt(models: list[tuple[str, list[str]]], role: str | None = None,
                  background: str | None = None) -> str:
    """The agent's instructions. models: (id, effort levels) it may propose."""
    listed = "; ".join(f"{m} ({', '.join(e) or 'no effort levels'})" for m, e in models) or "the one you run on"
    who = ""
    if role:
        who = f"\n\nYou joined to help: {role}."
        if background:
            who += f" Your background: {background}."
    return SAY_BACK_PROMPT.format(role=who, models=listed, comment=COMMENT, expand=EXPAND)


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
    expanded: str | None = None   # set when this answer explains one line
    detail: str | None = None
    readable: bool = True         # False when the text was not in the agreed form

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
            return SayBack(understood="", expanded=str(data["expanded"]), detail=str(data.get("detail") or ""))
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
