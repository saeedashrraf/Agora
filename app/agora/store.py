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
    """Keep the fetched list, and fill the price table from it. A price the
    owner edited is left as the owner set it."""
    with connect() as con:
        con.execute(
            "insert into saved (key, value, saved_at) values ('models', ?, datetime('now'))"
            " on conflict(key) do update set value = excluded.value, saved_at = excluded.saved_at",
            (json.dumps([asdict(m) for m in models]),))
        for model in models:
            found = providers.prices_in(model.about)
            if not found:
                continue
            con.execute(
                "insert into prices (model_id, name, input_per_m, output_per_m) values (?, ?, ?, ?)"
                " on conflict(model_id) do update set name = excluded.name,"
                " input_per_m = case when prices.edited then prices.input_per_m else excluded.input_per_m end,"
                " output_per_m = case when prices.edited then prices.output_per_m else excluded.output_per_m end",
                (model.id, model.name, *found))


def find_model(model_id: str) -> providers.Model | None:
    return next((m for m in saved_models()[0] if m.id == model_id), None)


def prices() -> list[dict]:
    with connect() as con:
        return [dict(r) for r in con.execute("select * from prices order by name")]


def price_of(model_id: str) -> tuple[float, float]:
    """Dollars per million tokens in and out. Unknown models cost nothing,
    and Settings for all projects shows them so the owner can set a price."""
    found = prices_for(model_id)
    return (found["input_per_m"], found["output_per_m"]) if found else (0.0, 0.0)


def prices_for(model_id: str) -> dict | None:
    with connect() as con:
        row = con.execute("select * from prices where model_id = ?", (model_id,)).fetchone()
    return dict(row) if row else None


def save_published_prices(published: dict[str, dict]) -> int:
    """Put the provider's published prices in the table, for every model in
    the fetched list. A price the owner changed is left as the owner set it.
    Returns how many models got a price."""
    count = 0
    models = saved_models()[0]   # read before the write opens, or the two would wait on each other
    with connect() as con:
        for model in models:
            found = published.get(model.name)
            if not found:
                continue
            count += 1
            con.execute(
                "insert into prices (model_id, name, input_per_m, output_per_m, cache_write_per_m, cache_read_per_m)"
                " values (?, ?, ?, ?, ?, ?) on conflict(model_id) do update set name = excluded.name,"
                " input_per_m = case when prices.edited then prices.input_per_m else excluded.input_per_m end,"
                " output_per_m = case when prices.edited then prices.output_per_m else excluded.output_per_m end,"
                " cache_write_per_m = case when prices.edited then prices.cache_write_per_m else excluded.cache_write_per_m end,"
                " cache_read_per_m = case when prices.edited then prices.cache_read_per_m else excluded.cache_read_per_m end",
                (model.id, model.name, found["input_per_m"], found["output_per_m"],
                 found["cache_write_per_m"], found["cache_read_per_m"]))
        con.execute(
            "insert into saved (key, value, saved_at) values ('prices', ?, datetime('now'))"
            " on conflict(key) do update set value = excluded.value, saved_at = excluded.saved_at",
            (json.dumps({"source": providers.CLAUDE_PRICES_URL, "models": count}),))
    return count


def prices_checked() -> tuple[dict | None, str | None]:
    with connect() as con:
        row = con.execute("select value, saved_at from saved where key = 'prices'").fetchone()
    return (json.loads(row["value"]), row["saved_at"]) if row else (None, None)


def models_without_price() -> list[str]:
    priced = {p["model_id"] for p in prices()}
    return [m.name for m in saved_models()[0] if m.id not in priced]


def set_price(model_id: str, input_per_m: float, output_per_m: float) -> None:
    """The owner's own price. Its cache prices keep their share of the input
    price; a model with no price yet gets the usual cache shares."""
    model = find_model(model_id)
    with connect() as con:
        row = con.execute("select * from prices where model_id = ?", (model_id,)).fetchone()
        if row and row["input_per_m"] and row["cache_write_per_m"] is not None:
            write = row["cache_write_per_m"] / row["input_per_m"] * input_per_m
            read = row["cache_read_per_m"] / row["input_per_m"] * input_per_m
        else:
            write, read = input_per_m * 1.25, input_per_m * 0.1
        con.execute(
            "insert into prices (model_id, name, input_per_m, output_per_m, cache_write_per_m, cache_read_per_m, edited)"
            " values (?, ?, ?, ?, ?, ?, 1) on conflict(model_id) do update set input_per_m = excluded.input_per_m,"
            " output_per_m = excluded.output_per_m, cache_write_per_m = excluded.cache_write_per_m,"
            " cache_read_per_m = excluded.cache_read_per_m, edited = 1",
            (model_id, model.name if model else model_id, input_per_m, output_per_m, write, read))


def last_used_model() -> str | None:
    """The model of the newest project, to open the price card on."""
    with connect() as con:
        row = con.execute("select model from projects order by id desc limit 1").fetchone()
    return row["model"] if row else None


def save_usage(usage: dict) -> None:
    with connect() as con:
        con.execute(
            "insert into saved (key, value, saved_at) values ('usage', ?, datetime('now'))"
            " on conflict(key) do update set value = excluded.value, saved_at = excluded.saved_at",
            (json.dumps(usage),))


def saved_usage() -> tuple[dict | None, str | None]:
    with connect() as con:
        row = con.execute("select value, saved_at from saved where key = 'usage'").fetchone()
    return (json.loads(row["value"]), row["saved_at"]) if row else (None, None)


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
                   name: str = "", effort: str | None = None,
                   files: list[tuple[str, bytes]] = (), links: list[str] = ()) -> dict:
    """Create the project, its folder, and its first step, Understanding, with
    the two fixed tasks and the first agent. Attached files go into the
    folder's material/. Returns the ids the caller needs."""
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
            "insert into tasks (step_id, position, name, state, kind) values (?, 1, 'Read the material', 'Done', 'understand')",
            (step_id,))
        task_id = con.execute(
            "insert into tasks (step_id, position, name, state, kind) values (?, 2, 'Say the idea back', 'Running', 'understand')",
            (step_id,)).lastrowid
        agent_id = con.execute(
            "insert into agents (task_id, name, role, model, effort) values (?, 'Listener', ?, ?, ?)",
            (task_id, "Says the idea back and asks what is missing", model, effort)).lastrowid
    _start_folder(folder, name, idea)
    paths = add_material(project_id, files, links, commit_message="Attach the material")
    with connect() as con:
        con.execute("insert into messages (agent_id, sender, text, kind) values (?, 'owner', ?, 'reply')",
                    (agent_id, say_back.first_message(idea.strip(), paths, list(links))))
    herald_of(project_id)                    # every project has its Herald from the start
    return {"project_id": project_id, "step_id": step_id, "agent_id": agent_id}


# ---------- material: files and links given to the agents

def add_material(project_id: int, files: list[tuple[str, bytes]], links: list[str],
                 commit_message: str = "Add material") -> list[str]:
    """Save files into the project folder's material/ and note links. Returns
    the files' paths in the folder."""
    project = get_project(project_id)
    folder = Path(project["folder"])
    paths = []
    for original, content in files:
        if not original:
            continue
        safe = re.sub(r"[^\w.\- ]+", "_", Path(original).name).strip() or "file"
        target = folder / "material" / safe
        target.parent.mkdir(parents=True, exist_ok=True)
        stem, n = target.stem, 2
        while target.exists():
            target = target.with_name(f"{stem}-{n}{target.suffix}")
            n += 1
        target.write_bytes(content)
        paths.append(f"material/{target.name}")
    with connect() as con:
        for path in paths:
            con.execute("insert into material (project_id, kind, name, target) values (?, 'file', ?, ?)",
                        (project_id, Path(path).name, path))
        for link in links:
            con.execute("insert into material (project_id, kind, name, target) values (?, 'link', ?, ?)",
                        (project_id, link, link))
    if paths:
        _git(str(folder), "add", "material")
        _git(str(folder), "commit", "-q", "-m", commit_message)
    return paths


def material(project_id: int) -> list[dict]:
    with connect() as con:
        return [dict(r) for r in con.execute(
            "select * from material where project_id = ? order by id", (project_id,))]


def material_file(project_id: int, path: str) -> Path | None:
    """A file inside the project's folder, or None for anything outside it."""
    project = get_project(project_id)
    if not project:
        return None
    folder = Path(project["folder"]).resolve()
    target = (folder / path).resolve()
    if folder not in target.parents or not target.is_file() or ".git" in target.parts:
        return None
    return target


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
                "select * from agents where task_id = ? and mode != 'herald' order by id", (task["id"],))]
            item["waiting"] = sum(1 for a in item["agents"] if a["state"] == "Asks you")
            out["tasks"].append(item)
        out["waiting"] = sum(t["waiting"] for t in out["tasks"])
        return out


def get_agent(agent_id: int) -> dict | None:
    with connect() as con:
        row = con.execute(
            "select a.*, t.name as task_name, t.id as task_id, s.id as step_id,"
            " s.number as step_number, s.name as step_name, s.state as step_state,"
            " p.id as project_id, p.name as project_name, p.folder as project_folder,"
            " t.paused_reason as task_reason, s.paused_reason as step_reason, p.paused_reason as project_reason"
            " from agents a join tasks t on t.id = a.task_id"
            " join steps s on s.id = t.step_id join projects p on p.id = s.project_id"
            " where a.id = ?", (agent_id,)).fetchone()
        if not row:
            return None
        agent = dict(row)
        agent["held"] = "limit reached" in (agent["paused_reason"], agent["task_reason"],
                                            agent["step_reason"], agent["project_reason"])
        return agent


def messages(agent_id: int) -> list[dict]:
    """The conversation on the agent's open path, without what went to Deleted."""
    with connect() as con:
        out = [dict(r) for r in con.execute(
            "select * from messages where agent_id = ? and hidden = 0 and path_id ="
            " (select path_id from agents where id = ?) order by id", (agent_id, agent_id))]
    for message in out:
        message["looked_up"] = json.loads(message["looked_up"]) if message.get("looked_up") else []
        message["steps"] = json.loads(message["steps"]) if message.get("steps") else []
    return out


def add_message(agent_id: int, sender: str, text: str, kind: str | None = None,
                looked_up: list[dict] | None = None) -> int:
    with connect() as con:
        message_id = con.execute(
            "insert into messages (agent_id, sender, text, kind, looked_up, path_id)"
            " values (?, ?, ?, ?, ?, (select path_id from agents where id = ?))",
            (agent_id, sender, text, kind, json.dumps(looked_up) if looked_up else None, agent_id)).lastrowid
        con.execute(
            "update projects set worked_at = strftime('%Y-%m-%d %H:%M:%f', 'now') where id ="
            " (select s.project_id from agents a join tasks t on t.id = a.task_id"
            "  join steps s on s.id = t.step_id where a.id = ?)", (agent_id,))
    return message_id


def set_agent(agent_id: int, state: str, failure: str | None = None) -> None:
    with connect() as con:
        con.execute("update agents set state = ?, failure = ? where id = ?",
                    (state, failure, agent_id))


def add_spend(agent_id: int, reply: "providers.Reply", conversation_id: int = 0) -> None:
    """Count a call: its tokens, and its money at the price table's prices.
    Each call is also kept by itself, in its four parts, so the owner can see
    what a turn cost. Without the model's own cache prices, the cache is priced
    at 1.25 times the input price to write and 0.1 times to read."""
    agent = get_agent(agent_id)
    found = prices_for(agent["model"]) or {}
    per_in, per_out = found.get("input_per_m", 0.0), found.get("output_per_m", 0.0)
    write = found.get("cache_write_per_m")
    read = found.get("cache_read_per_m")
    parts = (reply.tokens_in * per_in / 1e6, reply.cache_write * (per_in * 1.25 if write is None else write) / 1e6,
             reply.cache_read * (per_in * 0.1 if read is None else read) / 1e6, reply.tokens_out * per_out / 1e6)
    money, tokens = sum(parts), reply.tokens
    with connect() as con:
        con.execute("update agents set spent_tokens = spent_tokens + ?, spent_money = spent_money + ?"
                    " where id = ?", (tokens, money, agent_id))
        con.execute("update projects set spent_tokens = spent_tokens + ?, spent_money = spent_money + ?"
                    " where id = ?", (tokens, money, agent["project_id"]))
        con.execute("insert into calls (agent_id, project_id, conversation_id, model, session, sent, tokens_in, cache_write,"
                    " cache_read, tokens_out, money_in, money_write, money_read, money_out, thinking)"
                    " values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (agent_id, agent["project_id"], conversation_id, agent["model"], getattr(reply, "kept", "") or "",
                     getattr(reply, "carried", 0), reply.tokens_in, reply.cache_write, reply.cache_read, reply.tokens_out, *parts,
                     getattr(reply, "thinking", "") or None))


def link_calls(agent_id: int, conversation_id: int = 0, message_id: int | None = None, talk_id: int | None = None) -> None:
    """The agent's calls not yet tied to a message belong to this one."""
    with connect() as con:
        con.execute("update calls set message_id = ?, talk_id = ? where agent_id = ? and conversation_id = ?"
                    " and message_id is null and talk_id is null", (message_id, talk_id, agent_id, conversation_id))


PARTS = ("tokens_in", "cache_write", "cache_read", "tokens_out", "money_in", "money_write", "money_read", "money_out")


def costs(agent_id: int | None = None, council_id: int | None = None) -> dict[int, dict]:
    """What each message cost, by message id (an agent's) or turn id (a council's):
    the calls of that turn and the agent's calls so far in that conversation, each
    in four parts: new input, cache written, cache read, output."""
    with connect() as con:
        rows = con.execute("select * from calls where agent_id = ? order by id", (agent_id,)).fetchall() if agent_id else \
            con.execute("select c.* from calls c join agents a on a.id = c.agent_id where a.council_id = ? order by c.id",
                        (council_id,)).fetchall()
    out, running = {}, {}
    for row in rows:
        so_far = running.setdefault((row["agent_id"], row["conversation_id"]), dict.fromkeys(PARTS, 0))
        for part in PARTS:
            so_far[part] += row[part]
        key = row["message_id"] if agent_id else row["talk_id"]
        if key is None:
            continue
        mine = out.setdefault(key, {"turn": dict.fromkeys(PARTS, 0), "calls": 0})
        for part in PARTS:
            mine["turn"][part] += row[part]
        mine.update(so_far=dict(so_far), calls=mine["calls"] + 1, session=row["session"], sent=row["sent"])
    for cost in out.values():
        for which in ("turn", "so_far"):
            cost[which]["money"] = sum(cost[which][p] for p in PARTS[4:])
            cost[which]["tokens"] = sum(cost[which][p] for p in PARTS[:4])
    return out


def thinking_agents() -> list[int]:
    """Agents that were in the middle of a turn. Used when Agora starts, so
    work that was cut off is taken up again. A paused or stopped agent is
    not taken up; its unanswered message waits for Resume."""
    with connect() as con:
        con.execute("update agents set state = 'Thinking' where state = 'Queued'")
        con.execute("update agents set state = 'Idle' where state = 'Thinking' and run != 'Running'")
        return [r["id"] for r in con.execute(
            "select id from agents where state = 'Thinking' and run = 'Running' and mode not in ('member', 'moderator')")]


def latest_say_back(agent_id: int) -> say_back.SayBack | None:
    """The agent's last say-back, passing over replies that only explained one line."""
    for message in reversed(messages(agent_id)):
        if message["sender"] == "agent":
            said = say_back.read(message["text"])
            if said.is_say_back or not said.readable:
                return said
    return None


# ---------- the levels, for the tree, the top bar and the cards

LEVELS = ("project", "step", "task", "council", "agent")


def project_tree(project_id: int) -> dict | None:
    """The project with every step, each step's tasks, each task's councils
    and agents, with counts and spend summed upwards."""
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
                    "select * from agents where task_id = ? and mode != 'herald' order by id", (task["id"],))]
                for agent in task["agents"]:
                    agent["waiting"] = 1 if agent["state"] == "Asks you" else 0
                task["councils"] = []
                for council_row in con.execute("select * from councils where task_id = ? order by id",
                                               (task["id"],)):
                    council = dict(council_row)
                    council["members"] = [a for a in task["agents"] if a["council_id"] == council["id"]]
                    _sum_up(council, council["members"])
                    task["councils"].append(council)
                task["alone"] = [a for a in task["agents"] if not a["council_id"]]
                _sum_up(task, task["agents"])
                step["tasks"].append(task)
            step["agents"] = [a for t in step["tasks"] for a in t["agents"]]
            step["councils"] = [c for t in step["tasks"] for c in t["councils"]]
            _sum_up(step, step["tasks"])
            project["steps"].append(step)
        herald = con.execute("select a.* from agents a join tasks t on t.id = a.task_id join steps s on s.id = t.step_id"
                             " where s.project_id = ? and a.mode = 'herald'", (project_id,)).fetchone()
        project["herald"] = dict(herald) if herald else None
        if herald:                                  # what the Herald waits on the owner for
            project["herald"]["waiting"] = con.execute(
                "select count(*) from handovers where project_id = ? and state in ('Draft', 'Asks you')", (project_id,)).fetchone()[0]
        changes = con.execute("select count(*) from foundation_changes where project_id = ? and state = 'Waiting'", (project_id,)).fetchone()[0]
        if changes and project["steps"]:            # changes proposed to the foundation wait in Understanding
            project["steps"][0]["waiting"] += changes
        project["waiting"] = sum(s["waiting"] for s in project["steps"]) + (project["herald"]["waiting"] if herald else 0)
        project["current"] = project["steps"][-1] if project["steps"] else None
        _mark_held(project)
        return project


def _mark_held(project: dict) -> None:
    """Everything under a level whose limit is reached is held by it."""
    held_p = project.get("paused_reason") == "limit reached"
    for step in project["steps"]:
        held_s = held_p or step.get("paused_reason") == "limit reached"
        step["held"] = held_s
        for task in step["tasks"]:
            held_t = held_s or task.get("paused_reason") == "limit reached"
            task["held"] = held_t
            for agent in task["agents"]:
                agent["held"] = held_t or agent.get("paused_reason") == "limit reached"


def _sum_up(level: dict, parts: list[dict]) -> None:
    level["waiting"] = sum(p["waiting"] for p in parts)
    level["spent_money"] = sum(p["spent_money"] for p in parts)
    level["spent_tokens"] = sum(p["spent_tokens"] for p in parts)
    level["working"] = sum(p.get("working", 1 if p.get("state") == "Thinking" else 0) for p in parts)


def agents_in(level: str, level_id: int) -> list[int]:
    """Every agent inside a level, the level itself included for an agent."""
    query = {
        "project": "select a.id from agents a join tasks t on t.id = a.task_id"
                   " join steps s on s.id = t.step_id where s.project_id = ?",
        "step": "select a.id from agents a join tasks t on t.id = a.task_id where t.step_id = ?",
        "task": "select id from agents where task_id = ?",
        "council": "select id from agents where council_id = ?",
        "agent": "select id from agents where id = ?",
    }[level]
    with connect() as con:
        return [r[0] for r in con.execute(query, (level_id,))]


def councils_in(level: str, level_id: int) -> list[int]:
    query = {
        "project": "select c.id from councils c join tasks t on t.id = c.task_id join steps s on s.id = t.step_id"
                   " where s.project_id = ?",
        "step": "select c.id from councils c join tasks t on t.id = c.task_id where t.step_id = ?",
        "task": "select id from councils where task_id = ?",
        "council": "select id from councils where id = ?",
        "agent": "select council_id from agents where id = ? and council_id is not null",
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
        "council": "select s.project_id from councils c join tasks t on t.id = c.task_id"
                   " join steps s on s.id = t.step_id where c.id = ?",
    }[level]
    with connect() as con:
        row = con.execute(query, (level_id,)).fetchone()
        return row[0] if row else None


def set_run(level: str, level_id: int, run: str, reason: str | None = None) -> list[int]:
    """Pause, stop or resume a level and everything inside it. Returns the
    agents it acted on. reason is kept on the level itself, e.g. 'limit reached'."""
    assert level in LEVELS and run in ("Running", "Paused", "Stopped")
    with connect() as con:
        if level == "project":
            con.execute("update projects set state = ?, paused_reason = ? where id = ? and state != 'Completed'",
                        (run, reason, level_id))
            con.execute("update steps set run = ?, paused_reason = null where project_id = ?", (run, level_id))
            con.execute("update tasks set run = ?, paused_reason = null where step_id in"
                        " (select id from steps where project_id = ?)", (run, level_id))
        elif level == "step":
            con.execute("update steps set run = ?, paused_reason = ? where id = ?", (run, reason, level_id))
            con.execute("update tasks set run = ?, paused_reason = null where step_id = ?", (run, level_id))
        elif level == "task":
            con.execute("update tasks set run = ?, paused_reason = ? where id = ?", (run, reason, level_id))
        for council_id in councils_in(level, level_id):
            con.execute("update councils set run = ? where id = ?", (run, council_id))
    agents = agents_in(level, level_id)
    with connect() as con:
        con.executemany("update agents set run = ?, paused_reason = ? where id = ?",
                        [(run, reason if level == "agent" else None, a) for a in agents])
    if run == "Running":
        _run_up(agents)
    return agents


def _run_up(agent_ids: list[int]) -> None:
    """Something inside is running again, so every level above it runs too."""
    with connect() as con:
        for agent_id in agent_ids:
            con.execute("update agents set run = 'Running', paused_reason = null where id = ?", (agent_id,))
            con.execute("update tasks set run = 'Running', paused_reason = null where id ="
                        " (select task_id from agents where id = ?)", (agent_id,))
            con.execute("update steps set run = 'Running', paused_reason = null where id = (select t.step_id from"
                        " agents a join tasks t on t.id = a.task_id where a.id = ?)", (agent_id,))
            con.execute("update projects set state = 'Running', paused_reason = null where state in ('Paused', 'Stopped')"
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


# ---------- spend limits: a level with no limit counts toward the one above

def _level_row(level: str, level_id: int) -> dict | None:
    table = {"project": "projects", "step": "steps", "task": "tasks", "agent": "agents", "council": "councils"}[level]
    with connect() as con:
        row = con.execute(f"select * from {table} where id = ?", (level_id,)).fetchone()
    return dict(row) if row else None


def spent(level: str, level_id: int) -> tuple[float, int]:
    """Money and tokens spent inside a level."""
    if level == "project":
        row = _level_row("project", level_id)
        return row["spent_money"], row["spent_tokens"]
    where = {"step": "t.step_id = ?", "task": "a.task_id = ?", "agent": "a.id = ?", "council": "a.council_id = ?"}[level]
    with connect() as con:
        row = con.execute("select coalesce(sum(a.spent_money), 0), coalesce(sum(a.spent_tokens), 0)"
                          f" from agents a join tasks t on t.id = a.task_id where {where}",
                          (level_id,)).fetchone()
    return row[0], row[1]


def chain(agent_id: int) -> list[tuple[str, int]]:
    """The agent and every level above it, nearest first."""
    agent = get_agent(agent_id)
    council = [("council", agent["council_id"])] if agent.get("council_id") else []
    return [("agent", agent_id), *council, ("task", agent["task_id"]), ("step", agent["step_id"]),
            ("project", agent["project_id"])]


def limit_reached(agent_id: int) -> tuple[str, int] | None:
    """The nearest level, from the agent up, whose own limit is reached."""
    for level, level_id in chain(agent_id):
        row = _level_row(level, level_id)
        if not row or not row.get("limit_amount"):
            continue
        money, tokens = spent(level, level_id)
        used = money if row["limit_unit"] == "money" else tokens
        if used >= row["limit_amount"]:
            return level, level_id
    return None


# ---------- settings on each level

def save_settings(level: str, level_id: int, limit_amount: float | None, limit_unit: str,
                  model: str | None, effort: str | None, name: str | None = None) -> None:
    """A level's own spend limit and the model and effort its new agents start
    with. None means: as the level above. A project must keep a limit and a model."""
    table = {"project": "projects", "step": "steps", "task": "tasks", "agent": "agents", "council": "councils"}[level]
    with connect() as con:
        con.execute(f"update {table} set limit_amount = ?, limit_unit = ?, model = ?, effort = ? where id = ?",
                    (limit_amount, limit_unit if limit_amount else None, model, effort, level_id))
        if name and level == "project":
            con.execute("update projects set name = ? where id = ?", (name.strip(), level_id))
        if level == "project":   # the project's own limit cannot be removed, only changed
            con.execute("update projects set limit_unit = coalesce(limit_unit, 'money') where id = ?", (level_id,))


def starting_model(task_id: int) -> tuple[str, str | None]:
    """The model and effort a new agent in this task starts with: the task's,
    else the step's, else the project's."""
    with connect() as con:
        row = con.execute(
            "select t.model tm, t.effort te, s.model sm, s.effort se, p.model pm, p.effort pe"
            " from tasks t join steps s on s.id = t.step_id join projects p on p.id = s.project_id"
            " where t.id = ?", (task_id,)).fetchone()
    for model, effort in ((row["tm"], row["te"]), (row["sm"], row["se"]), (row["pm"], row["pe"])):
        if model:
            return model, effort
    return row["pm"], row["pe"]


def level_name(level: str, level_id: int) -> str:
    row = _level_row(level, level_id)
    if level == "step":
        return f"step {row['number']}"
    return f"{level} {row['name']}"


def level_kind_of(agent: dict) -> str:
    return "council member" if agent.get("council_id") else "task agent"


# ---------- an agent asking to add another agent, and the council of the two

def create_request(agent_id: int, message_id: int, asked: "say_back.Request", kind: str = "add agent") -> int:
    """An agent asks to add an agent or to call a council; it waits for the owner."""
    with connect() as con:
        return con.execute(
            "insert into requests (agent_id, message_id, job, reason, name, role, background, model, effort, kind, question)"
            " values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (agent_id, message_id, asked.job, asked.reason, asked.name, asked.role,
             asked.background, asked.model, asked.effort, kind, asked.job if kind == "call council" else None)).lastrowid


def requests_for(agent_id: int) -> dict[int, dict]:
    """The agent's requests, by the message they came in."""
    with connect() as con:
        return {r["message_id"]: dict(r) for r in con.execute(
            "select * from requests where agent_id = ?", (agent_id,))}


def get_request(request_id: int) -> dict | None:
    with connect() as con:
        row = con.execute("select * from requests where id = ?", (request_id,)).fetchone()
    return dict(row) if row else None


def decline_request(request_id: int) -> None:
    with connect() as con:
        con.execute("update requests set state = 'Declined' where id = ?", (request_id,))


def approve_request(request_id: int, name: str, role: str, background: str,
                    model: str, effort: str | None) -> int:
    """Create the new agent in the asking agent's task, and a council of the
    two there (or add it to the council the asker already sits in). The new
    agent's first message is the idea, the material, and its job. Returns its id."""
    asked = get_request(request_id)
    asker = get_agent(asked["agent_id"])
    first = messages(asker["id"])[0]["text"]
    with connect() as con:
        council_id = asker["council_id"]
        if not council_id:
            council_id = con.execute("insert into councils (task_id, name) values (?, ?)",
                                     (asker["task_id"], f"{asker['name']} and {name}")).lastrowid
            con.execute("update agents set council_id = ? where id = ?", (council_id, asker["id"]))
        new_id = con.execute(
            "insert into agents (task_id, name, role, background, model, effort, council_id, state)"
            " values (?, ?, ?, ?, ?, ?, ?, 'Idle')",
            (asker["task_id"], name, role, background, model, effort, council_id)).lastrowid
        con.execute("insert into messages (agent_id, sender, text, kind) values (?, 'owner', ?, 'reply')",
                    (new_id, say_back.joining_message(first, asked["job"])))
        con.execute("update requests set state = 'Approved', council_id = ?, name = ?, role = ?,"
                    " background = ?, model = ?, effort = ? where id = ?",
                    (council_id, name, role, background, model, effort, request_id))
    return new_id


def add_understanding_agent(project_id: int, name: str, role: str, background: str,
                            model: str, effort: str | None) -> int:
    """The owner adds an agent to Understanding. It joins the Listener in a
    council in Say the idea back, and says the idea back first. Returns its id."""
    step = get_step(project_id, 1)
    task = next(t for t in step["tasks"] if t["name"] == "Say the idea back")
    listener = task["agents"][0]
    first = messages(listener["id"])[0]["text"]
    with connect() as con:
        council_id = listener["council_id"]
        if not council_id:
            council_id = con.execute("insert into councils (task_id, name) values (?, ?)",
                                     (task["id"], f"{listener['name']} and {name}")).lastrowid
            con.execute("update agents set council_id = ? where id = ?", (council_id, listener["id"]))
        new_id = con.execute(
            "insert into agents (task_id, name, role, background, model, effort, council_id) values (?, ?, ?, ?, ?, ?, ?)",
            (task["id"], name, role, background, model, effort, council_id)).lastrowid
        con.execute("insert into messages (agent_id, sender, text, kind) values (?, 'owner', ?, 'reply')",
                    (new_id, say_back.joining_message(first, role)))
    return new_id


def council(council_id: int) -> dict | None:
    with connect() as con:
        row = con.execute("select * from councils where id = ?", (council_id,)).fetchone()
        if not row:
            return None
        out = dict(row)
        ids = [r[0] for r in con.execute("select id from agents where council_id = ? order by id", (council_id,))]
    out["members"] = [get_agent(i) for i in ids]
    out["comparison"] = say_back.read_comparison(out["comparison"]) if out["comparison"] else None
    return out


def save_comparison(council_id: int, text: str) -> None:
    with connect() as con:
        con.execute("update councils set comparison = ? where id = ?", (text, council_id))


# ---------- confirming the understanding

def confirm_understanding(project_id: int) -> list[str]:
    """Save the understanding and the discussion behind it as two files in the
    project's folder, and mark the step confirmed. The step stays open: tasks
    can still be added to it. Returns the file names."""
    project = get_project(project_id)
    step = get_step(project_id, 1)
    agents = [a for t in step["tasks"] for a in t["agents"]]
    first = agents[0]
    latest = latest_say_back(first["id"])
    if latest is None:
        raise ValueError("The agent has not said the idea back yet.")
    if step["state"] != "Running":
        raise ValueError("The understanding is confirmed already.")

    docs = Path(project["folder"]) / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "understanding.md").write_text(say_back.as_markdown(latest), encoding="utf-8")

    lines = ["# Understanding: the discussion", "",
             "Every message, in order, exactly as it was sent or returned.", ""]
    for agent in agents:
        who = {"owner": "The person", "agent": agent["name"]}
        lines += [f"## The conversation with {agent['name']}", ""]
        for message in messages(agent["id"]):
            lines += [f"### {who[message['sender']]}, {message['created_at']}", "", message["text"], ""]
            if message["looked_up"]:
                lines += ["Looked up: " + ", ".join(item["label"] for item in message["looked_up"]), ""]
    for task in step["tasks"]:
        for council_id in {a["council_id"] for a in task["agents"] if a["council_id"]}:
            found = council(council_id)
            if found and found["comparison"]:
                lines += [f"## {found['name']}: what they share and where they differ", "", "Shared:", ""]
                lines += [f"- {x}" for x in found["comparison"]["shared"]] + ["", "Differ:", ""]
                lines += [f"- {x}" for x in found["comparison"]["differ"]] + [""]
    (docs / "understanding-discussion.md").write_text("\n".join(lines), encoding="utf-8")

    from . import foundation
    foundation.confirm(project_id)                 # the project foundation is confirmed and saved with it
    _git(project["folder"], "add", "docs")
    _git(project["folder"], "commit", "-q", "-m", "Confirm the understanding")
    with connect() as con:
        con.execute("update steps set state = 'Confirmed', confirmed_at = datetime('now')"
                    " where id = ?", (step["id"],))
        con.execute("update tasks set state = 'Done' where step_id = ?", (step["id"],))
        con.execute("update agents set state = 'Done' where task_id in"
                    " (select id from tasks where step_id = ?)", (step["id"],))
    return ["docs/understanding.md", "docs/understanding-discussion.md"]


# ---------- settings for all projects, and spend outside a conversation

def setting(key: str, default):
    with connect() as con:
        row = con.execute("select value from saved where key = ?", (f"setting-{key}",)).fetchone()
    return json.loads(row[0]) if row else default


def set_setting(key: str, value) -> None:
    with connect() as con:
        con.execute("insert into saved (key, value) values (?, ?) on conflict(key) do update set value = excluded.value,"
                    " saved_at = datetime('now')", (f"setting-{key}", json.dumps(value)))


def add_project_spend(project_id: int, reply: "providers.Reply", model: str) -> None:
    found = prices_for(model) or {}
    money = reply.money(found.get("input_per_m", 0.0), found.get("output_per_m", 0.0),
                        found.get("cache_write_per_m"), found.get("cache_read_per_m"))
    with connect() as con:
        con.execute("update projects set spent_tokens = spent_tokens + ?, spent_money = spent_money + ? where id = ?",
                    (reply.tokens, money, project_id))


def planner_of(step_id: int) -> int | None:
    with connect() as con:
        row = con.execute("select a.id from agents a join tasks t on t.id = a.task_id where t.step_id = ?"
                          " and a.mode in ('plan', 'understand') order by a.id limit 1", (step_id,)).fetchone()
    return row[0] if row else None


def note_problem(project_id: int, text: str) -> None:
    set_setting(f"problem-{project_id}", text)


def inside(project_id: int, path: str) -> Path | None:
    """Where a path inside the project's folder is, whether or not it exists yet;
    None for anything outside it or inside .git."""
    project = get_project(project_id)
    if not project or not path.strip():
        return None
    folder = Path(project["folder"]).resolve()
    target = (folder / path.strip().lstrip("/")).resolve()
    if folder not in target.parents or ".git" in target.relative_to(folder).parts:
        return None
    return target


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


def set_turn(message_id: int, thinking: str = "", steps: list[dict] | None = None,
             session: str | None = None, point: str | None = None) -> None:
    """What an agent's turn held besides its words: its thinking, what it did
    inside the turn, and where its memory stood after it."""
    with connect() as con:
        con.execute("update messages set thinking = ?, steps = ?, session = ?, point = ? where id = ?",
                    (thinking or None, json.dumps(steps) if steps else None, session, point, message_id))


def set_full_prompt(agent_id: int, tools: list[str] | None, context: str | None, upto: int | None) -> None:
    """The owner's edit of an agent's permissions and messages, used from its next turn."""
    with connect() as con:
        con.execute("update agents set tools = ?, context = ?, context_upto = ? where id = ?",
                    (json.dumps(tools) if tools is not None else None, context, upto if context else None, agent_id))


def herald_of(project_id: int) -> int | None:
    """The project's Herald, made when it is missing. One for each project; its
    id is the project's below zero, so it never takes the number of an agent of a step."""
    with connect() as con:
        row = con.execute("select a.id from agents a join tasks t on t.id = a.task_id join steps s on s.id = t.step_id"
                          " where s.project_id = ? and a.mode = 'herald'", (project_id,)).fetchone()
        if row:
            return row[0]
        task = con.execute("select t.id from tasks t join steps s on s.id = t.step_id where s.project_id = ?"
                           " order by s.number, t.position limit 1", (project_id,)).fetchone()
        project = con.execute("select model, effort from projects where id = ?", (project_id,)).fetchone()
        if not task or not project:
            return None
        new_id = -project_id                     # a project's number is never given twice, so neither is this
        if con.execute("select 1 from agents where id = ?", (new_id,)).fetchone():
            new_id = (con.execute("select min(id) from agents").fetchone()[0] or 0) - 1000
        con.execute("insert into agents (id, task_id, name, role, model, effort, mode, state) values"
                    " (?, ?, 'Herald', 'Hands earlier results on to each new item', ?, ?, 'herald', 'Idle')",
                    (new_id, task[0], project["model"], project["effort"]))
        return new_id


def mark_handover(message_id: int, handover_id: int) -> None:
    """Note which handover a message of the Herald's belongs to."""
    with connect() as con:
        con.execute("update messages set handover_id = ? where id = ?", (handover_id, message_id))
