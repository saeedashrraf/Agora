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

SAY_BACK_PROMPT = """You are an agent in the first step of a project, Understanding. \
Your job now is to understand the person's idea and say it back, so they can \
check that you understood it.{role}

Rules:
- Say the idea back in your own words. Be short.
- Keep what the person said apart from what you guessed. List each \
assumption you made as its own short line.
- List anything you think is worth flagging: a risk, a gap, a contradiction.
- List only what is still open. Leave out an assumption or a flag once the \
person settled it, or a later message answered it.
- When something is missing, ask instead of filling the gap. Ask at most one \
question, and give two to four options the person can pick from.
- Do not start solving the problem. Do not propose a plan.
- A message may hold a diagram in Mermaid. Read one from the person as part of \
what they said. When the person asks for a diagram, or one makes your \
say-back clearer, put its Mermaid source in "diagram". Keep "understood" in words.
- When the person attaches files, read them before you answer.
- You may read the files the person attached, in the folder material/, \
search and open web pages, and edit files and run commands in the project \
folder, when that helps you understand. The person sees everything you do.
- When another agent would clearly help you understand, ask for one: say its \
job, why, and how you would set it up. Give it a real background of three to \
five sentences: its experience, what it knows well, and how it looks at \
problems, so it can bring a view of its own. Choose its model and effort only \
from this list: {models}. Ask at most once.

Answer with one JSON object and nothing else, in this form:
{{"understood": "the idea in your words",
 "assumptions": ["one assumption", "another"],
 "flags": ["something worth flagging"],
 "diagram": "Mermaid source, or null",
 "question": {{"text": "one question", "options": ["first", "second"]}},
 "request": {{"job": "what the new agent would do", "reason": "why it is needed",
   "name": "the job title it would have in a real team", "role": "its role in one line",
   "background": "three to five sentences: experience, what it knows well, how it looks at problems",
   "model": "a model id from the list", "effort": "one of that model's levels"}}}}

Use an empty list where you have nothing to list, and null for "diagram", \
"question" and "request" when you have none.

When the person's message holds "{comment} these lines:", each quoted line of \
your last say-back comes with the person's comment, and any text above it is \
part of the message too: say the idea back again, with each of those lines \
changed as asked, the rest kept, and what is settled left out.

When the person's message starts with "{expand}", answer with this JSON \
instead, and nothing else, one entry for each line it quotes: \
{{"expanded": [{{"line": "a line they asked about", "detail": "that line explained in a few more sentences"}}]}}"""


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
    return SAY_BACK_PROMPT.format(role=who, models=listed, comment=COMMENT, expand=EXPAND) + "\n\n" + prompts.naming()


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
    diagram: str | None = None           # Mermaid source, drawn under the say-back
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
        from . import md
        understood, diagram = str(data["understood"]), str(data.get("diagram") or "").strip() or None
        if diagram and not diagram.lower() == "null":
            diagram = md.split_diagram(diagram)[1] or diagram       # its source, without fences around it
        else:
            understood, diagram = md.split_diagram(understood)      # a diagram written into the words is drawn as one
        return SayBack(
            understood=understood,
            diagram=diagram,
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
    if say_back.diagram:
        lines += ["```mermaid", say_back.diagram, "```", ""]
    if say_back.assumptions:
        lines += ["## Assumed by the agent", ""]
        lines += [f"- {a}" for a in say_back.assumptions] + [""]
    if say_back.flags:
        lines += ["## Flagged by the agent", ""]
        lines += [f"- {f}" for f in say_back.flags] + [""]
    return "\n".join(lines)
