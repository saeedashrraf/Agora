"""What Agora remembers, and the few things it does to it.

Every function opens the data file, does one thing, and saves.
"""

import json
import re
import subprocess
from dataclasses import asdict
from pathlib import Path

from . import config, providers, say_back
from .db import connect


# ---------- the model list fetched from the provider

def save_models(models: list[providers.Model]) -> None:
    with connect() as con:
        con.execute(
            "insert into saved (key, value, saved_at) values ('models', ?, datetime('now'))"
            " on conflict(key) do update set value = excluded.value, saved_at = excluded.saved_at",
            (json.dumps([asdict(m) for m in models]),))


def saved_models() -> tuple[list[providers.Model], str | None]:
    """The last list fetched, and when it was fetched. Empty before the first fetch."""
    with connect() as con:
        row = con.execute("select value, saved_at from saved where key = 'models'").fetchone()
    if not row:
        return [], None
    return [providers.Model(**m) for m in json.loads(row["value"])], row["saved_at"]


def model_name(model_id: str) -> str:
    """The name to show for a stored model, e.g. Opus 5.5."""
    for model in saved_models()[0]:
        if model.id == model_id:
            return model.name
    return model_id


# ---------- projects

def list_projects() -> list[dict]:
    with connect() as con:
        rows = con.execute("select * from projects order by worked_at desc, id desc").fetchall()
        out = []
        for row in rows:
            project = dict(row)
            step = con.execute(
                "select * from steps where project_id = ? order by number desc limit 1",
                (row["id"],)).fetchone()
            project["step"] = dict(step) if step else None
            project["waiting"] = _waiting(con, "p.id = ?", row["id"])
            out.append(project)
        return out


def get_project(project_id: int) -> dict | None:
    with connect() as con:
        row = con.execute("select * from projects where id = ?", (project_id,)).fetchone()
        return dict(row) if row else None


def create_project(idea: str, model: str, limit_amount: float, limit_unit: str,
                   name: str = "", effort: str | None = None) -> dict:
    """Create the project, its folder, and its first step, Understanding, with
    the two fixed tasks and the first agent. Returns the ids the caller needs."""
    name = name.strip() or _name_from(idea)
    with connect() as con:
        cur = con.execute(
            "insert into projects (name, idea, model, effort, limit_amount, limit_unit, folder, owner)"
            " values (?, ?, ?, ?, ?, ?, '', ?)",
            (name, idea.strip(), model, effort, limit_amount, limit_unit, config.DEFAULT_USER))
        project_id = cur.lastrowid
        folder = config.home() / "projects" / f"{project_id}-{_slug(name)}"
        con.execute("update projects set folder = ? where id = ?", (str(folder), project_id))
        step_id = con.execute(
            "insert into steps (project_id, number, name) values (?, 1, 'Understanding')",
            (project_id,)).lastrowid
        con.execute(
            "insert into tasks (step_id, position, name, state) values (?, 1, 'Read the material', 'Done')",
            (step_id,))
        task_id = con.execute(
            "insert into tasks (step_id, position, name, state) values (?, 2, 'Say the idea back', 'Running')",
            (step_id,)).lastrowid
        agent_id = con.execute(
            "insert into agents (task_id, name, role, model, effort) values (?, 'Listener', ?, ?, ?)",
            (task_id, "Says the idea back and asks what is missing", model, effort)).lastrowid
        con.execute("insert into messages (agent_id, sender, text) values (?, 'owner', ?)",
                    (agent_id, say_back.first_message(idea.strip())))
    _start_folder(folder, name, idea)
    return {"project_id": project_id, "step_id": step_id, "agent_id": agent_id}


# ---------- steps, tasks, agents

def get_step(project_id: int, number: int) -> dict | None:
    with connect() as con:
        step = con.execute("select * from steps where project_id = ? and number = ?",
                           (project_id, number)).fetchone()
        if not step:
            return None
        out = dict(step)
        out["tasks"] = []
        for task in con.execute("select * from tasks where step_id = ? order by position",
                                (step["id"],)):
            item = dict(task)
            item["agents"] = [dict(a) for a in con.execute(
                "select * from agents where task_id = ? order by id", (task["id"],))]
            item["waiting"] = sum(1 for a in item["agents"] if a["state"] == "Asks you")
            out["tasks"].append(item)
        out["waiting"] = sum(t["waiting"] for t in out["tasks"])
        return out


def get_agent(agent_id: int) -> dict | None:
    with connect() as con:
        row = con.execute(
            "select a.*, t.name as task_name, t.id as task_id, s.id as step_id,"
            " s.number as step_number, s.name as step_name, s.state as step_state,"
            " p.id as project_id, p.name as project_name"
            " from agents a join tasks t on t.id = a.task_id"
            " join steps s on s.id = t.step_id join projects p on p.id = s.project_id"
            " where a.id = ?", (agent_id,)).fetchone()
        return dict(row) if row else None


def messages(agent_id: int) -> list[dict]:
    with connect() as con:
        return [dict(r) for r in con.execute(
            "select * from messages where agent_id = ? order by id", (agent_id,))]


def add_message(agent_id: int, sender: str, text: str) -> None:
    with connect() as con:
        con.execute("insert into messages (agent_id, sender, text) values (?, ?, ?)",
                    (agent_id, sender, text))
        con.execute(
            "update projects set worked_at = datetime('now') where id ="
            " (select s.project_id from agents a join tasks t on t.id = a.task_id"
            "  join steps s on s.id = t.step_id where a.id = ?)", (agent_id,))


def set_agent(agent_id: int, state: str, failure: str | None = None) -> None:
    with connect() as con:
        con.execute("update agents set state = ?, failure = ? where id = ?",
                    (state, failure, agent_id))


def add_spend(agent_id: int, tokens: int, money: float) -> None:
    with connect() as con:
        con.execute("update agents set spent_tokens = spent_tokens + ?, spent_money = spent_money + ?"
                    " where id = ?", (tokens, money, agent_id))
        con.execute(
            "update projects set spent_tokens = spent_tokens + ?, spent_money = spent_money + ?"
            " where id = (select s.project_id from agents a join tasks t on t.id = a.task_id"
            "  join steps s on s.id = t.step_id where a.id = ?)", (tokens, money, agent_id))


def thinking_agents() -> list[int]:
    """Agents that were in the middle of a turn. Used when Agora starts, so
    work that was cut off is taken up again. A paused or stopped agent is
    not taken up; its unanswered message waits for Resume."""
    with connect() as con:
        con.execute("update agents set state = 'Idle' where state = 'Thinking' and run != 'Running'")
        return [r["id"] for r in con.execute(
            "select id from agents where state = 'Thinking' and run = 'Running'")]


def latest_say_back(agent_id: int) -> say_back.SayBack | None:
    for message in reversed(messages(agent_id)):
        if message["sender"] == "agent":
            return say_back.read(message["text"])
    return None


# ---------- the levels, for the tree, the top bar and the cards

LEVELS = ("project", "step", "task", "agent")


def project_tree(project_id: int) -> dict | None:
    """The project with every step, each step's tasks, and each task's
    agents, with counts summed upwards."""
    with connect() as con:
        row = con.execute("select * from projects where id = ?", (project_id,)).fetchone()
        if not row:
            return None
        project = dict(row)
        project["steps"] = []
        for step_row in con.execute(
                "select * from steps where project_id = ? order by number", (project_id,)):
            step = dict(step_row)
            step["tasks"] = []
            for task_row in con.execute(
                    "select * from tasks where step_id = ? order by position", (step["id"],)):
                task = dict(task_row)
                task["agents"] = [dict(a) for a in con.execute(
                    "select * from agents where task_id = ? order by id", (task["id"],))]
                for agent in task["agents"]:
                    agent["waiting"] = 1 if agent["state"] == "Asks you" else 0
                task["waiting"] = sum(a["waiting"] for a in task["agents"])
                task["spent_money"] = sum(a["spent_money"] for a in task["agents"])
                task["working"] = sum(1 for a in task["agents"] if a["state"] == "Thinking")
                step["tasks"].append(task)
            step["agents"] = [a for t in step["tasks"] for a in t["agents"]]
            step["waiting"] = sum(t["waiting"] for t in step["tasks"])
            step["spent_money"] = sum(t["spent_money"] for t in step["tasks"])
            step["working"] = sum(t["working"] for t in step["tasks"])
            project["steps"].append(step)
        project["waiting"] = sum(s["waiting"] for s in project["steps"])
        project["current"] = project["steps"][-1] if project["steps"] else None
        return project


def agents_in(level: str, level_id: int) -> list[int]:
    """Every agent inside a level, the level itself included for an agent."""
    query = {
        "project": "select a.id from agents a join tasks t on t.id = a.task_id"
                   " join steps s on s.id = t.step_id where s.project_id = ?",
        "step": "select a.id from agents a join tasks t on t.id = a.task_id where t.step_id = ?",
        "task": "select id from agents where task_id = ?",
        "agent": "select id from agents where id = ?",
    }[level]
    with connect() as con:
        return [r[0] for r in con.execute(query, (level_id,))]


def project_of(level: str, level_id: int) -> int | None:
    query = {
        "project": "select id from projects where id = ?",
        "step": "select project_id from steps where id = ?",
        "task": "select s.project_id from tasks t join steps s on s.id = t.step_id where t.id = ?",
        "agent": "select s.project_id from agents a join tasks t on t.id = a.task_id"
                 " join steps s on s.id = t.step_id where a.id = ?",
    }[level]
    with connect() as con:
        row = con.execute(query, (level_id,)).fetchone()
        return row[0] if row else None


def set_run(level: str, level_id: int, run: str) -> list[int]:
    """Pause, stop or resume a level and everything inside it. Returns the
    agents it acted on."""
    assert level in LEVELS and run in ("Running", "Paused", "Stopped")
    with connect() as con:
        if level == "project":
            con.execute("update projects set state = ? where id = ? and state != 'Completed'",
                        (run, level_id))
            con.execute("update steps set run = ? where project_id = ?", (run, level_id))
            con.execute("update tasks set run = ? where step_id in"
                        " (select id from steps where project_id = ?)", (run, level_id))
        elif level == "step":
            con.execute("update steps set run = ? where id = ?", (run, level_id))
            con.execute("update tasks set run = ? where step_id = ?", (run, level_id))
        elif level == "task":
            con.execute("update tasks set run = ? where id = ?", (run, level_id))
    agents = agents_in(level, level_id)
    with connect() as con:
        con.executemany("update agents set run = ? where id = ?", [(run, a) for a in agents])
    if run == "Running":
        _run_up(agents)
    return agents


def _run_up(agent_ids: list[int]) -> None:
    """Something inside is running again, so every level above it runs too."""
    with connect() as con:
        for agent_id in agent_ids:
            con.execute("update agents set run = 'Running' where id = ?", (agent_id,))
            con.execute("update tasks set run = 'Running' where id ="
                        " (select task_id from agents where id = ?)", (agent_id,))
            con.execute("update steps set run = 'Running' where id = (select t.step_id from"
                        " agents a join tasks t on t.id = a.task_id where a.id = ?)", (agent_id,))
            con.execute("update projects set state = 'Running' where state in ('Paused', 'Stopped')"
                        " and id = (select s.project_id from agents a join tasks t on t.id = a.task_id"
                        " join steps s on s.id = t.step_id where a.id = ?)", (agent_id,))


def resume_agent(agent_id: int) -> None:
    """A reply to a paused or stopped agent starts it again, and the levels above it."""
    _run_up([agent_id])


def unanswered(agent_id: int) -> bool:
    """The last message is the owner's, so the agent owes an answer."""
    last = messages(agent_id)[-1:] or [None]
    return bool(last[0]) and last[0]["sender"] == "owner"


def take_back_prompt(agent_id: int) -> str | None:
    """After Stop: the call in flight is gone, so the message it was answering
    leaves the conversation and goes back to the send box."""
    with connect() as con:
        last = con.execute("select * from messages where agent_id = ? order by id desc limit 1",
                           (agent_id,)).fetchone()
        if not last or last["sender"] != "owner":
            return None
        con.execute("delete from messages where id = ?", (last["id"],))
        answered = con.execute("select count(*) from messages where agent_id = ? and sender = 'agent'",
                               (agent_id,)).fetchone()[0]
        con.execute("update agents set draft = ?, state = ? where id = ?",
                    (last["text"], "Asks you" if answered else "Idle", agent_id))
        return last["text"]


def clear_draft(agent_id: int) -> None:
    with connect() as con:
        con.execute("update agents set draft = null where id = ?", (agent_id,))


# ---------- confirming the understanding

def confirm_understanding(project_id: int) -> list[str]:
    """Save the understanding and the discussion behind it as two files in the
    project's folder, and mark the step confirmed. Returns the file names."""
    project = get_project(project_id)
    step = get_step(project_id, 1)
    agent = step["tasks"][1]["agents"][0]
    latest = latest_say_back(agent["id"])
    if latest is None:
        raise ValueError("The agent has not said the idea back yet.")

    docs = Path(project["folder"]) / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "understanding.md").write_text(say_back.as_markdown(latest), encoding="utf-8")

    who = {"owner": "The person", "agent": agent["name"]}
    lines = ["# Understanding: the discussion", "",
             "Every message, in order, exactly as it was sent or returned.", ""]
    for message in messages(agent["id"]):
        lines += [f"## {who[message['sender']]}, {message['created_at']}", "",
                  message["text"], ""]
    (docs / "understanding-discussion.md").write_text("\n".join(lines), encoding="utf-8")

    _git(project["folder"], "add", "docs")
    _git(project["folder"], "commit", "-q", "-m", "Confirm the understanding")
    with connect() as con:
        con.execute("update steps set state = 'Confirmed', confirmed_at = datetime('now')"
                    " where id = ?", (step["id"],))
        con.execute("update tasks set state = 'Done' where step_id = ?", (step["id"],))
        con.execute("update agents set state = 'Done' where id = ?", (agent["id"],))
    return ["docs/understanding.md", "docs/understanding-discussion.md"]


# ---------- small helpers

def _waiting(con, where: str, value) -> int:
    return con.execute(
        "select count(*) from agents a join tasks t on t.id = a.task_id"
        " join steps s on s.id = t.step_id join projects p on p.id = s.project_id"
        f" where a.state = 'Asks you' and {where}", (value,)).fetchone()[0]


def _name_from(idea: str) -> str:
    words = re.findall(r"[^\W_]+", idea)[:5]
    return " ".join(words).capitalize() or "New project"


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "project"


def _git(folder: str, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=Agora", "-c", "user.email=agora@localhost", *args],
        cwd=folder, check=True, capture_output=True)


def _start_folder(folder: Path, name: str, idea: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "README.md").write_text(f"# {name}\n\n{idea}\n", encoding="utf-8")
    _git(str(folder), "init", "-q")
    _git(str(folder), "add", "README.md")
    _git(str(folder), "commit", "-q", "-m", "Start the project")
