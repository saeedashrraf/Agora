"""A step's plan, finishing a step, and the options for the next one (slice 4).

Every step after Understanding starts with one task, Make the plan, whose agent,
the Planner, proposes the plan. Nothing else starts until the owner agrees it.
"""

import json
from pathlib import Path

from . import prompts, store
from .db import connect


def understanding(project: dict) -> str:
    found = Path(project["folder"], "docs", "understanding.md")
    return found.read_text(encoding="utf-8") if found.exists() else project["idea"]


def founded(project_id: int) -> str:
    """The project foundation, as an agent's first message holds it; empty while none is written."""
    from . import foundation
    words = foundation.words(project_id)
    return words + "\n\n" if words else ""


def start_step(project_id: int, name: str, goal: str) -> int:
    """A new step with its Make the plan task; the Planner starts at once,
    because the owner chose to start the step. Returns the step's number."""
    project = store.get_project(project_id)
    model, effort = project["model"], project["effort"]
    with connect() as con:
        number = con.execute("select coalesce(max(number), 0) + 1 from steps where project_id = ?",
                             (project_id,)).fetchone()[0]
        step_id = con.execute("insert into steps (project_id, number, name, goal) values (?, ?, ?, ?)",
                              (project_id, number, name.strip(), goal.strip())).lastrowid
        task_id = con.execute("insert into tasks (step_id, position, name, state, kind, goal)"
                              " values (?, 1, 'Make the plan', 'Running', 'plan', 'The owner agrees the plan.')",
                              (step_id,)).lastrowid
        agent_id = con.execute(
            "insert into agents (task_id, name, role, model, effort, mode) values (?, 'Planner', ?, ?, ?, 'plan')",
            (task_id, "Proposes the step's plan and changes it with you", model, effort)).lastrowid
        con.execute("insert into messages (agent_id, sender, text, kind) values (?, 'owner', ?, 'reply')",
                    (agent_id, f"The project, as understood:\n\n{understanding(project)}\n\n" + founded(project_id) +
                               f"This step: {name}\nEnd: {goal}\n\nPropose the plan."))
    if number > 1:                             # it follows other steps: the Herald writes its handover first
        from . import herald
        herald.ask(project_id, "step", step_id, name.strip())
    from . import past
    past.snapshot("step", step_id, f"Start of step {number}")
    return number


def plan_of(step: dict) -> dict | None:
    return json.loads(step["plan"]) if step.get("plan") else None


def proposed_of(step: dict) -> dict | None:
    return json.loads(step["proposed"]) if step.get("proposed") else None


def save_proposal(agent_id: int, text: str) -> bool:
    """The Planner's answer: a plan, or a change to it, that waits for the owner."""
    found = prompts.plan_in(text)
    if not found:
        return False
    agent = store.get_agent(agent_id)
    with connect() as con:
        con.execute("update steps set proposed = ? where id = ?", (json.dumps(found), agent["step_id"]))
    return True


def _who(text) -> str:
    return " ".join(str(text or "").split())[:60]


def laid_out(task: dict) -> dict:
    """A planned task with every subtask spelled out: who works on it, an agent
    or a council, by what name, and what it comes after. A task with no
    subtasks is worked on directly, as one subtask of its own name. Older
    plans gave only counts of agents and councils, and are read too."""
    council_task = task.get("by") == "council" or (not task.get("by") and task.get("councils") and not task.get("agents"))
    subs = [dict(s) for s in task.get("subtasks") or []]
    direct = not subs
    if direct:
        subs = [{"name": task["name"], "success": task.get("end", ""), "checks": [], "requirements": [],
                 "by": "council" if council_task else task.get("by"), "who": task.get("who") or task.get("council") or task.get("agent")}]
    names = [s["name"] for s in subs]
    for sub in subs:
        sub["by"] = "council" if sub.get("by") == "council" or (sub.get("by") not in ("agent", "agents") and council_task) else "agent"
        sub["who"] = _who(sub.get("who") or sub.get("agent") or (task.get("council") if sub["by"] == "council" else ""))
        sub["after"] = [a for a in sub.get("after") or [] if a in names and a != sub["name"]]
    return dict(task, subtasks=subs, direct=direct, after=list(task.get("after") or []))


def agree_plan(step_id: int, success: list[str], chosen: list[int]) -> tuple[list[int], list[int]]:
    """The owner agrees the proposed plan, with the success lines as edited and
    the checks chosen. Every task of the plan is listed; only the tasks and
    subtasks that come after no other start. A subtask is worked on by an
    agent, which first says it back, or by a council. With more than one work
    task, Join the parts and Check the whole are added. Returns the new agents,
    and the subtasks that need their council."""
    with connect() as con:
        step = dict(con.execute("select * from steps where id = ?", (step_id,)).fetchone())
    plan = proposed_of(step)
    if not plan:
        raise ValueError("There is no plan waiting for you.")
    plan["success"] = [s.strip() for s in success if s.strip()]
    plan["checks"] = [dict(c, chosen=i in chosen) for i, c in enumerate(plan.get("checks", []))]
    had = {t["name"] for t in (plan_of(step) or {}).get("tasks", [])}
    names = {t["name"] for t in plan.get("tasks", [])}
    with connect() as con:
        position = con.execute("select coalesce(max(position), 0) from tasks where step_id = ?",
                               (step_id,)).fetchone()[0]
        for task in plan.get("tasks", []):
            if task["name"] in had:
                continue          # a change adds what is new and keeps what is there
            position += 1
            after = [a for a in task.get("after") or [] if a in names and a != task["name"]]
            con.execute("insert into tasks (step_id, position, name, goal, state, kind, after, planned)"
                        " values (?, ?, ?, ?, 'Not started', 'work', ?, ?)",
                        (step_id, position, task["name"], task.get("end", ""), json.dumps(after), json.dumps(laid_out(task))))
        work = con.execute("select count(*) from tasks where step_id = ? and kind = 'work'", (step_id,)).fetchone()[0]
        kinds = {r[0] for r in con.execute("select kind from tasks where step_id = ?", (step_id,))}
        if work > 1 and "join" not in kinds:
            con.execute("insert into tasks (step_id, position, name, kind, goal) values (?, ?, 'Join the parts', 'join', ?)",
                        (step_id, position + 1, "The accepted parts are joined in the agreed way."))
            con.execute("insert into tasks (step_id, position, name, kind, goal) values (?, ?, 'Check the whole', 'whole', ?)",
                        (step_id, position + 2, "Each line of success is Met."))
        con.execute("update steps set plan = ?, proposed = null, success = ? where id = ?",
                    (json.dumps(plan), json.dumps(plan["success"]), step_id))
        con.execute("update tasks set state = 'Done', finished_at = datetime('now') where step_id = ? and kind = 'plan'",
                    (step_id,))
        con.execute("update agents set state = 'Done' where task_id in"
                    " (select id from tasks where step_id = ? and kind = 'plan')", (step_id,))
    return start_ready(step_id)


def waits_for(task: dict, done: set[str]) -> list[str]:
    """The tasks a planned task still waits for."""
    return [a for a in json.loads(task.get("after") or "[]") if a not in done]


def start_ready(step_id: int) -> tuple[list[int], list[int]]:
    """Start each planned task that waits for no other: its subtasks are listed,
    and those that come after no other start. A task that follows confirmed
    tasks gets a handover of its own. Returns the new agents, and the subtasks
    that need their council."""
    started, councils = [], []
    with connect() as con:
        rows = [dict(r) for r in con.execute("select * from tasks where step_id = ? and kind = 'work' order by position", (step_id,))]
        project_id = con.execute("select project_id from steps where id = ?", (step_id,)).fetchone()[0]
    done = {t["name"] for t in rows if t["state"] == "Done"}
    for row in rows:
        if row["state"] != "Not started" or not row.get("planned") or waits_for(row, done):
            continue
        planned = json.loads(row["planned"])
        follows = bool(json.loads(row.get("after") or "[]")) or bool(done)
        with connect() as con:
            con.execute("update tasks set state = 'Running', planned = null where id = ?", (row["id"],))
            for n, sub in enumerate(planned.get("subtasks", []), 1):
                reqs = [{"text": r, "met": False} for r in sub.get("requirements", [])]
                con.execute("insert into subtasks (task_id, position, name, success, checks, requirements, state, after, by, who, planned)"
                            " values (?, ?, ?, ?, ?, ?, 'Not started', ?, ?, ?, ?)",
                            (row["id"], n, sub["name"], sub.get("success", ""), json.dumps(sub.get("checks", [])), json.dumps(reqs),
                             json.dumps(sub.get("after") or []), sub.get("by") or "agent", sub.get("who") or "", json.dumps(sub)))
        if follows:                                # it follows confirmed tasks: the Herald writes its handover first
            from . import herald
            herald.ask(project_id, "task", row["id"], row["name"])
        more = start_ready_subtasks(row["id"])
        started += more[0]
        councils += more[1]
    return started, councils


def start_ready_subtasks(task_id: int) -> tuple[list[int], list[int]]:
    """Start each planned subtask of a task that waits for no other: an agent is
    made for it and says it back first, or it is returned for its council to be
    made. A subtask that follows accepted ones gets a handover of its own."""
    started, councils = [], []
    with connect() as con:
        rows = [dict(r) for r in con.execute("select * from subtasks where task_id = ? order by position", (task_id,))]
        project_id = con.execute("select s.project_id from tasks t join steps s on s.id = t.step_id where t.id = ?", (task_id,)).fetchone()[0]
    project = store.get_project(project_id)
    accepted = {s["name"] for s in rows if s["state"] == "Accepted"}
    taken = [s["who"] for s in rows if s["state"] != "Not started" and s["by"] != "council" and s["who"]]
    for row in rows:
        if row["state"] != "Not started" or not row.get("planned") or waits_for(row, accepted):
            continue
        follows = bool(json.loads(row.get("after") or "[]"))
        if row["by"] == "council":
            with connect() as con:
                con.execute("update subtasks set state = 'Working', planned = null where id = ?", (row["id"],))
            councils.append(row["id"])
        else:
            with connect() as con:
                started.append(staff_subtask(con, row, project, job_title(row["who"], taken)))
        if follows:                                # it follows accepted subtasks: the Herald writes its handover first
            from . import herald
            herald.ask(project_id, "subtask", row["id"], row["name"])
    return started, councils


def staff_subtask(con, row: dict, project: dict, name: str | None) -> int:
    """The agent that works on a listed subtask; its first message is the subtask, which it says back."""
    reqs = json.loads(row["requirements"]) if isinstance(row["requirements"], str) else row["requirements"]
    checks = json.loads(row["checks"]) if isinstance(row["checks"], str) else row["checks"]
    count = con.execute("select count(*) from agents a join tasks t on t.id = a.task_id where a.mode != 'herald' and t.step_id ="
                        " (select step_id from tasks where id = ?)", (row["task_id"],)).fetchone()[0]
    agent_id = con.execute(
        "insert into agents (task_id, name, role, model, effort, mode, subtask_id) values (?, ?, ?, ?, ?, 'work', ?)",
        (row["task_id"], name or f"Worker {count}", f"Works on {row['name']}", project["model"], project["effort"], row["id"])).lastrowid
    con.execute("update subtasks set agent_id = ?, state = 'Saying back', planned = null where id = ?", (agent_id, row["id"]))
    sub = {"name": row["name"], "success": row["success"], "checks": checks}
    con.execute("insert into messages (agent_id, sender, text, kind) values (?, 'owner', ?, 'reply')",
                (agent_id, subtask_message(sub, reqs) + "\n\n" + context_of(row["task_id"])))
    return agent_id


def job_title(given: str | None, taken: list[str]) -> str | None:
    """The agent's name as the plan gives it, a job title; a second one of the same title gets a number."""
    title = " ".join(str(given or "").split())[:40]
    if not title:
        return None
    taken.append(title)
    return title if taken.count(title) == 1 else f"{title} {taken.count(title)}"


def council_question(subtask_id: int) -> tuple[int, str, str]:
    """For a subtask a council works on: its task, what the council is asked, and the name the plan gave it."""
    with connect() as con:
        sub = dict(con.execute("select * from subtasks where id = ?", (subtask_id,)).fetchone())
        task = dict(con.execute("select * from tasks where id = ?", (sub["task_id"],)).fetchone())
    reqs = [r["text"] for r in json.loads(sub["requirements"] or "[]")]
    question = f"{sub['name']}. Decide: {sub['success'] or task['goal'] or sub['name']}"
    if reqs:
        question += "\n\nIt must hold:\n" + "\n".join(f"- {r}" for r in reqs)
    return task["id"], question, sub["who"] or ""


def add_subtask(con, task_id: int, position: int, sub: dict, project: dict, name: str | None = None) -> int:
    """A subtask and the agent that works on it. The agent's first message is
    the subtask; it says it back before it works. Returns the agent's id."""
    reqs = [{"text": r, "met": False} for r in sub.get("requirements", [])]
    sub_id = con.execute("insert into subtasks (task_id, position, name, success, checks, requirements, state)"
                         " values (?, ?, ?, ?, ?, ?, 'Saying back')",
                         (task_id, position, sub["name"], sub.get("success", ""),
                          json.dumps(sub.get("checks", [])), json.dumps(reqs))).lastrowid
    count = con.execute("select count(*) from agents a join tasks t on t.id = a.task_id where t.step_id ="
                        " (select step_id from tasks where id = ?)", (task_id,)).fetchone()[0]
    agent_id = con.execute(
        "insert into agents (task_id, name, role, model, effort, mode, subtask_id) values (?, ?, ?, ?, ?, 'work', ?)",
        (task_id, name or f"Worker {count}", f"Works on {sub['name']}", project["model"], project["effort"],
         sub_id)).lastrowid
    con.execute("update subtasks set agent_id = ? where id = ?", (agent_id, sub_id))
    con.execute("insert into messages (agent_id, sender, text, kind) values (?, 'owner', ?, 'reply')",
                (agent_id, subtask_message(sub, reqs) + "\n\n" + context_of(task_id)))
    return agent_id


def context_of(task_id: int) -> str:
    """Where a subtask sits: the project as understood, its step and its task."""
    with connect() as con:
        row = con.execute("select t.name task, t.goal task_goal, s.name step, s.goal step_goal, s.project_id from tasks t"
                          " join steps s on s.id = t.step_id where t.id = ?", (task_id,)).fetchone()
    return (f"The project, as understood:\n{understanding(store.get_project(row['project_id']))}\n\n" + founded(row["project_id"]) +
            f"The step: {row['step']}. End: {row['step_goal'] or 'not said'}\n"
            f"The task: {row['task']}. End: {row['task_goal'] or 'not said'}")


def subtask_message(sub: dict, reqs: list[dict]) -> str:
    lines = [sub["name"], "", f"Success: {sub.get('success', '')}", "", "Requirements:"]
    lines += [f"{n}. {r['text']}" for n, r in enumerate(reqs, 1)] or ["None listed."]
    if sub.get("checks"):
        lines += ["", "Success checks:"] + [f"- {c}" for c in sub["checks"]]
    return "\n".join(lines) + "\n\nSay the subtask back first."


def add_task(step_id: int, name: str, goal: str) -> int:
    with connect() as con:
        position = con.execute("select coalesce(max(position), 0) + 1 from tasks where step_id = ?",
                               (step_id,)).fetchone()[0]
        task_id = con.execute("insert into tasks (step_id, position, name, goal, added_by, kind)"
                              " values (?, ?, ?, ?, 'You', 'work')", (step_id, position, name.strip(), goal.strip())).lastrowid
        con.execute("update steps set not_yet = 0 where id = ?", (step_id,))
        follows = con.execute("select 1 from tasks where step_id = ? and kind = 'work' and state = 'Done'", (step_id,)).fetchone()
        project_id = con.execute("select project_id from steps where id = ?", (step_id,)).fetchone()[0]
    if follows:                                # it follows confirmed tasks: the Herald writes its handover
        from . import herald
        herald.ask(project_id, "task", task_id, name.strip())
    return task_id


def open_tasks(step_id: int) -> list[str]:
    with connect() as con:
        return [r[0] for r in con.execute("select name from tasks where step_id = ? and state != 'Done'", (step_id,))]


def ready_to_finish(step: dict) -> bool:
    """Every task is done and the step is not finished: Agora asks the owner."""
    return step["state"] != "Finished" and bool(step["tasks"]) and not open_tasks(step["id"]) \
        and not step.get("not_yet")


def not_yet(step_id: int) -> None:
    with connect() as con:
        con.execute("update steps set not_yet = 1 where id = ?", (step_id,))


def finish_step(step_id: int) -> list[str]:
    """Close the step and write its result and its discussion as two files.
    Refused while a task is open. Returns the two files' paths."""
    left = open_tasks(step_id)
    if left:
        raise ValueError("A step cannot be finished while a task is open: " + ", ".join(left))
    with connect() as con:
        step = dict(con.execute("select * from steps where id = ?", (step_id,)).fetchone())
    project = store.get_project(step["project_id"])
    full = store.get_step(project["id"], step["number"])
    n = step["number"]
    result = [f"# Step {n}: {step['name']}, the result", ""]
    if step.get("goal"):
        result += [f"End: {step['goal']}", ""]
    for line in json.loads(step["success"] or "[]"):
        result.append(f"- Success: {line}")
    if n == 1:
        result += ["", "## The understanding, as confirmed", "", understanding(project)]
    for task in full["tasks"]:
        result += ["", f"## {task['name']}", "", task.get("goal") or ""]
        for sub in subtasks_of(task["id"]):
            summary = (json.loads(sub["report"]).get("summary") if sub["report"] else "") or ""
            result.append(f"- {sub['name']}: {sub['state']}. {summary}")
    discussion = [f"# Step {n}: {step['name']}, the discussion", "",
                  "Every message, in order, exactly as it was sent or returned.", ""]
    for task in full["tasks"]:
        for agent in task["agents"]:
            discussion += [f"## {task['name']}: {agent['name']}", ""]
            for m in store.messages(agent["id"]):
                who = agent["name"] if m["sender"] == "agent" else "The person"
                discussion += [f"### {who}, {m['created_at']}", "", m["text"], ""]
    docs = Path(project["folder"], "docs")
    docs.mkdir(parents=True, exist_ok=True)
    paths = [f"docs/step-{n}-result.md", f"docs/step-{n}-discussion.md"]
    Path(project["folder"], paths[0]).write_text("\n".join(result) + "\n", encoding="utf-8")
    Path(project["folder"], paths[1]).write_text("\n".join(discussion) + "\n", encoding="utf-8")
    from . import repo
    repo.commit(project["id"], f"Finish step {n}", "Agora", paths=paths)
    with connect() as con:
        con.execute("update steps set state = 'Finished', finished_at = datetime('now') where id = ?", (step_id,))
    return paths


def subtasks_of(task_id: int) -> list[dict]:
    with connect() as con:
        out = [dict(r) for r in con.execute("select * from subtasks where task_id = ? order by position", (task_id,))]
    for sub in out:
        sub["requirements"] = json.loads(sub["requirements"])
        sub["checks"] = json.loads(sub["checks"])
    return out


def options_of(step: dict) -> list[dict]:
    return json.loads(step["options"]) if step.get("options") else []


def save_options(step_id: int, text: str) -> None:
    found = [o for o in prompts.parse(text).get("options", []) if o.get("name")]
    with connect() as con:
        con.execute("update steps set options = ? where id = ?", (json.dumps(found), step_id))


def finish_project(project_id: int) -> None:
    with connect() as con:
        con.execute("update projects set state = 'Completed', paused_reason = null where id = ?", (project_id,))
