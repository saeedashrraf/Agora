"""Screens and actions for history, copy and paste, delete and restore, and
paths (slice 10)."""

from fastapi import Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from . import past, runner, store
from fastapi import APIRouter

from .web import _frame, page

router = APIRouter()

UP = {"step": "project", "task": "step", "council": "task", "agent": "task"}


def _where(kind: str, item_id: int) -> str:
    """The page an item is shown on."""
    if kind == "project":
        return f"/projects/{item_id}"
    if kind == "step":
        row = store._level_row("step", item_id)
        return f"/projects/{row['project_id']}/steps/{row['number']}"
    return {"task": f"/tasks/{item_id}", "council": f"/councils/{item_id}", "agent": f"/agents/{item_id}"}[kind]


def _above(kind: str, item_id: int) -> str:
    row = store._level_row(kind, item_id)
    if kind == "project":
        return "/"
    if kind == "step":
        return f"/projects/{row['project_id']}"
    if kind == "task":
        return _where("step", row["step_id"])
    if kind == "agent" and row["council_id"] and row["mode"] in ("member", "moderator"):
        return f"/councils/{row['council_id']}?view=setup#canvas"     # a council's seat: back to its council
    return _where("task", row["task_id"])


def _sure(confirm: str) -> None:
    if confirm != "yes":
        raise HTTPException(400, "Confirm it in the window first. Nothing was changed.")


@router.post("/delete/{kind}/{item_id}")
async def delete(kind: str, item_id: int, confirm: str = Form("")):
    """Delete an item and everything inside it; it moves to Deleted."""
    if kind == "subtask":
        from . import work
        sub = work.subtask(item_id)
        if not sub:
            raise HTTPException(404, "There is no such item.")
        _sure(confirm)
        if sub["agent_id"]:
            runner.stop("agent", sub["agent_id"])
        past.delete("subtask", item_id)
        runner.tell(store.project_of("task", sub["task_id"]))
        return RedirectResponse(f"/tasks/{sub['task_id']}", status_code=303)
    if kind not in ("project", "step", "task", "council", "agent") or not store._level_row(kind, item_id):
        raise HTTPException(404, "There is no such item.")
    _sure(confirm)
    project_id = store.project_of(kind, item_id)
    back = _above(kind, item_id)
    as_it_was = past.rows(kind, item_id)
    runner.stop(kind, item_id)
    try:
        past.delete(kind, item_id, as_it_was)
    except ValueError as error:
        raise HTTPException(409, str(error))
    runner.tell(project_id)
    return RedirectResponse(back, status_code=303)


@router.post("/projects/{project_id}/delete-file")
async def delete_file(project_id: int, path: str = Form(...), confirm: str = Form("")):
    _sure(confirm)
    try:
        past.delete_file(project_id, path)
    except ValueError as error:
        raise HTTPException(404, str(error))
    return RedirectResponse(f"/projects/{project_id}/repo", status_code=303)


@router.post("/copy/{kind}/{item_id}")
async def copy(request: Request, kind: str, item_id: int, path: str = Form("")):
    if kind == "file":
        if not store.inside(item_id, path):
            raise HTTPException(404, "There is no such file.")
        past.copy("file", {"project": item_id, "path": path})
    elif kind in ("project", "step", "task", "council", "agent") and store._level_row(kind, item_id):
        past.copy(kind, item_id)
    else:
        raise HTTPException(404, "There is no such item.")
    return RedirectResponse(request.headers.get("referer") or "/", status_code=303)


@router.post("/paste/{target_kind}/{target_id}")
async def paste(target_kind: str, target_id: int, as_: str = Form("stood", alias="as")):
    """Paste the copied item here, as it stood or as its setup only."""
    try:
        kind, new_id = past.paste(target_kind if target_kind != "all" else "project", target_id or None,
                                  setup_only=as_ == "setup") if target_kind != "all" else _paste_project(as_)
    except ValueError as error:
        raise HTTPException(409, str(error))
    for agent_id in store.agents_in(kind, new_id) if kind != "file" else []:
        runner.start_turn(agent_id)
    runner.tell(store.project_of(kind, new_id) if kind != "file" else new_id)
    return RedirectResponse(_where(kind, new_id) if kind != "file" else f"/projects/{new_id}/repo", status_code=303)


def _paste_project(as_: str):
    got = past.clipboard()
    if not got or got["kind"] != "project":
        raise ValueError("Copy a project first.")
    from .past import clone, rows, _copy_folder
    data = rows("project", got["id"])
    data.pop("snapshots", None)
    data["projects"][0] = dict(data["projects"][0], name=data["projects"][0]["name"] + " (copy)", path_of=None, path_name=None)
    new_id = clone(data, {}, setup_only=as_ == "setup")["projects"][got["id"]]
    _copy_folder(got["id"], new_id)
    return "project", new_id


# ---------- restore points and forks

@router.get("/restore/{kind}/{item_id}", response_class=HTMLResponse)
async def restore_points(request: Request, kind: str, item_id: int):
    row = store._level_row(kind, item_id) if kind in ("step", "task") else None
    if not row:
        raise HTTPException(404, "There is no such item.")
    step_id = item_id if kind == "step" else row["step_id"]
    project_id = store.project_of(kind, item_id)
    context = _frame(project_id, kind, item_id, step_id)
    context.update(points=past.points(step_id), kind=kind, item_name=row.get("name"))
    return page(request, "restore.html", **context)


@router.post("/snapshots/{snapshot_id}/go-back")
async def go_back(snapshot_id: int, confirm: str = Form("")):
    _sure(confirm)
    from .db import connect
    with connect() as con:
        snap = con.execute("select * from snapshots where id = ?", (snapshot_id,)).fetchone()
    if not snap:
        raise HTTPException(404, "There is no such point.")
    runner.stop("step", snap["item_id"])
    past.go_back(snapshot_id)
    runner.tell(snap["project_id"])
    return RedirectResponse(_where("step", snap["item_id"]), status_code=303)


@router.get("/projects/{project_id}/fork", response_class=HTMLResponse)
async def fork_form(request: Request, project_id: int):
    context = _frame(project_id, "project", project_id, None)
    context.update(paths=past.project_paths(project_id))
    return page(request, "fork.html", **context)


@router.post("/projects/{project_id}/fork")
async def fork(project_id: int, name: str = Form(...)):
    if not store.get_project(project_id) or not name.strip():
        raise HTTPException(400, "Name the new path.")
    return RedirectResponse(f"/projects/{past.fork_project(project_id, name)}", status_code=303)


# ---------- Past: history and deleted

@router.get("/past/{level}/{level_id}", response_class=HTMLResponse)
async def past_view(request: Request, level: str, level_id: int, show: str = "history"):
    if level not in ("project", "step", "task", "council", "agent") or not store._level_row(level, level_id):
        raise HTTPException(404, "There is no such level.")
    project_id = store.project_of(level, level_id)
    task_id = {"task": level_id, "council": (store._level_row("council", level_id) or {}).get("task_id"),
               "agent": (store._level_row("agent", level_id) or {}).get("task_id")}.get(level)
    open_step = level_id if level == "step" else store._level_row("task", task_id)["step_id"] if task_id else None
    context = _frame(project_id, level, level_id, open_step)
    history = past.history(project_id, "task" if task_id else level, task_id or level_id)
    deleted = past.deleted(project_id)
    for d in deleted if show == "deleted" else []:         # what restoring each would replace, named before it is done
        d["taken"], d["tracked"] = past.in_its_place(d["id"]), past.keeps_track(d["id"])
    scope = store._level_row("task", task_id)["name"] if task_id and level in ("council", "agent") else ""
    context.update(show=show, history=history, deleted=deleted, scope=scope)
    return page(request, "past.html", **context)


@router.post("/trash/{trash_id}/{action}")
async def trash_action(trash_id: int, action: str, how: str = Form("override"), confirm: str = Form("")):
    from .db import connect
    with connect() as con:
        row = con.execute("select * from trash where id = ?", (trash_id,)).fetchone()
    if not row:
        raise HTTPException(404, "That is no longer in Deleted.")
    try:
        if action == "remove":
            _sure(confirm)
            past.remove_for_good(trash_id)
            return RedirectResponse(f"/past/project/{row['project_id']}?show=deleted" if row["kind"] != "project"
                                    else "/deleted", status_code=303)
        if action != "restore":
            raise HTTPException(404, "There is no such action.")
        if row["kind"] in ("messages", "talk"):
            past.restore_messages(trash_id)
            return RedirectResponse(f"/agents/{row['item_id']}" if row["kind"] == "messages"
                                    else f"/councils/{row['item_id']}?view=discussion", status_code=303)
        if how == "fork":
            return RedirectResponse(f"/projects/{past.restore_as_fork(trash_id)}", status_code=303)
        for item in past.in_its_place(trash_id):           # what was made in its place since moves to Deleted
            _push_out(item, (row["kind"], row["item_id"]))
        kind, item_id = past.restore(trash_id)
    except ValueError as error:
        raise HTTPException(409, str(error))
    runner.tell(row["project_id"])
    if kind == "file":
        return RedirectResponse(f"/projects/{row['project_id']}/repo", status_code=303)
    return RedirectResponse(_where(kind, item_id), status_code=303)


def _push_out(item: dict, by: tuple[str, int]) -> None:
    """A restored item takes its place back: what sat there moves to Deleted, stopped first."""
    if item["kind"] == "file":
        past.delete_file(item["id"], item["name"])
        return
    as_it_was = past.rows(item["kind"], item["id"])
    if item["kind"] == "subtask":
        from . import work
        agent_id = (work.subtask(item["id"]) or {}).get("agent_id")
        if agent_id:
            runner.stop("agent", agent_id)
    else:
        runner.stop(item["kind"], item["id"])
    past.delete(item["kind"], item["id"], as_it_was, replaced_by=by)


@router.get("/deleted", response_class=HTMLResponse)
async def deleted_projects(request: Request):
    return page(request, "deleted.html", items=past.deleted(kind="project"))
