"""History, copy and paste, delete and restore, paths (slice 10).

Deleting keeps the item's rows, as they were, in the trash, so restoring puts
them back with the same ids, exactly where they were. Copying inserts the rows
again under new ids.
"""

import json
import os
import shutil
import stat
import sys
import time
from pathlib import Path

from . import config, store
from .db import connect

ORDER = ["projects", "steps", "tasks", "councils", "agents", "subtasks", "messages", "requests",
         "conversations", "talk", "council_files", "paths", "visuals", "material", "files", "snapshots"]


def _ids(con, sql: str, ids: list[int]) -> list[int]:
    if not ids:
        return []
    marks = ",".join("?" * len(ids))
    return [r[0] for r in con.execute(sql.format(marks), ids)]


def rows(kind: str, item_id: int) -> dict[str, list[dict]]:
    """The item and everything inside it, table by table."""
    with connect() as con:
        P = [item_id] if kind == "project" else []
        S = [item_id] if kind == "step" else _ids(con, "select id from steps where project_id in ({})", P)
        T = [item_id] if kind == "task" else _ids(con, "select id from tasks where step_id in ({})", S)
        C = [item_id] if kind == "council" else _ids(con, "select id from councils where task_id in ({})", T)
        if kind == "subtask":
            A = _ids(con, "select agent_id from subtasks where id in ({})", [item_id])
        A = A if kind == "subtask" else [item_id] if kind == "agent" else sorted(set(
            _ids(con, "select id from agents where task_id in ({})", T) +
            _ids(con, "select id from agents where council_id in ({})", C)))
        M = _ids(con, "select id from messages where agent_id in ({})", A)
        want = {"projects": ("id", P), "steps": ("id", S), "tasks": ("id", T), "councils": ("id", C),
                "agents": ("id", A), "subtasks": ("id", [item_id]) if kind == "subtask" else ("task_id", T), "messages": ("agent_id", A),
                "requests": ("agent_id", A), "conversations": ("council_id", C), "talk": ("council_id", C),
                "council_files": ("council_id", C), "material": ("project_id", P), "files": ("project_id", P),
                "snapshots": ("project_id", P)}
        out = {}
        for table, (column, ids) in want.items():
            out[table] = [dict(r) for r in con.execute(
                f"select * from {table} where {column} in ({','.join('?' * len(ids))})", ids)] if ids else []
        out["paths"] = [dict(r) for r in con.execute(
            "select * from paths where (kind = 'agent' and item_id in ({})) or (kind = 'council' and item_id in ({}))"
            .format(",".join("?" * len(A)) or "null", ",".join("?" * len(C)) or "null"), A + C)]
        levels = [("project", P), ("step", S), ("task", T), ("council", C), ("agent", A)]
        out["visuals"] = [dict(r) for lv, ids in levels for i in ids
                          for r in con.execute("select * from visuals where level = ? and level_id = ?", (lv, i))]
        del M
    return out


def _insert(con, data: dict[str, list[dict]]) -> None:
    for table in ORDER:
        for row in data.get(table, []):
            cols = ",".join(row)
            con.execute(f"insert or replace into {table} ({cols}) values ({','.join('?' * len(row))})", list(row.values()))


def _delete(con, data: dict[str, list[dict]]) -> None:
    for table in reversed(ORDER):
        for row in data.get(table, []):
            con.execute(f"delete from {table} where id = ?", (row["id"],))


def _place(kind: str, item_id: int) -> tuple[str, str, int | None]:
    """The item's name, where it is, and its project."""
    if kind == "project":
        p = store.get_project(item_id)
        return p["name"], "All projects", item_id
    with connect() as con:
        if kind == "step":
            r = con.execute("select s.*, p.name pn from steps s join projects p on p.id = s.project_id where s.id = ?",
                            (item_id,)).fetchone()
            return f"Step {r['number']} {r['name']}", r["pn"], r["project_id"]
        if kind == "task":
            r = con.execute("select t.name, s.number, s.project_id from tasks t join steps s on s.id = t.step_id"
                            " where t.id = ?", (item_id,)).fetchone()
            return r["name"], f"Step {r['number']}", r["project_id"]
        if kind == "council":
            r = con.execute("select c.name, t.name tn, s.project_id from councils c join tasks t on t.id = c.task_id"
                            " join steps s on s.id = t.step_id where c.id = ?", (item_id,)).fetchone()
            return r["name"], f"Task {r['tn']}", r["project_id"]
        if kind == "subtask":
            r = con.execute("select st.name, t.name tn, s.project_id from subtasks st join tasks t on t.id = st.task_id"
                            " join steps s on s.id = t.step_id where st.id = ?", (item_id,)).fetchone()
            return r["name"], f"Task {r['tn']}", r["project_id"]
        agent = store.get_agent(item_id)
        return agent["name"], f"Task {agent['task_name']}", agent["project_id"]


def _also(data: dict, kind: str = "") -> str:
    """What restoring an item also brings back: everything inside it, not itself."""
    own = {"step": "steps", "task": "tasks", "council": "councils", "agent": "agents"}.get(kind)
    counted = [(len(data.get(t, [])) - (t == own), n) for t, n in (("steps", "step"), ("tasks", "task"),
                                                                    ("councils", "council"), ("agents", "agent"),
                                                                    ("messages", "message"))]
    return ", ".join(f"{c} {n}{'s' if c != 1 else ''}" for c, n in counted if c) or "nothing else"


def _writable(func, path, *_):
    """Windows will not remove a read-only file, and git keeps its objects
    read-only: make it writable and try once more."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def remove_tree(path: Path) -> None:
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_writable)
    else:
        shutil.rmtree(path, onerror=_writable)


def _copy_writable(source: str, target: str) -> None:
    """Copy one file over another even when the old one is read-only."""
    if os.path.exists(target):
        os.chmod(target, stat.S_IWRITE)
    shutil.copy2(source, target)


def move_folder(source: Path, target: Path) -> None:
    """Move a folder whole, or leave it exactly as it was and say why."""
    target.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            os.replace(source, target)
            return
        except OSError:
            time.sleep(0.3 * attempt)       # an agent that was just stopped may still be letting go
    shutil.copytree(source, target)
    try:
        remove_tree(source)
    except OSError as error:
        shutil.copytree(target, source, dirs_exist_ok=True, copy_function=_copy_writable)   # put back what went
        remove_tree(target)
        raise ValueError(f"The project's folder is in use, so nothing was deleted. Close any program or window "
                         f"that has it open, then try again. ({error.strerror}: {error.filename})") from None


def delete(kind: str, item_id: int, data: dict | None = None, replaced_by: tuple[str, int] | None = None) -> int:
    """Move the item, and everything inside it, to Deleted. A project's folder
    moves first: if it cannot, nothing changes. data: its rows as they were
    before its agents were stopped for deleting. With it Agora keeps the last
    id given out in each table, so a later restore knows what was made since;
    and, when a restored item pushed this one out, which item that was.
    Returns its trash id."""
    label, place, project_id = _place(kind, item_id)
    data = data or rows(kind, item_id)
    data.pop("snapshots", None) if kind != "project" else None
    if replaced_by:
        data["replaced_by"] = list(replaced_by)
    with connect() as con:
        data["since"] = {r["name"]: r["seq"] for r in con.execute("select name, seq from sqlite_sequence")
                         if r["name"] in [table for table, _ in PLACE.values()]}
        trash_id = con.execute("insert into trash (kind, item_id, project_id, label, place, also, data)"
                               " values (?, ?, ?, ?, ?, ?, ?)",
                               (kind, item_id, project_id, label, place, _also(data, kind), json.dumps(data))).lastrowid
        _delete(con, data)
        if kind == "project":
            folder = Path(data["projects"][0]["folder"])
            if folder.exists():
                move_folder(folder, _trash_dir(trash_id))   # an error here undoes the rows above
    return trash_id


def delete_file(project_id: int, path: str) -> int:
    target = store.inside(project_id, path)
    if target is None or not target.exists():
        raise ValueError("There is no such file.")
    with connect() as con:
        trash_id = con.execute("insert into trash (kind, project_id, label, place, data) values ('file', ?, ?, ?, ?)",
                               (project_id, path, store.get_project(project_id)["name"], json.dumps({"path": path}))).lastrowid
    _trash_dir(trash_id).mkdir(parents=True, exist_ok=True)
    shutil.copy2(target, _trash_dir(trash_id) / target.name)
    target.unlink()
    from . import repo
    repo.commit(project_id, f"Delete {path}", config.DEFAULT_USER)
    return trash_id


def _trash_dir(trash_id: int) -> Path:
    return config.home() / "trash" / str(trash_id)


def deleted(project_id: int | None = None, kind: str | None = None) -> list[dict]:
    with connect() as con:
        if kind == "project":
            out = [dict(r) for r in con.execute("select * from trash where kind = 'project' order by id desc")]
        else:
            out = [dict(r) for r in con.execute("select * from trash where project_id = ? and kind != 'project'"
                                                " order by id desc", (project_id,))]
    for item in out:
        data = json.loads(item.pop("data"))
        if item["kind"] == "project":
            item["owner"] = data["projects"][0]["owner"]
        item["what"] = ("Conversation" if "conversation" in data else "Messages") if item["kind"] in ("talk", "messages") \
            else item["kind"].capitalize()                     # its kind, in the words the pages use
        if item["kind"] == "talk" and item["place"].startswith("A council's"):      # a row from before these were named
            item["label"] = item["label"].removeprefix("The conversation ")
            item["place"] = (store._level_row("council", item["item_id"]) or {}).get("name", "a council")
    return out


def restore(trash_id: int) -> tuple[str, int | None]:
    """Put a deleted item back exactly where it was, with the same ids. If what
    it sat in was deleted too, that comes back first. Returns its kind and id."""
    with connect() as con:
        row = con.execute("select * from trash where id = ?", (trash_id,)).fetchone()
    if not row:
        raise ValueError("That is no longer in Deleted.")
    data = json.loads(row["data"])
    if row["kind"] == "file":
        target = store.inside(row["project_id"], data["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(_trash_dir(trash_id) / Path(data["path"]).name, target)
        from . import repo
        repo.commit(row["project_id"], f"Restore {data['path']}", config.DEFAULT_USER)
    else:
        for parent in _missing_parents(data):
            restore(parent)
        if _taken(data):                    # only in a data file from before ids were kept apart
            if row["kind"] != "project":
                raise ValueError("Its place was taken by something made after it was deleted, so it cannot go back "
                                 "where it was. Use New path instead.")
            return "project", _restore_as_copy(trash_id, data)
        with connect() as con:
            _insert(con, data)
            for agent in data.get("agents", []) if row["kind"] == "agent" else []:      # its subtask is its own again
                con.execute("update subtasks set agent_id = ? where id = ? and (agent_id is null or agent_id not in"
                            " (select id from agents))", (agent["id"], agent.get("subtask_id")))
            if row["kind"] == "project" and _trash_dir(trash_id).exists():
                folder = Path(data["projects"][0]["folder"])
                if folder.exists():
                    # what an earlier failed delete left behind; the copy in Deleted is whole
                    remove_tree(folder)
                move_folder(_trash_dir(trash_id), folder)    # an error here undoes the rows above
    with connect() as con:
        con.execute("delete from trash where id = ?", (trash_id,))
    if _trash_dir(trash_id).exists():
        remove_tree(_trash_dir(trash_id))
    return row["kind"], row["item_id"]


# Where an item sits: its table, and the column that names what it sits in.
PLACE = {"step": ("steps", "project_id"), "task": ("tasks", "step_id"), "subtask": ("subtasks", "task_id"),
         "council": ("councils", "task_id"), "agent": ("agents", "task_id")}


def in_its_place(trash_id: int) -> list[dict]:
    """What restoring a deleted item replaces: every item of its kind made in
    its place since it was deleted, and the item whose own restore pushed it
    out. Its place: a step's project, a task's step, a subtask's or a council's
    task, a seat's council, a file's path; for a task's own agent, the same job
    in the same task. A project replaces nothing. Each as kind, id and name."""
    with connect() as con:
        row = con.execute("select * from trash where id = ?", (trash_id,)).fetchone()
    data = json.loads(row["data"]) if row else {}
    if not row or row["kind"] not in PLACE:
        target = store.inside(row["project_id"], data["path"]) if row and row["kind"] == "file" else None
        return [{"kind": "file", "id": row["project_id"], "name": data["path"]}] if target and target.exists() else []
    kind = row["kind"]
    table, parent = PLACE[kind]
    item = next((r for r in data.get(table, []) if r["id"] == row["item_id"]), None)
    if not item:
        return []
    where, values = f"{parent} = ?", [item[parent]]
    if kind == "agent":                                 # a seat: its council's seats; a task's agent: the same job
        where += " and council_id is ? and subtask_id is ? and mode = ?"
        values += [item.get("council_id"), item.get("subtask_id"), item.get("mode")]
    name = "'Step ' || number || ' ' || name" if kind == "step" else "name"
    since, by = (data.get("since") or {}).get(table), data.get("replaced_by")
    found = []
    with connect() as con:
        if since is not None:
            found = [dict(r) for r in con.execute(f"select id, {name} name from {table} where {where} and id > ? order by id",
                                                  values + [since])]
        if by and by[0] == kind and by[1] not in [f["id"] for f in found]:
            found += [dict(r) for r in con.execute(f"select id, {name} name from {table} where {where} and id = ?",
                                                   values + [by[1]])]
    inside = {r["id"] for r in data.get(table, [])}
    return [dict(f, kind=kind) for f in found if f["id"] not in inside]


def keeps_track(trash_id: int) -> bool:
    """Whether Agora recorded, when this was deleted, what had been made until then."""
    with connect() as con:
        row = con.execute("select kind, data from trash where id = ?", (trash_id,)).fetchone()
    return bool(row) and (row["kind"] == "file" or "since" in json.loads(row["data"]))


def _taken(data: dict) -> bool:
    """Whether a row to put back has an id that something made later now holds."""
    with connect() as con:
        return any(con.execute(f"select 1 from {table} where id = ?", (item["id"],)).fetchone()
                   for table in ORDER for item in data.get(table, []))


def _restore_as_copy(trash_id: int, data: dict) -> int:
    """A deleted project whose ids were since given to newer items comes back
    whole under new ids, with its folder, and what is there now stays untouched.
    Its restore points do not come with it. Returns its new id."""
    data.pop("snapshots", None)
    new_id = clone(data, {})["projects"][data["projects"][0]["id"]]
    target = config.home() / "projects" / f"{new_id}-{store._slug(store.get_project(new_id)['name'])}"
    if _trash_dir(trash_id).exists():
        move_folder(_trash_dir(trash_id), target)
    with connect() as con:
        con.execute("update projects set folder = ? where id = ?", (str(target), new_id))
        con.execute("delete from trash where id = ?", (trash_id,))
    return new_id


def _missing_parents(data: dict) -> list[int]:
    """Trash entries holding what this item sat in."""
    need = []
    with connect() as con:
        checks = [("steps", "project_id", "projects"), ("tasks", "step_id", "steps"),
                  ("councils", "task_id", "tasks"), ("agents", "task_id", "tasks")]
        for table, column, parent in checks:
            for item in data.get(table, []):
                pid = item[column]
                if pid in {r["id"] for r in data.get(parent, [])}:
                    continue
                if con.execute(f"select 1 from {parent} where id = ?", (pid,)).fetchone():
                    continue
                kind = parent[:-1]
                for t in con.execute("select id, data from trash where kind = ?", (kind,)):
                    if any(r["id"] == pid for r in json.loads(t["data"]).get(parent, [])):
                        need.append(t["id"])
    return sorted(set(need))


def remove_for_good(trash_id: int) -> None:
    if _trash_dir(trash_id).exists():
        remove_tree(_trash_dir(trash_id))
    with connect() as con:
        con.execute("delete from trash where id = ?", (trash_id,))


# ---------- restore points

def snapshot(kind: str, item_id: int, label: str) -> None:
    data = rows(kind, item_id)
    data.pop("snapshots", None)
    _, _, project_id = _place(kind, item_id)
    from . import repo
    commit = repo.git(store.get_project(project_id)["folder"], "rev-parse", "HEAD", check=False)
    with connect() as con:
        con.execute("insert into snapshots (kind, item_id, project_id, label, data, git_commit) values (?, ?, ?, ?, ?, ?)",
                    (kind, item_id, project_id, label, json.dumps(data), commit))


def points(step_id: int) -> list[dict]:
    """Where a step can go back to: its start, and the end of each task in it."""
    with connect() as con:
        return [dict(r) for r in con.execute("select id, label, at from snapshots where kind = 'step' and item_id = ?"
                                             " order by id", (step_id,))]


def go_back(snapshot_id: int) -> int:
    """Put a step back as it was at a point. What came later moves to Deleted
    as one item, so it can be restored. Returns that trash id."""
    with connect() as con:
        snap = dict(con.execute("select * from snapshots where id = ?", (snapshot_id,)).fetchone())
    later = delete(snap["kind"], snap["item_id"])
    with connect() as con:
        con.execute("update trash set label = ? where id = ?", (f"Work after: {snap['label']}", later))
        _insert(con, json.loads(snap["data"]))
    if snap["git_commit"]:
        from . import repo
        folder = store.get_project(snap["project_id"])["folder"]
        repo.git(folder, "checkout", snap["git_commit"], "--", ".", check=False)
        repo.commit(snap["project_id"], f"Go back to: {snap['label']}", config.DEFAULT_USER)
    return later


# ---------- copy and paste

FKS = {"steps": {"project_id": "projects"}, "tasks": {"step_id": "steps"},
       "councils": {"task_id": "tasks", "moderator_id": "agents"},
       "agents": {"task_id": "tasks", "council_id": "councils", "subtask_id": "subtasks"},
       "subtasks": {"task_id": "tasks", "agent_id": "agents", "council_id": "councils", "checker_id": "agents"},
       "messages": {"agent_id": "agents", "edited_from": "messages"},
       "requests": {"agent_id": "agents", "message_id": "messages", "council_id": "councils"},
       "conversations": {"council_id": "councils", "moderator_after": "agents"},
       "talk": {"council_id": "councils", "conversation_id": "conversations", "agent_id": "agents", "as_agent": "agents"},
       "council_files": {"council_id": "councils", "conversation_id": "conversations"}, "material": {"project_id": "projects"},
       "files": {"project_id": "projects", "agent_id": "agents", "message_id": "messages"}}


def clone(data: dict, top: dict[str, int], setup_only: bool = False) -> dict[str, dict[int, int]]:
    """Insert copies of the rows under new ids. top sets the parent of the copied
    item, e.g. {"step_id": 7}; a link to anything not copied is dropped. Only the
    messages on each agent's open path are copied. Returns the id maps."""
    new: dict[str, dict[int, int]] = {}
    skip = {"messages", "talk", "requests", "files"} if setup_only else set()
    paths = {a["id"]: a["path_id"] for a in data.get("agents", [])}
    with connect() as con:
        for table in [t for t in ORDER if t in FKS or t == "projects"]:
            if table in skip:
                continue
            for row in data.get(table, []):
                row = dict(row)
                if table == "messages":
                    if row["hidden"] or row["path_id"] != paths.get(row["agent_id"], 0):
                        continue
                    row["path_id"] = 0
                old = row.pop("id")
                for column, parent in FKS.get(table, {}).items():
                    if row.get(column) is None:
                        continue
                    if row[column] in new.get(parent, {}):
                        row[column] = new[parent][row[column]]
                    elif any(r["id"] == row[column] for r in data.get(parent, [])):
                        row[column] = None          # copied later; set below
                    else:
                        row[column] = top.get(column)
                if table == "agents":
                    row["path_id"] = 0
                if table in ("conversations", "council_files"):
                    row["members"] = json.dumps([new.get("agents", {}).get(a, a) for a in json.loads(row["members"])])
                if setup_only and table == "agents":
                    row.update(spent_money=0, spent_tokens=0, state="Idle", draft=None)
                if setup_only and table == "subtasks":
                    row.update(state="Saying back", report=None, verdict=None, reason=None)
                cols = ",".join(row)
                new.setdefault(table, {})[old] = con.execute(
                    f"insert into {table} ({cols}) values ({','.join('?' * len(row))})", list(row.values())).lastrowid
        # links that point forward (an agent's subtask, a council's moderator) are set now
        agents = new.get("agents", {})
        for sub_new in new.get("subtasks", {}).values():
            con.execute("update agents set subtask_id = ? where id = (select agent_id from subtasks where id = ?)",
                        (sub_new, sub_new))
        for c_old, c_new in new.get("councils", {}).items():
            row = next(r for r in data["councils"] if r["id"] == c_old)
            if row.get("moderator_id") in agents:
                con.execute("update councils set moderator_id = ? where id = ?", (agents[row["moderator_id"]], c_new))
    return new


def copy(kind: str, item_id: int) -> None:
    with connect() as con:
        con.execute("insert into saved (key, value) values ('clipboard', ?) on conflict(key) do update set"
                    " value = excluded.value, saved_at = datetime('now')", (json.dumps({"kind": kind, "id": item_id}),))


def clipboard() -> dict | None:
    with connect() as con:
        row = con.execute("select value from saved where key = 'clipboard'").fetchone()
    return json.loads(row[0]) if row else None


def paste(target_kind: str, target_id: int | None, setup_only: bool) -> tuple[str, int]:
    """Paste the copied item into a target: a project at All projects, a step
    into a project, a task into a step, an agent or a council into a task, a
    file into a project. Its agents say their part back before it runs.
    Returns the new item's kind and id."""
    got = clipboard()
    if not got:
        raise ValueError("Nothing is copied.")
    kind, item_id = got["kind"], got["id"]
    allowed = {"project": None, "step": "project", "task": "step", "agent": "task", "council": "task", "file": "project"}
    if allowed[kind] != target_kind:
        raise ValueError(f"A {kind} cannot be pasted here.")
    if kind == "file":
        from . import repo
        source = store.inside(item_id["project"], item_id["path"]) if isinstance(item_id, dict) else None
        if source is None or not source.exists():
            raise ValueError("The copied file is not there any more.")
        path = _free(target_id, item_id["path"])
        repo.write_file(target_id, path, source.read_bytes(), f"Paste {path}")
        return "file", target_id
    data = rows(kind, item_id)
    data.pop("snapshots", None)
    data.pop("files", None)
    top = {"project": {}, "step": {"project_id": target_id}, "task": {"step_id": target_id},
           "agent": {"task_id": target_id}, "council": {"task_id": target_id}}[kind]
    if kind == "step":
        with connect() as con:
            n = con.execute("select coalesce(max(number), 0) + 1 from steps where project_id = ?", (target_id,)).fetchone()[0]
        data["steps"][0] = dict(data["steps"][0], number=n, state="Running", finished_at=None)
    if kind == "project":
        data["projects"][0] = dict(data["projects"][0], name=data["projects"][0]["name"] + " (copy)", path_of=None)
    if kind == "task":
        with connect() as con:
            n = con.execute("select coalesce(max(position), 0) + 1 from tasks where step_id = ?", (target_id,)).fetchone()[0]
        data["tasks"][0] = dict(data["tasks"][0], position=n, state="Running", finished_at=None)
    new = clone(data, top, setup_only)
    new_id = new[{"project": "projects", "step": "steps", "task": "tasks", "agent": "agents",
                  "council": "councils"}[kind]][item_id]
    if kind == "project":
        _copy_folder(item_id, new_id)
    note = ("You were pasted into a new place. Say your part back before you go on.")
    with connect() as con:
        for agent_id in new.get("agents", {}).values():
            con.execute("insert into messages (agent_id, sender, text, kind, path_id) values (?, 'owner', ?, 'reply',"
                        " (select path_id from agents where id = ?))", (agent_id, note, agent_id))
            con.execute("update agents set state = 'Thinking', run = 'Running' where id = ?", (agent_id,))
    return kind, new_id


def _free(project_id: int, path: str) -> str:
    target, n = Path(path), 2
    while store.inside(project_id, str(target)).exists():
        target = Path(path).with_name(f"{Path(path).stem}-{n}{Path(path).suffix}")
        n += 1
    return str(target)


def _copy_folder(from_id: int, to_id: int) -> None:
    source = Path(store.get_project(from_id)["folder"])
    target = config.home() / "projects" / f"{to_id}-{store._slug(store.get_project(to_id)['name'])}"
    shutil.copytree(source, target)
    with connect() as con:
        con.execute("update projects set folder = ? where id = ?", (str(target), to_id))


def fork_project(project_id: int, name: str, maps: dict | None = None) -> int:
    """A new path of the project, from where it stands now. The original is untouched."""
    data = rows("project", project_id)
    data.pop("snapshots", None)
    root = store.get_project(project_id)["path_of"] or project_id
    data["projects"][0] = dict(data["projects"][0], path_of=root, path_name=name.strip() or "New path")
    made = clone(data, {})
    if maps is not None:
        maps.update(made)
    new_id = made["projects"][project_id]
    _copy_folder(project_id, new_id)
    return new_id


def restore_as_fork(trash_id: int) -> int:
    """Restore a deleted item into a new path of its project, leaving what is
    there now untouched. Returns the new path's project id."""
    with connect() as con:
        row = dict(con.execute("select * from trash where id = ?", (trash_id,)).fetchone())
    if row["kind"] in ("project", "file", "messages"):
        raise ValueError("This item is restored in place.")
    maps: dict = {}
    new_project = fork_project(row["project_id"], f"With {row['label']} restored", maps)
    data = json.loads(row["data"])
    top_table = {"step": "steps", "task": "tasks", "council": "councils", "agent": "agents"}[row["kind"]]
    item = data[top_table][0]
    parent_col, parent_table = {"step": ("project_id", "projects"), "task": ("step_id", "steps"),
                                "council": ("task_id", "tasks"), "agent": ("task_id", "tasks")}[row["kind"]]
    target = maps.get(parent_table, {}).get(item[parent_col])
    if target is None:
        raise ValueError("What it sat in is gone; restore that first.")
    clone(data, {parent_col: target})
    return new_project


def project_paths(project_id: int) -> list[dict]:
    root = store.get_project(project_id)["path_of"] or project_id
    with connect() as con:
        return [dict(r) for r in con.execute("select id, name, path_name from projects where id = ? or path_of = ?"
                                             " order by id", (root, root))]


# ---------- an agent's conversation: edit, go back, fork, paths

def conversation_paths(agent_id: int) -> list[dict]:
    with connect() as con:
        return [{"id": 0, "name": "Main"}] + [dict(r) for r in con.execute(
            "select id, name from paths where kind = 'agent' and item_id = ? order by id", (agent_id,))]


def _later(agent_id: int, message_id: int) -> list[int]:
    with connect() as con:
        return [r[0] for r in con.execute(
            "select id from messages where agent_id = ? and hidden = 0 and id >= ? and path_id ="
            " (select path_id from agents where id = ?)", (agent_id, message_id, agent_id))]


def _hide(agent_id: int, ids: list[int], label: str) -> None:
    """Messages leave the conversation for Deleted, where they can be restored."""
    if not ids:
        return
    _, place, project_id = _place("agent", agent_id)
    with connect() as con:
        con.execute("insert into trash (kind, item_id, project_id, label, place, also, data) values ('messages', ?, ?, ?, ?, ?, ?)",
                    (agent_id, project_id, label, place, f"{len(ids)} message{'' if len(ids) == 1 else 's'}", json.dumps({"hide": ids})))
        con.executemany("update messages set hidden = 1 where id = ?", [(i,) for i in ids])


def _forget_edit(agent_id: int, message_id: int) -> None:
    """Going back to before what the owner's edit of the messages covers drops that edit."""
    with connect() as con:
        con.execute("update agents set context = null, context_upto = null"
                    " where id = ? and context_upto is not null and context_upto >= ?", (agent_id, message_id))


def edit_message(message_id: int, text: str) -> int:
    """The owner's change to a message, kept as a new version: the original
    stays in the record. What came after it moves to Deleted. Returns the new id."""
    with connect() as con:
        old = dict(con.execute("select * from messages where id = ?", (message_id,)).fetchone())
    _forget_edit(old["agent_id"], message_id)
    _hide(old["agent_id"], _later(old["agent_id"], message_id), "Messages after an edit")
    with connect() as con:
        return con.execute("insert into messages (agent_id, sender, text, kind, path_id, edited_from)"
                           " values (?, ?, ?, ?, ?, ?)", (old["agent_id"], old["sender"], text.strip(), old["kind"],
                                                          old["path_id"], message_id)).lastrowid


def go_back_to(message_id: int) -> str:
    """Go back to just before a message: it and what came after move to
    Deleted, and its text waits in the send box. Changes that agent only."""
    with connect() as con:
        old = dict(con.execute("select * from messages where id = ?", (message_id,)).fetchone())
    _forget_edit(old["agent_id"], message_id)
    _hide(old["agent_id"], _later(old["agent_id"], message_id), "Messages after a restore")
    with connect() as con:
        con.execute("update agents set draft = ?, state = 'Asks you' where id = ?", (old["text"], old["agent_id"]))
    return old["text"]


def fork_from(message_id: int, name: str) -> int:
    """A new path of the conversation from a message; the old path is untouched."""
    with connect() as con:
        old = dict(con.execute("select * from messages where id = ?", (message_id,)).fetchone())
        path_id = con.execute("insert into paths (kind, item_id, name, from_id) values ('agent', ?, ?, ?)",
                              (old["agent_id"], name.strip() or "New path", message_id)).lastrowid
        for m in con.execute("select * from messages where agent_id = ? and hidden = 0 and path_id = ? and id <= ?"
                             " order by id", (old["agent_id"], old["path_id"], message_id)).fetchall():
            con.execute("insert into messages (agent_id, sender, text, kind, looked_up, created_at, path_id)"
                        " values (?, ?, ?, ?, ?, ?, ?)", (m["agent_id"], m["sender"], m["text"], m["kind"],
                                                          m["looked_up"], m["created_at"], path_id))
        con.execute("update agents set path_id = ? where id = ?", (path_id, old["agent_id"]))
    return path_id


def switch_path(agent_id: int, path_id: int) -> None:
    with connect() as con:
        con.execute("update agents set path_id = ? where id = ?", (path_id, agent_id))


def restore_messages(trash_id: int) -> None:
    """Messages that went to Deleted come back into their conversation or discussion."""
    with connect() as con:
        row = con.execute("select * from trash where id = ?", (trash_id,)).fetchone()
        table = "talk" if row["kind"] == "talk" else "messages"
        data = json.loads(row["data"])
        for kept, into in ((data.get("conversation"), "conversations"), *[(f, "council_files") for f in data.get("files", [])]):
            if kept:                                    # a deleted conversation comes back with its files
                con.execute(f"insert or replace into {into} ({','.join(kept)}) values ({','.join('?' * len(kept))})", list(kept.values()))
        con.executemany(f"update {table} set hidden = 0 where id = ?", [(i,) for i in data["hide"]])
        con.execute("delete from trash where id = ?", (trash_id,))


# ---------- history

def history(project_id: int, level: str = "project", level_id: int | None = None) -> list[dict]:
    """Finished steps, tasks and councils of a level, with when they ended."""
    where = {"project": ("s.project_id = ?", project_id), "step": ("s.id = ?", level_id),
             "task": ("t.id = ?", level_id)}[level]
    with connect() as con:
        out = []
        if level == "project":
            out += [{"kind": "Step", "name": f"{r['number']} {r['name']}", "ended": r["finished_at"],
                     "url": f"/projects/{project_id}/steps/{r['number']}"}
                    for r in con.execute("select * from steps s where s.state = 'Finished' and " + where[0], (where[1],))]
        out += [{"kind": "Task", "name": r["name"], "ended": r["finished_at"] or "", "url": f"/tasks/{r['id']}"}
                for r in con.execute("select t.* from tasks t join steps s on s.id = t.step_id where t.state = 'Done'"
                                     " and " + where[0], (where[1],))]
        out += [{"kind": "Council", "name": r["name"], "ended": r["ended_at"], "url": f"/councils/{r['id']}"}
                for r in con.execute("select c.* from councils c join tasks t on t.id = c.task_id join steps s on"
                                     " s.id = t.step_id where c.state = 'Ended' and " + where[0], (where[1],))]
    return sorted(out, key=lambda x: x["ended"] or "", reverse=True)
