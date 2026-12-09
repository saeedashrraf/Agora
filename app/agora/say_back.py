"""What the first agent is told, and how its say-back is read.

The agent's answer is stored exactly as the model returned it. This file
only reads that text for showing it; it never changes what is stored.
"""

import json
from dataclasses import dataclass, field

SYSTEM_PROMPT = """You are the first agent on a new project. Your only job now is \
to understand the person's idea and say it back, so they can check that you \
understood it.

Rules:
- Say the idea back in your own words. Be short.
- Keep what the person said apart from what you guessed. List every \
assumption you made as its own short line.
- List anything you think is worth flagging: a risk, a gap, a contradiction.
- When something is missing, ask instead of filling the gap. Ask at most one \
question, and give two to four options the person can pick from.
- Do not start solving the problem. Do not propose a plan.

Answer with one JSON object and nothing else, in this form:
{"understood": "the idea in your words",
 "assumptions": ["one assumption", "another"],
 "flags": ["something worth flagging"],
 "question": {"text": "one question", "options": ["first", "second"]}}

Use an empty list where you have nothing to list, and null for "question" \
when you have none."""


@dataclass
class SayBack:
    understood: str
    assumptions: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    question: str | None = None
    options: list[str] = field(default_factory=list)
    readable: bool = True  # False when the text was not in the agreed form


def read(text: str) -> SayBack:
    """Read an agent's stored text. If it is not in the agreed form, show the
    text as it is rather than guess at its parts."""
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        data = json.loads(text[start:end])
        question = data.get("question") or {}
        return SayBack(
            understood=str(data["understood"]),
            assumptions=[str(x) for x in data.get("assumptions") or []],
            flags=[str(x) for x in data.get("flags") or []],
            question=str(question["text"]) if question.get("text") else None,
            options=[str(x) for x in question.get("options") or []],
        )
    except (ValueError, KeyError, TypeError, AttributeError):
        return SayBack(understood=text, readable=False)


def first_message(idea: str) -> str:
    return f"Here is my idea, as rough as it is:\n\n{idea}"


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
