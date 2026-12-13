"""The Herald: one agent for each project that hands earlier results on.

When a step, a task or a subtask that follows others is made, the Herald writes
its handover: a short brief, and the result files worth opening. The handover
is kept on the item, as a draft, until the owner approves it; the item does not
start before that. Whoever then takes the item gets the approved handover at
the top of its first message, unchanged. The Herald never writes to another
agent: Agora passes its words on.
"""

import json
from pathlib import Path

from . import prompts, records, repo, store
from .db import connect

AUTO = False        # the tests set this: a draft is approved by itself, so the other flows run as before
MARK = "Handover from earlier work:"
END = "\n\n---\n\n"
OPEN = ("Queued", "Writing", "Asks you", "Draft", "Failed")       # not approved yet: the item waits


def _row(row) -> dict | None:
    if not row:
        return None
    out = dict(row)
    for key in ("files", "options", "chosen"):
        out[key] = json.loads(out[key]) if out[key] else []
    return out


def get(handover_id: int) -> dict | None:
    with connect() as con:
        return _row(con.execute("select * from handovers where id = ?", (handover_id,)).fetchone())


def of(level: str, level_id: int) -> dict | None:
    """The item's own handover, if it has one."""
    with connect() as con:
        return _row(con.execute("select * from handovers where level = ? and level_id = ? order by id desc limit 1",
                                (level, level_id)).fetchone())


def all_of(project_id: int) -> list[dict]:
    with connect() as con:
        return [_row(r) for r in con.execute("select * from handovers where project_id = ? order by id", (project_id,))]


def ask(project_id: int, level: str, level_id: int, name: str) -> int:
    """Ask the Herald for an item's handover; it waits its turn."""
    with connect() as con:
        return con.execute("insert into handovers (project_id, level, level_id, name) values (?, ?, ?, ?)",
                           (project_id, level, level_id, name)).lastrowid


def put(handover_id: int, **values) -> None:
    for key in ("files", "options", "chosen"):
        if key in values and values[key] is not None:
            values[key] = json.dumps(values[key])
    with connect() as con:
        con.execute(f"update handovers set {', '.join(k + ' = ?' for k in values)} where id = ?",
                    (*values.values(), handover_id))


def chain(step_id: int | None, task_id: int | None = None, subtask_id: int | None = None) -> list[dict]:
    """The handovers above and on an item: its step's, its task's, its own."""
    found = [of("step", step_id) if step_id else None, of("task", task_id) if task_id else None,
             of("subtask", subtask_id) if subtask_id else None]
    return [h for h in found if h]


def of_agent(agent: dict) -> list[dict]:
    if agent["mode"] not in ("work", "plan"):
        return []
    return chain(agent["step_id"], agent["task_id"], agent.get("subtask_id"))


def waits(agent: dict) -> bool:
    """An agent that has not started waits while a handover above it is not approved."""
    return any(h["state"] in OPEN for h in of_agent(agent)) and len(store.messages(agent["id"])) <= 1


def words(handover: dict) -> str:
    """A handover as its reader gets it: the brief, then the files to open for more."""
    lines = [handover["brief"] or ""]
    if handover["files"]:
        lines += ["", "Files, open them if you need more:"] + [f"- {path}" for path in handover["files"]]
    return "\n".join(lines).strip()


def top(handovers: list[dict]) -> str:
    """What goes at the top of a first message: the approved handovers, the widest first."""
    parts = [words(h) for h in handovers if h["state"] == "Approved" and (h["brief"] or h["files"])]
    return (MARK + "\n" + "\n\n".join(parts) + END) if parts else ""


def below(text: str) -> str:
    """A first message without the handover at its top."""
    return text.split(END, 1)[1] if text.startswith(MARK) and END in text else text


def give(agent: dict) -> None:
    """Put the approved handovers at the top of the agent's first message, once, before it starts."""
    messages = store.messages(agent["id"])
    if len(messages) != 1 or messages[0]["text"].startswith(MARK):
        return
    text = top(of_agent(agent))
    if text:
        with connect() as con:
            con.execute("update messages set text = ? where id = ?", (text + messages[0]["text"], messages[0]["id"]))


def _about(handover: dict) -> str:
    with connect() as con:
        if handover["level"] == "step":
            row = con.execute("select name, goal from steps where id = ?", (handover["level_id"],)).fetchone()
            return f"Step: {row['name']}\nEnd: {row['goal'] or 'not said'}" if row else handover["name"]
        if handover["level"] == "task":
            row = con.execute("select name, goal from tasks where id = ?", (handover["level_id"],)).fetchone()
            return f"Task: {row['name']}\nEnd: {row['goal'] or 'not said'}" if row else handover["name"]
        row = con.execute("select s.name, s.success, t.name task from subtasks s join tasks t on t.id = s.task_id where s.id = ?",
                          (handover["level_id"],)).fetchone()
        return f"Subtask: {row['name']}, of the task {row['task']}\nSuccess: {row['success'] or 'not said'}" if row else handover["name"]


def request(handover: dict) -> str:
    """What Agora asks the Herald for one item."""
    listed = [f"- {r['path']}: {r['title']}" for r in records.results(handover["project_id"])] or ["- None yet."]
    lines = [f"Write the handover for this {handover['level']}.", "", _about(handover), "", "Result files so far:", *listed]
    if handover["chosen"]:
        lines += ["", "The person chose this earlier work: " + "; ".join(handover["chosen"]) + ". Write the handover from it."]
    if handover.get("note"):
        lines += ["", f"The person says: {handover['note']}"]
    return "\n".join(lines)


def save(handover: dict, text: str, thinking: str = "") -> str:
    """Read the Herald's answer into the handover: a question for the owner, or a draft. Returns its state."""
    found = prompts.parse(text)
    have = {r["path"]: r["title"] for r in records.results(handover["project_id"])}
    asked = found.get("question") if isinstance(found.get("question"), dict) else None
    if asked and asked.get("text") and not handover["chosen"]:
        options = [str(o) for o in asked.get("options") or [] if str(o).strip()] or list(have.values())
        put(handover["id"], state="Asks you", question=str(asked["text"]), options=options, thinking=thinking or None)
        return "Asks you"
    files = [str(f) for f in found.get("files") or [] if str(f) in have]          # result files only, and only ones that are there
    brief = str(found.get("brief") or "").strip() or (text.strip() if not found else "")
    put(handover["id"], state="Draft", brief=brief, files=files, thinking=thinking or None)
    return "Draft"


def path_of(handover: dict) -> str:
    """Where an approved handover is kept as a file, for a council's members to read."""
    with connect() as con:
        if handover["level"] == "step":
            number = con.execute("select number from steps where id = ?", (handover["level_id"],)).fetchone()[0]
            return f"docs/step-{number}/handover.md"
        if handover["level"] == "task":
            return records.task_paths(handover["level_id"])[0].replace("-result.md", "-handover.md")
        sub = dict(con.execute("select * from subtasks where id = ?", (handover["level_id"],)).fetchone())
    return records.subtask_paths(sub)[0].replace("-result.md", "-handover.md")


def approve(handover_id: int, brief: str | None = None, files: list[str] | None = None) -> dict:
    """The owner approves the handover, as it is or as edited. It is written as a file too."""
    handover = get(handover_id)
    if not handover or handover["state"] not in ("Draft", "Approved"):
        raise ValueError("There is no draft to approve.")
    values = {"state": "Approved"}
    if brief is not None:
        values["brief"] = brief.strip()
    if files is not None:
        values["files"] = [f.strip() for f in files if f.strip()]
    put(handover_id, **values)
    with connect() as con:
        con.execute("update handovers set approved_at = datetime('now') where id = ?", (handover_id,))
    handover = get(handover_id)
    project = store.get_project(handover["project_id"])
    path = path_of(handover)
    target = Path(project["folder"], path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f"# Handover: {handover['name']}\n\n{words(handover)}\n", encoding="utf-8")
    repo.commit(project["id"], f"Handover for {handover['name']}", "Herald", paths=[path])
    give_councils(handover)
    return handover


def give_councils(handover: dict) -> None:
    """Give an approved handover, as a file, to the councils already made in its item."""
    from . import councils
    path = path_of(handover)
    with connect() as con:
        if handover["level"] == "step":
            ids = [r[0] for r in con.execute("select c.id from councils c join tasks t on t.id = c.task_id where t.step_id = ?",
                                             (handover["level_id"],))]
        elif handover["level"] == "task":
            ids = [r[0] for r in con.execute("select id from councils where task_id = ?", (handover["level_id"],))]
        else:
            ids = [r[0] for r in con.execute("select council_id from subtasks where id = ? and council_id is not null",
                                             (handover["level_id"],))]
    for council_id in ids:
        found = councils.get(council_id)
        if found and path not in [f["path"] for f in found["files"]]:
            councils.add_file(council_id, path)


def answer(handover_id: int, chosen: list[str]) -> None:
    """The owner's answer to the Herald's question: the earlier work to use. The Herald then writes."""
    put(handover_id, state="Queued", chosen=[c for c in chosen if c.strip()] or ["None of it"])


def again(handover_id: int, note: str = "") -> None:
    """Ask the Herald for this handover once more, with what the owner says about it."""
    put(handover_id, state="Queued", note=note.strip() or None, chosen=[])
    with connect() as con:
        con.execute("update handovers set chosen = null, question = null where id = ?", (handover_id,))


def next_queued(project_id: int) -> dict | None:
    with connect() as con:
        return _row(con.execute("select * from handovers where project_id = ? and state = 'Queued' order by id limit 1",
                                (project_id,)).fetchone())


def writing(project_id: int) -> dict | None:
    with connect() as con:
        return _row(con.execute("select * from handovers where project_id = ? and state = 'Writing' order by id limit 1",
                                (project_id,)).fetchone())


def waiting_agents(project_id: int) -> list[int]:
    with connect() as con:
        return [r[0] for r in con.execute(
            "select a.id from agents a join tasks t on t.id = a.task_id join steps s on s.id = t.step_id"
            " where s.project_id = ? and a.state = 'Waits'", (project_id,))]


def files_for_task(task_id: int) -> list[str]:
    """The approved handover files a council called in this task is given."""
    with connect() as con:
        step_id = con.execute("select step_id from tasks where id = ?", (task_id,)).fetchone()[0]
    return [path_of(h) for h in chain(step_id, task_id) if h["state"] == "Approved"]
