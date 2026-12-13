"""Brief: the project on one page, top-down, with every decision and its reason (rules 5 and 7).

It is built by code from Agora's own record, without asking a model: the same record
always gives the same brief, so it is never stale and costs nothing. At each turning
point it is also written to docs/brief.md in the project's folder.
"""

import json
from pathlib import Path

from . import store, turning
from .db import connect


def _json(text, default):
    try:
        return json.loads(text) if text else default
    except (TypeError, ValueError):
        return default


def _first_line(text: str, limit: int = 220) -> str:
    line = next((l.strip(" -*") for l in (text or "").splitlines() if l.strip(" #-*") and not l.startswith("#")), "")
    return line if len(line) <= limit else line[:limit - 1].rstrip() + "…"


def _decisions(con, project: dict, step: dict, nxt: dict | None) -> list[dict]:
    """What was decided in a step, in the order it happened, each with who, why and where."""
    pid, out = project["id"], []
    add = lambda kind, text, why="", who="You", when="", link="": out.append(
        {"kind": kind, "text": text, "why": why, "who": who, "when": when or "", "link": link})
    tasks = [dict(r) for r in con.execute("select * from tasks where step_id = ? order by position, id", (step["id"],))]
    task_ids = [t["id"] for t in tasks] or [0]
    marks = ",".join("?" * len(task_ids))
    if step["number"] == 1 and step["confirmed_at"]:
        understood = Path(project["folder"], "docs", "understanding.md")
        add("Understanding", "You confirmed the understanding.",
            _first_line(understood.read_text(encoding="utf-8")) if understood.is_file() else "",
            when=step["confirmed_at"], link=f"/projects/{pid}/open/docs/understanding.md")
    for r in con.execute(f"select r.*, a.task_id from requests r join agents a on a.id = r.agent_id"
                         f" where a.task_id in ({marks}) and r.state in ('Approved', 'Declined') order by r.id", task_ids):
        add("Agent", f"You {'approved' if r['state'] == 'Approved' else 'declined'} a new agent: {r['name'] or r['job']}.",
            r["reason"] or "", link=f"/agents/{r['agent_id']}")
    plan = _json(step["plan"], {})
    if plan.get("tasks"):
        add("Plan", f"You agreed the plan: {len(plan['tasks'])} task{'s' if len(plan['tasks']) != 1 else ''}, "
                    + ", ".join(t.get("name", "") for t in plan["tasks"]) + ".",
            "; ".join(_json(step["success"], [])), link=f"/projects/{pid}/steps/{step['number']}/plan")
    events = []
    for c in con.execute(f"select * from councils where task_id in ({marks}) order by id", task_ids):
        if c["confirmed"]:
            for p in _json(c["outcome"], []):
                why = "; ".join(f"{v.get('member')}: {v.get('vote')}, {v.get('reason')}" for v in p.get("votes", []))
                verb = {"Accepted": "kept", "Rejected": "rejected"}.get(p.get("decided"), (p.get("decided") or "kept").lower())
                events.append((c["ended_at"] or "", {"kind": "Council", "text": f"{p.get('text')} ({verb})",
                                                    "why": why, "who": f"You, from {c['name'].removeprefix('Council: ')}",
                                                    "when": c["ended_at"] or "", "link": f"/councils/{c['id']}?view=outcome"}))
        for q in con.execute("select * from questions where council_id = ? and answer is not null order by id", (c["id"],)):
            events.append((q["answered_at"] or "", {"kind": "Answer", "text": f"{q['member']} asked: {q['question']} You answered: {q['answer']}",
                                                    "why": "", "who": "You", "when": q["answered_at"] or "",
                                                    "link": f"/councils/{c['id']}?view=discussion"}))
    out += [e for _, e in sorted(events, key=lambda e: e[0])]
    for t in tasks:
        for s in con.execute("select * from subtasks where task_id = ? order by position, id", (t["id"],)):
            if s["reason"]:
                add("Subtask", f"You sent {s['name']} back.", s["reason"], link=f"/tasks/{t['id']}")
            if s["state"] == "Accepted":
                add("Subtask", f"You accepted {s['name']}.", "", link=f"/tasks/{t['id']}")
        if t["kind"] == "join" and t["agreed"]:
            add("Join", "You agreed how the parts are joined.", t["agreed"], link=f"/tasks/{t['id']}")
        if t["kind"] == "whole" and t["state"] == "Done":
            add("Whole", "You accepted the whole.", "", when=t["finished_at"] or "", link=f"/tasks/{t['id']}")
    if step["finished_at"]:
        add("Step", f"Step {step['number']} finished.", "", when=step["finished_at"],
            link=f"/projects/{pid}/open/docs/step-{step['number']}-result.md")
    if nxt:
        chosen = next((o for o in _json(step["options"], []) if o.get("name") == nxt["name"]), None)
        add("Next step", f"You chose the next step: {nxt['name']}.", (chosen or {}).get("reason", ""),
            link=f"/projects/{pid}/steps/{nxt['number']}")
    return out


def _understood(text: str) -> dict:
    """The confirmed understanding: what was understood, then what was assumed and what was flagged."""
    parts, head = {"": []}, ""
    for line in (text or "").splitlines():
        if line.startswith("## "):
            head = line[3:].strip()
            parts[head] = []
        elif line.strip() and not line.startswith("# "):
            parts.setdefault(head, []).append(line.strip().lstrip("-* ").strip())
    return {"said": " ".join(parts.pop("", [])), "lists": [(h, items) for h, items in parts.items() if items]}


def build(project_id: int) -> dict:
    """The brief: where the project stands, its idea, its steps, its decisions, and what waits."""
    project = store.get_project(project_id)
    tree = store.project_tree(project_id) or {}
    with connect() as con:
        rows = [dict(r) for r in con.execute("select * from steps where project_id = ? order by number", (project_id,))]
        steps = []
        for n, step in enumerate(rows):
            steps.append({"number": step["number"], "name": step["name"], "state": step["state"], "goal": step["goal"] or "",
                          "decisions": _decisions(con, project, step, rows[n + 1] if n + 1 < len(rows) else None),
                          "result": f"/projects/{project_id}/open/docs/step-{step['number']}-result.md" if step["finished_at"] else ""})
        waiting = [{"text": f"{a['name']} asks you", "link": f"/agents/{a['id']}" if not a["council_id"]
                    else f"/councils/{a['council_id']}?view=discussion"}
                   for a in con.execute("select a.* from agents a join tasks t on t.id = a.task_id join steps s on s.id = t.step_id"
                                        " where s.project_id = ? and a.state = 'Asks you' order by a.id", (project_id,))]
        waiting += [{"text": f"The result of {c['name'].removeprefix('Council: ')} waits for you to confirm it",
                     "link": f"/councils/{c['id']}?view=outcome"}
                    for c in con.execute("select c.* from councils c join tasks t on t.id = c.task_id join steps s on s.id = t.step_id"
                                         " where s.project_id = ? and c.state = 'Ended' and not c.confirmed", (project_id,))]
        waiting += [{"text": f"A plan for step {s['number']} waits for you to agree it",
                     "link": f"/projects/{project_id}/steps/{s['number']}/plan"} for s in rows if s["proposed"]]
        still = [{"text": p.get("text"), "link": f"/councils/{c['id']}?view=outcome"}
                 for c in con.execute("select c.* from councils c join tasks t on t.id = c.task_id join steps s on s.id = t.step_id"
                                      " where s.project_id = ? and c.confirmed", (project_id,))
                 for p in _json(c["outcome"], []) if p.get("state") == "open" and p.get("decided") != "Rejected"]
    understood = Path(project["folder"], "docs", "understanding.md")
    current = next((s for s in reversed(steps) if s["state"] != "Finished"), steps[-1] if steps else None)
    money, tokens = store.spent("project", project_id)
    return {"project": project, "steps": steps, "current": current, "waiting": waiting, "still": still,
            "decisions": sum(len(s["decisions"]) for s in steps), "spent": money, "tokens": tokens,
            "understanding": understood.read_text(encoding="utf-8") if understood.is_file() else "",
            "understood": _understood(understood.read_text(encoding="utf-8")) if understood.is_file() else None,
            "total_waiting": tree.get("waiting", len(waiting))}


def as_markdown(b: dict) -> str:
    """The brief as a file: the same content, top-down, for the repo."""
    p, lines = b["project"], []
    lines += [f"# {p['name']}: brief", ""]
    if b["current"]:
        lines += [f"{p['state']}. Step {b['current']['number']} of {len(b['steps'])}: {b['current']['name']}. "
                  f"{len(b['waiting'])} wait on you. {b['decisions']} decisions so far.", ""]
    lines += ["## Idea", "", (p.get("idea") or "").strip(), ""]
    if b["understanding"]:
        lines += ["## Understanding", "", _first_line(b["understanding"], 600), ""]
    lines += ["## Steps", ""] + [f"{s['number']}. {s['name']}: {s['state']}" + (f". End: {s['goal']}" if s["goal"] else "")
                                  for s in b["steps"]] + [""]
    lines += ["## Decisions", ""]
    for s in b["steps"]:
        if s["decisions"]:
            lines += [f"### Step {s['number']}: {s['name']}", ""]
            lines += [f"- {d['text']}" + (f" Why: {d['why']}" if d["why"] else "") + (f" ({d['when']})" if d["when"] else "")
                      for d in s["decisions"]] + [""]
    if b["waiting"]:
        lines += ["## Waiting on you", ""] + [f"- {w['text']}" for w in b["waiting"]] + [""]
    if b["still"]:
        lines += ["## Still open", ""] + [f"- {s['text']}" for s in b["still"]] + [""]
    return "\n".join(lines).rstrip() + "\n"


def save(project_id: int) -> str:
    """Write docs/brief.md and keep it in the project's repo. Returns its path."""
    from . import repo
    project = store.get_project(project_id)
    path = Path(project["folder"], "docs", "brief.md")
    path.parent.mkdir(parents=True, exist_ok=True)
    text = as_markdown(build(project_id))
    if not path.is_file() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")
        repo.commit(project_id, "Brief", "Agora", paths=["docs/brief.md"])
    return "docs/brief.md"


if save not in turning.HOOKS:
    turning.HOOKS.append(save)
