"""The two files a finished item leaves: its result, and the discussion behind it.

A step writes its own (steps.finish_step). Here are the ones for an accepted
subtask, a confirmed task and a council's confirmed result. They are what the
Herald names in a handover.
"""

import json
import re
from pathlib import Path

from . import repo, store
from .db import connect


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")[:40] or "item"


def _where(task_id: int) -> tuple[dict, int, dict]:
    """The project, the step's number and the task a file belongs to."""
    with connect() as con:
        row = dict(con.execute("select t.*, s.number, s.project_id from tasks t join steps s on s.id = t.step_id"
                               " where t.id = ?", (task_id,)).fetchone())
    return store.get_project(row["project_id"]), row["number"], row


def _write(project: dict, stem: str, result: list[str], discussion: list[str], what: str) -> list[str]:
    paths = [f"{stem}-result.md", f"{stem}-discussion.md"]
    for path, lines in zip(paths, (result, discussion)):
        target = Path(project["folder"], path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")
    repo.commit(project["id"], what, "Agora", paths=paths)
    return paths


def _said(agent_id: int, name: str) -> list[str]:
    out = []
    for m in store.messages(agent_id):
        who = name if m["sender"] == "agent" else "The person"
        out += [f"### {who}, {m['created_at']}", "", m["text"], ""]
    return out


def _report(sub: dict) -> list[str]:
    report = sub.get("report") or {}
    if isinstance(report, str):
        report = (json.loads(report) or {}).get("report") or {}
    report = report.get("report", report)
    lines = [str(report.get("summary") or "No summary.")]
    for label, key in (("Checked", "checked"), ("Ran or looked at", "ran")):
        lines += [f"- {label}: {x}" for x in report.get(key) or []]
    return lines


def subtask_paths(sub: dict) -> list[str]:
    project, number, task = _where(sub["task_id"])
    stem = f"docs/step-{number}/{slug(task['name'])}--{slug(sub['name'])}"
    return [f"{stem}-result.md", f"{stem}-discussion.md"]


def subtask_done(sub: dict) -> list[str]:
    """An accepted subtask: what was asked, what was reported, and what it made."""
    project, number, task = _where(sub["task_id"])
    result = [f"# {sub['name']}, the result", "", f"Subtask of the task {task['name']}, step {number}.", "",
              f"Success: {sub.get('success') or 'not said'}", "", "## Report", "", *_report(sub), "", "## Requirements", ""]
    result += [f"- {'Met' if r.get('met') else 'Not met'}: {r['text']}" for r in sub.get("requirements") or []] or ["None listed."]
    made = [f["path"] for f in repo.files_of(project["id"], "agent", sub["agent_id"])] if sub.get("agent_id") else []
    if made:
        result += ["", "## Files", ""] + [f"- {path}" for path in made]
    discussion = [f"# {sub['name']}, the discussion", "", "Every message, in order, exactly as it was sent or returned.", ""]
    if sub.get("agent_id"):
        agent = store.get_agent(sub["agent_id"])
        discussion += _said(sub["agent_id"], agent["name"] if agent else "The agent")
    stem = subtask_paths(sub)[0][:-len("-result.md")]
    return _write(project, stem, result, discussion, f"Accept {sub['name']}")


def task_paths(task_id: int) -> list[str]:
    project, number, task = _where(task_id)
    stem = f"docs/step-{number}/{slug(task['name'])}"
    return [f"{stem}-result.md", f"{stem}-discussion.md"]


def task_done(task_id: int) -> list[str]:
    """A confirmed task: its end, and each subtask with its report and its own result file."""
    from . import work
    project, number, row = _where(task_id)
    task = work.task(task_id)
    result = [f"# {row['name']}, the result", "", f"Task of step {number}.", "", f"End: {row.get('goal') or 'not said'}", ""]
    discussion = [f"# {row['name']}, the discussion", "", "Every message, in order, exactly as it was sent or returned.", ""]
    for sub in task["subtasks"]:
        result += [f"## {sub['name']}", "", *_report(sub), "", f"More: {subtask_paths(sub)[0]}", ""]
        if sub.get("agent_id"):
            agent = store.get_agent(sub["agent_id"])
            name = agent["name"] if agent else "The agent"
            discussion += [f"## {sub['name']}: {name}", ""] + _said(sub["agent_id"], name)
    from . import councils
    with connect() as con:
        held = [r[0] for r in con.execute("select id from councils where task_id = ? and confirmed = 1 order by id", (task_id,))]
    for council_id in held:                              # what its councils decided, each with its own result file
        council = councils.get(council_id)
        result += [f"## {council['name']}", ""]
        result += [f"- {p.get('decided') or 'Accepted'}: {p.get('text')}" for p in council.get("outcome") or []]
        result += ["", f"More: {council_paths(council)[0]}", ""]
    stem = task_paths(task_id)[0][:-len("-result.md")]
    return _write(project, stem, result, discussion, f"Confirm {row['name']}")


def council_paths(council: dict) -> list[str]:
    project, number, task = _where(council["task_id"])
    stem = f"docs/step-{number}/council-{council['id']}-{slug(str(council['name']).removeprefix('Council: '))}"
    return [f"{stem}-result.md", f"{stem}-discussion.md"]


def council_done(council_id: int) -> list[str]:
    """A council's confirmed result: each point as decided, and every word of its discussion."""
    from . import councils
    council = councils.get(council_id)
    project, number, task = _where(council["task_id"])
    result = [f"# {council['name']}, the result", "", f"Council in the task {task['name']}, step {number}.", "",
              f"Question: {councils.question_of(council)}", "", "## Points", ""]
    for p in council.get("outcome") or []:
        result.append(f"- {p.get('decided') or 'Accepted'}: {p.get('text')}")
        result += [f"  - {v.get('member')}: {v.get('vote')}. {v.get('reason') or ''}".rstrip() for v in p.get("votes") or []]
    discussion = [f"# {council['name']}, the discussion", "", "Every message, in order, exactly as it was said.", ""]
    for t in councils.talk(council_id):
        who = t.get("speaker") or t.get("as_name") or ("Agora" if t.get("sender") == "agora" else "The person")
        discussion += [f"### {who}, round {t.get('round')}", "", t["text"], ""]
    stem = council_paths(council)[0][:-len("-result.md")]
    return _write(project, stem, result, discussion, f"Confirm the result of {council['name']}")


def results(project_id: int) -> list[dict]:
    """Every result file the project has, oldest first, each with its title: what the Herald can name."""
    project = store.get_project(project_id)
    docs = Path(project["folder"], "docs")
    found = [p for p in docs.rglob("*-result.md")] if docs.exists() else []
    out = []
    for path in sorted(found, key=lambda p: (p.stat().st_mtime, str(p))):
        first = path.read_text(encoding="utf-8").splitlines()[:1]
        out.append({"path": path.relative_to(project["folder"]).as_posix(),
                    "title": (first[0].lstrip("# ").removesuffix(", the result") if first else path.stem)})
    return out
