"""An agent's full prompt: everything it is given on its next turn, part by part.

The parts are its instructions, its permissions, and the messages so far, each
of its own turns with what it did inside that turn. The owner can edit any part;
an edit is used from the agent's next turn and changes nothing already sent.
"""

import json

from . import providers

# The permissions, as the owner sees them, and the tools each one allows.
PERMISSIONS = [
    ("read", "Read files", ["Read", "Glob", "Grep"]),
    ("web", "Search the web", ["WebSearch", "WebFetch"]),
    ("edit", "Edit files", ["Write", "Edit", "MultiEdit"]),
    ("run", "Run commands", ["Bash", "PowerShell"]),
]


def usual_tools(tools: dict) -> list[str]:
    """The tools an agent has when the owner set none: from what its kind may do."""
    if tools.get("work"):
        return list(providers.WORK_TOOLS)
    return list(providers.LOOK_TOOLS) if tools.get("look") else []


def tools_of(agent: dict, usual: dict) -> list[str]:
    if agent.get("tools") is not None:
        return json.loads(agent["tools"])
    return usual_tools(usual)


def permissions(tools: list[str]) -> list[dict]:
    return [{"key": key, "label": label, "on": all(t in tools for t in names[:1])} for key, label, names in PERMISSIONS]


def tools_from(keys: list[str]) -> list[str]:
    return [t for key, _, names in PERMISSIONS if key in keys for t in names]


def step_text(step: dict) -> str:
    return f"[{step.get('tool')}: {step.get('input')}]\n{step.get('result') or '(nothing came back)'}"


def turn_text(message: dict) -> str:
    """One message as the agent is given it on a fresh start: an agent's turn
    holds what it did inside the turn, then its answer."""
    if message["sender"] != "agent" or not message.get("steps"):
        return message["text"]
    did = "\n\n".join(step_text(s) for s in message["steps"])
    return f"What you did in this turn:\n{did}\n\nYour answer:\n{message['text']}"


def written(messages: list[dict]) -> str:
    """The messages as one text, as they are written out on a fresh start."""
    who = {"owner": "The person", "agent": "You"}
    return "\n\n".join(f"{who.get(m['sender'], 'The person')} said:\n{turn_text(m)}" for m in messages)


def covered(agent: dict, messages: list[dict]) -> tuple[str | None, list[dict]]:
    """The owner's edited text, if any, and the messages that came after it."""
    if not agent.get("context"):
        return None, messages
    return agent["context"], [m for m in messages if m["id"] > (agent.get("context_upto") or 0)]


def messages_text(agent: dict, messages: list[dict]) -> str:
    """What the agent holds of the conversation so far, as one text the owner can edit."""
    edited, after = covered(agent, messages)
    return "\n\n".join(part for part in (edited, written(after)) if part)


def for_fresh(agent: dict, messages: list[dict]) -> list[dict]:
    """The messages a fresh start sends: the owner's edit in place of what it
    covers, and each of the agent's turns with what it did inside it."""
    edited, after = covered(agent, messages)
    out = [{"sender": "context", "text": edited}] if edited else []
    return out + [dict(m, text=turn_text(m)) for m in after]
