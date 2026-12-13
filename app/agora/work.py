"""Tasks, subtasks and the agents that work on them; checks and proof (slices 5 and 7).

Each subtask has one worker. The worker says the subtask back, starts when the
owner says so, and reports its evidence. The owner accepts or rejects; a second
agent can check first. Join the parts and Check the whole are tasks with one
subtask each, so they are accepted the same way.
"""

import json

from . import prompts, steps, store
from .db import connect


def subtask(subtask_id: int) -> dict | None:
    with connect() as con:
        row = con.execute("select s.*, t.step_id, t.name task_name, t.kind task_kind from subtasks s"
                          " join tasks t on t.id = s.task_id where s.id = ?", (subtask_id,)).fetchone()
    if not row:
        return None
    out = dict(row)
    out["requirements"], out["checks"] = json.loads(out["requirements"]), json.loads(out["checks"])
    out["report"] = prompts.parse(out["report"]).get("report") or prompts.parse(out["report"]) if out["report"] else None
    out["verdict"] = prompts.parse(out["verdict"]).get("verdict") if out["verdict"] else None
    return out


def task(task_id: int) -> dict | None:
    with connect() as con:
        row = con.execute("select * from tasks where id = ?", (task_id,)).fetchone()
    if not row:
        return None
    out = dict(row)
    out["subtasks"] = [subtask(s["id"]) for s in steps.subtasks_of(task_id)]
    reqs = [r for s in out["subtasks"] for r in s["requirements"]]
    out["progress"] = {"accepted": sum(s["state"] == "Accepted" for s in out["subtasks"]),
                       "subtasks": len(out["subtasks"]),
                       "met": sum(r["met"] for r in reqs), "requirements": len(reqs)}
    out["ways"] = json.loads(out["ways"]) if out.get("ways") else []
    return out


def add(task_id: int, name: str, success: str, requirements: list[str], checks: list[str] = ()) -> int:
    """The owner's new subtask; its agent says it back first. Returns the agent."""
    project = store.get_project(store.project_of("task", task_id))
    with connect() as con:
        position = con.execute("select coalesce(max(position), 0) + 1 from subtasks where task_id = ?",
                               (task_id,)).fetchone()[0]
        agent_id = steps.add_subtask(con, task_id, position, {"name": name.strip(), "success": success.strip(),
                                     "requirements": [r for r in requirements if r.strip()],
                                     "checks": [c for c in checks if c.strip()]}, project)
        con.execute("update tasks set state = 'Running' where id = ? and state = 'Not started'", (task_id,))
        follows = con.execute("select 1 from subtasks where task_id = ? and state = 'Accepted'", (task_id,)).fetchone()
        sub_id = con.execute("select subtask_id from agents where id = ?", (agent_id,)).fetchone()[0]
    if follows:                                # it follows accepted subtasks: the Herald writes its handover
        from . import herald
        herald.ask(project["id"], "subtask", sub_id, name.strip())
    return agent_id


def start(subtask_id: int) -> int:
    """The owner agrees the worker's say-back: the work starts."""
    sub = subtask(subtask_id)
    if sub["state"] != "Saying back":
        raise ValueError("This subtask is not waiting to start.")
    store.add_message(sub["agent_id"], "owner", prompts.START_WORK, kind="reply")
    _set(subtask_id, state="Working")
    return sub["agent_id"]


def _set(subtask_id: int, **values) -> None:
    with connect() as con:
        for column, value in values.items():
            con.execute(f"update subtasks set {column} = ? where id = ?", (value, subtask_id))


def save_report(agent: dict, text: str) -> bool:
    """A worker's report: the subtask is finished and its requirements ticked."""
    found = prompts.parse(text)
    if "report" not in found and "lines" not in found:
        return False
    sub = subtask(agent["subtask_id"])
    met = set((found.get("report") or {}).get("met") or [])
    reqs = [dict(r, met=r["met"] or (n in met)) for n, r in enumerate(sub["requirements"], 1)]
    _set(sub["id"], state="Finished", report=text, requirements=json.dumps(reqs), verdict=None)
    return True


def check(subtask_id: int) -> int:
    """A second agent checks a finished subtask. Returns the checking agent."""
    sub = subtask(subtask_id)
    if sub["state"] != "Finished":
        raise ValueError("Only a finished subtask can be checked.")
    worker = store.get_agent(sub["agent_id"]) if sub["agent_id"] else None
    with connect() as con:
        count = con.execute("select count(*) from agents where task_id = ? and mode = 'check'", (sub["task_id"],)).fetchone()[0]
        agent_id = con.execute(
            "insert into agents (task_id, name, role, model, effort, mode, subtask_id) values (?, ?, ?, ?, ?, 'check', ?)",
            (sub["task_id"], f"Checker {count + 1}", f"Checks {sub['name']} and changes nothing"[:120],
             worker["model"] if worker else store.get_project(store.project_of("task", sub["task_id"]))["model"],
             worker["effort"] if worker else None, subtask_id)).lastrowid
        con.execute("insert into messages (agent_id, sender, text, kind) values (?, 'owner', ?, 'reply')",
                    (agent_id, f"{_described(sub)}\n\nThe agent's report:\n{json.dumps(sub['report'], indent=1)}"))
        con.execute("update subtasks set checker_id = ? where id = ?", (agent_id, subtask_id))
    return agent_id


def _described(sub: dict) -> str:
    reqs = "\n".join(f"{n}. {r['text']}" for n, r in enumerate(sub["requirements"], 1)) or "None listed."
    return f"The subtask: {sub['name']}\nSuccess: {sub['success']}\nRequirements:\n{reqs}"


def save_verdict(agent: dict, text: str) -> None:
    if prompts.parse(text).get("verdict"):
        _set(agent["subtask_id"], verdict=text)


def accept(subtask_id: int) -> None:
    sub = subtask(subtask_id)
    if sub["state"] != "Finished":
        raise ValueError("Only a finished subtask can be accepted.")
    _set(subtask_id, state="Accepted", reason=None)
    if sub["agent_id"]:
        store.set_agent(sub["agent_id"], "Done")
    from . import records
    records.subtask_done(subtask(subtask_id))          # its result and its discussion, as two files


def council_decided(council_id: int) -> None:
    """A council's result is confirmed: the subtasks it works on are finished with
    that result, and wait for the owner to accept them."""
    from . import councils
    council = councils.get(council_id)
    kept = [p.get("text") for p in council.get("outcome") or [] if (p.get("decided") or "Accepted") != "Rejected"]
    report = {"report": {"summary": "The council decided: " + "; ".join(str(k) for k in kept) if kept else "The council confirmed no point.",
                         "checked": [], "ran": [f"The council {council['name'].removeprefix('Council: ')}"], "met": []}}
    with connect() as con:
        con.execute("update subtasks set state = 'Finished', report = ? where council_id = ? and state in ('Working', 'Saying back')",
                    (json.dumps(report), council_id))


def reject(subtask_id: int, reason: str) -> int:
    """Back to whoever works on it, with the reason. Returns that agent."""
    sub = subtask(subtask_id)
    if sub["state"] != "Finished" or not reason.strip():
        raise ValueError("Give a reason, for a finished subtask.")
    _set(subtask_id, state="Working", reason=reason.strip())
    store.add_message(sub["agent_id"], "owner", f"Sent back: {reason.strip()}", kind="reply")
    return sub["agent_id"]


def ready(task_id: int) -> bool:
    """Every subtask is accepted, so Agora asks the owner to confirm the task."""
    found = task(task_id)
    return found["state"] != "Done" and not found.get("planned") and bool(found["subtasks"]) and \
        all(s["state"] == "Accepted" for s in found["subtasks"])


def confirm(task_id: int) -> str | None:
    """The owner confirms the task. Returns what Agora does next: join, whole, or None."""
    if not ready(task_id):
        raise ValueError("Every subtask must be accepted first.")
    with connect() as con:
        con.execute("update tasks set state = 'Done', finished_at = datetime('now') where id = ?", (task_id,))
        con.execute("update agents set state = 'Done' where task_id = ? and state != 'Failed'", (task_id,))
        row = con.execute("select step_id, name, kind from tasks where id = ?", (task_id,)).fetchone()
        left = con.execute("select count(*) from tasks where step_id = ? and kind = 'work' and state != 'Done'",
                           (row["step_id"],)).fetchone()[0]
        kinds = {r[0]: r[1] for r in con.execute("select kind, state from tasks where step_id = ?", (row["step_id"],))}
    from . import past, records
    if row["kind"] == "work":
        records.task_done(task_id)                     # its result and its discussion, as two files
    past.snapshot("step", row["step_id"], f"End of task {row['name']}")
    if row["kind"] == "work" and not left and kinds.get("join") == "Not started":
        return "join"
    if row["kind"] == "join" and kinds.get("whole") in ("Not started", "Running"):
        return "whole"
    return None


def kind_task(step_id: int, kind: str) -> dict | None:
    with connect() as con:
        row = con.execute("select id from tasks where step_id = ? and kind = ?", (step_id, kind)).fetchone()
    return task(row[0]) if row else None


def parts(step_id: int) -> list[dict]:
    """The work subtasks of a step, each with whether it was accepted."""
    with connect() as con:
        ids = [r[0] for r in con.execute("select s.id from subtasks s join tasks t on t.id = s.task_id"
                                         " where t.step_id = ? and t.kind = 'work' order by t.position, s.position",
                                         (step_id,))]
    return [subtask(i) for i in ids]


def save_way(task_id: int, by: str, text: str) -> None:
    way = prompts.parse(text).get("way")
    if not way:
        return
    with connect() as con:
        found = json.loads(con.execute("select ways from tasks where id = ?", (task_id,)).fetchone()[0] or "[]")
        found.append({"way": way, "by": by})
        con.execute("update tasks set ways = ?, state = 'Running' where id = ?", (json.dumps(found), task_id))


def agree_way(task_id: int, way: str) -> int:
    """The owner agrees a way of joining; an agent joins the accepted parts
    only. Returns the joining agent."""
    found = task(task_id)
    if found["kind"] != "join" or not way.strip():
        raise ValueError("Agree a way of joining first.")
    accepted = [p for p in parts(found["step_id"]) if p["state"] == "Accepted"]
    project = store.get_project(store.project_of("task", task_id))
    listed = "\n".join(f"- {p['name']}: {(p['report'] or {}).get('summary', '')}" for p in accepted)
    with connect() as con:
        con.execute("update tasks set agreed = ?, state = 'Running' where id = ?", (way.strip(), task_id))
        agent_id = steps.add_subtask(con, task_id, 1, {"name": "Join the parts", "success": way.strip(),
                                                        "requirements": [p["name"] for p in accepted]},
                                     project, name="Joiner")
        con.execute("update agents set mode = 'join', role = 'Joins the accepted parts' where id = ?", (agent_id,))
        con.execute("update subtasks set state = 'Working' where agent_id = ?", (agent_id,))
        con.execute("update messages set text = ? where agent_id = ?",
                    (f"Join the parts\n\nThe agreed way: {way.strip()}\n\nThe accepted parts:\n{listed}", agent_id))
    return agent_id


def report_words(report: dict | None) -> str:
    """A report in plain lines, for the agent that checks it and for the owner who reads along."""
    if not report:
        return "None."
    lines = [str(report.get("summary") or "No summary.")]
    for label, key in (("Checked", "checked"), ("Ran or looked at", "ran"), ("Requirements met", "met")):
        lines += [f"{label}: " + "; ".join(str(x) for x in report[key])] if report.get(key) else []
    return "\n".join(lines)


def start_whole(step_id: int) -> int | None:
    """Check the whole: one agent checks each line of success and the chosen checks."""
    whole = kind_task(step_id, "whole")
    if not whole:
        return None
    with connect() as con:
        step = dict(con.execute("select * from steps where id = ?", (step_id,)).fetchone())
    plan = steps.plan_of(step) or {}
    success = json.loads(step["success"] or "[]")
    chosen = [c["text"] for c in plan.get("checks", []) if c.get("chosen")]
    joined = kind_task(step_id, "join")
    report = joined["subtasks"][0]["report"] if joined and joined["subtasks"] else None
    text = ("Success:\n" + "\n".join(f"- {s}" for s in success) +
            "\n\nThe checks to run (only these):\n" + ("\n".join(f"- {c}" for c in chosen) or "None chosen.") +
            f"\n\nThe joining agent's report:\n{report_words(report)}")
    project = store.get_project(step["project_id"])
    with connect() as con:
        old = con.execute("select agent_id from subtasks where task_id = ?", (whole["id"],)).fetchone()
        if old:
            con.execute("update subtasks set state = 'Working', report = null where task_id = ?", (whole["id"],))
            con.execute("insert into messages (agent_id, sender, text, kind) values (?, 'owner', ?, 'reply')",
                        (old[0], "Check again.\n\n" + text))
            con.execute("update agents set state = 'Thinking', run = 'Running' where id = ?", (old[0],))
            con.execute("update tasks set state = 'Running' where id = ?", (whole["id"],))
            return old[0]
        agent_id = steps.add_subtask(con, whole["id"], 1, {"name": "Check the whole", "success": "Each line is Met.",
                                                           "requirements": success}, project, name="Whole checker")
        con.execute("update agents set mode = 'whole', role = 'Checks the whole step and changes nothing' where id = ?",
                    (agent_id,))
        con.execute("update subtasks set state = 'Working' where agent_id = ?", (agent_id,))
        con.execute("update messages set text = ? where agent_id = ?", (text, agent_id))
        con.execute("update tasks set state = 'Running' where id = ?", (whole["id"],))
    return agent_id


def whole_result(step_id: int) -> dict | None:
    whole = kind_task(step_id, "whole")
    if not whole or not whole["subtasks"] or not whole["subtasks"][0]["report"]:
        return None
    return whole["subtasks"][0]["report"]


def send_back_whole(step_id: int, reason: str) -> int:
    """The whole is sent back with a reason to the agent that joined the parts."""
    if not reason.strip():
        raise ValueError("Give a reason.")
    joined, whole = kind_task(step_id, "join"), kind_task(step_id, "whole")
    sub = joined["subtasks"][0]
    with connect() as con:
        con.execute("update tasks set state = 'Running', finished_at = null where id = ?", (joined["id"],))
        con.execute("update subtasks set state = 'Not started' where task_id = ?", (whole["id"],))
        con.execute("update subtasks set state = 'Working', reason = ? where id = ?", (reason.strip(), sub["id"]))
        con.execute("update agents set state = 'Thinking', run = 'Running' where id = ?", (sub["agent_id"],))
    store.add_message(sub["agent_id"], "owner", f"Sent back: {reason.strip()}", kind="reply")
    return sub["agent_id"]


def takers(task_id: int) -> dict:
    """Who can take a subtask over: the step's working agents and its councils."""
    step_id = store._level_row("task", task_id)["step_id"]
    with connect() as con:
        agents = [dict(r) for r in con.execute(
            "select a.id, a.name, a.role from agents a join tasks t on t.id = a.task_id where t.step_id = ?"
            " and a.mode in ('work', 'join') order by a.id", (step_id,))]
        councils = [dict(r) for r in con.execute(
            "select c.id, c.name from councils c join tasks t on t.id = c.task_id where t.step_id = ?", (step_id,))]
    return {"agents": agents, "councils": councils}


def change(subtask_id: int, agent_id: int | None = None, council_id: int | None = None,
           new_agent: str | None = None) -> int | None:
    """Give the subtask to another agent, a council, or a new agent. Whoever
    takes it over says it back first. Returns the agent, if one took it."""
    sub = subtask(subtask_id)
    if new_agent:
        project = store.get_project(store.project_of("task", sub["task_id"]))
        with connect() as con:
            agent_id = con.execute(
                "insert into agents (task_id, name, role, model, effort, mode, subtask_id) values (?, ?, ?, ?, ?, 'work', ?)",
                (sub["task_id"], new_agent.strip(), f"Works on {sub['name']}", project["model"], project["effort"],
                 subtask_id)).lastrowid
    if agent_id:
        with connect() as con:
            con.execute("update subtasks set agent_id = ?, council_id = null, state = 'Saying back' where id = ?",
                        (agent_id, subtask_id))
            con.execute("update agents set subtask_id = ?, mode = 'work', state = 'Thinking', run = 'Running'"
                        " where id = ?", (subtask_id, agent_id))
        store.add_message(agent_id, "owner", "You take over this subtask.\n\n" +
                          steps.subtask_message(sub, sub["requirements"]), kind="reply")
        return agent_id
    if council_id:
        _set(subtask_id, council_id=council_id, agent_id=None, state="Saying back")
    return None
