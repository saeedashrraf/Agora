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
        con.execute(
            "update projects set spent_tokens = spent_tokens + ?, spent_money = spent_money + ?"
            " where id = (select s.project_id from agents a join tasks t on t.id = a.task_id"
            "  join steps s on s.id = t.step_id where a.id = ?)", (tokens, money, agent_id))


def thinking_agents() -> list[int]:
    """Agents that were in the middle of a turn. Used when Agora starts, so
    work that was cut off is taken up again."""
    with connect() as con:
        return [r["id"] for r in con.execute("select id from agents where state = 'Thinking'")]


def latest_say_back(agent_id: int) -> say_back.SayBack | None:
    for message in reversed(messages(agent_id)):
        if message["sender"] == "agent":
            return say_back.read(message["text"])
    return None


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
