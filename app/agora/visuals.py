"""Diagrams for each level (slice 11). The fixed ones are drawn from the data;
others are Mermaid diagrams that Agora suggests or the owner asks for."""

import re

from . import councils, past, prompts, store, work
from .db import connect


def stored(level: str, level_id: int) -> list[dict]:
    with connect() as con:
        return [dict(r) for r in con.execute("select * from visuals where level = ? and level_id = ? order by id",
                                             (level, level_id))]


def save(level: str, level_id: int, title: str, source: str, reason: str, diagram: str) -> int:
    with connect() as con:
        return con.execute("insert into visuals (level, level_id, title, source, reason, diagram) values (?, ?, ?, ?, ?, ?)",
                           (level, level_id, title.strip() or "Diagram", source, reason, diagram.strip())).lastrowid


def from_understanding(project_id: int) -> list[dict]:
    """Diagrams written while the understanding was worked out, the owner's and the
    agents', with or without fences, each marked with where it came from."""
    from . import md, say_back
    out = []
    with connect() as con:
        rows = con.execute("select m.text, m.sender, a.name from messages m join agents a on a.id = m.agent_id"
                           " join tasks t on t.id = a.task_id join steps s on s.id = t.step_id"
                           " where s.project_id = ? and a.mode = 'understand' and m.hidden = 0 order by m.id", (project_id,)).fetchall()
    for row in rows:
        said = say_back.read(row["text"]) if row["sender"] == "agent" else None
        words = said.understood if said and said.readable else row["text"]
        found = re.findall(r"```mermaid\s*(.+?)```", md.fence_diagrams(words), re.S)
        if said and said.diagram:
            found.append(said.diagram)
        who = row["name"] if row["sender"] == "agent" else "you"
        for n, diagram in enumerate(found, 1):
            out.append({"title": f"Diagram {n} by {who}", "source": f"Understanding, from {who}",
                        "diagram": diagram.strip(), "reason": ""})
    return out


def suggestions(text: str) -> list[dict]:
    return [d for d in prompts.parse(text).get("diagrams", []) if d.get("diagram")]


def about(level: str, level_id: int) -> str:
    """What a model is told about a level, to suggest or draw a diagram of it."""
    project_id = store.project_of(level, level_id)
    from .steps import understanding
    text = understanding(store.get_project(project_id))
    tree = store.project_tree(project_id)
    for step in tree["steps"]:
        text += f"\nStep {step['number']}: {step['name']}"
        for task in step["tasks"]:
            text += f"\n  Task {task['name']} ({task['state']}), agents: " + ", ".join(a["name"] for a in task["agents"])
    return text


def task_map(task_id: int) -> dict:
    """The task before, this task, its subtasks with requirements met, and who works on each."""
    found = work.task(task_id)
    with connect() as con:
        before = con.execute("select id, name from tasks where step_id = ? and position < ? order by position desc limit 1",
                             (found["step_id"], found["position"])).fetchone()
    subs = []
    for s in found["subtasks"]:
        who = store.get_agent(s["agent_id"]) if s["agent_id"] else None
        council = councils.get(s["council_id"]) if s["council_id"] else None
        subs.append({"name": s["name"], "met": sum(r["met"] for r in s["requirements"]), "of": len(s["requirements"]),
                     "who": who["name"] if who else council["name"] if council else "No one",
                     "url": f"/agents/{who['id']}" if who else f"/councils/{council['id']}" if council else None})
    return {"before": dict(before) if before else None, "task": found, "subtasks": subs}


def timeline(council_id: int) -> dict:
    """Events only: each round's start and end, each vote, and the conclusion. A
    fork is a second line; rounds thrown away by a restart are grey."""
    found = councils.get(council_id)
    with connect() as con:
        rows = [dict(r) for r in con.execute("select t.*, a.name speaker from talk t left join agents a on a.id = t.agent_id"
                                             " where t.council_id = ? order by t.id", (council_id,))]
    events = []
    for path in sorted({r["path_id"] for r in rows} | {0}):
        line = [r for r in rows if r["path_id"] == path]
        for rnd in sorted({r["round"] for r in line}):
            inside = [r for r in line if r["round"] == rnd]
            grey = all(r["hidden"] for r in inside)
            events.append({"path": path, "kind": "start", "label": f"Round {rnd} starts", "grey": grey})
            for r in inside:
                for v in prompts.votes(r["text"]) if r["sender"] == "agent" else []:
                    events.append({"path": path, "kind": "vote", "label": f"{r['speaker']}: {v['vote']} {v['point']}",
                                   "reason": v["reason"], "grey": bool(r["hidden"])})
            events.append({"path": path, "kind": "end", "label": f"Round {rnd} ends", "grey": grey})
    if found["state"] == "Ended":
        events.append({"path": 0, "kind": "conclusion", "label": "Conclusion", "grey": False})
    for n, e in enumerate(events):
        e["x"] = 70 + n * 110
    return {"events": events, "paths": sorted({e["path"] for e in events}) or [0],
            "width": max(600, 140 + len(events) * 110)}


def conversation_tree(agent_id: int) -> dict:
    """The conversation as a tree: each message a point to go back to, each fork a second line."""
    with connect() as con:
        rows = [dict(r) for r in con.execute("select id, sender, path_id, created_at, text from messages"
                                             " where agent_id = ? and hidden = 0 order by id", (agent_id,))]
    lines = []
    for path in past.conversation_paths(agent_id):
        points = [r for r in rows if r["path_id"] == path["id"]]
        lines.append({"name": path["name"], "id": path["id"], "points": points})
    return {"lines": lines, "width": max(600, 60 + max((len(l["points"]) for l in lines), default=0) * 50)}
