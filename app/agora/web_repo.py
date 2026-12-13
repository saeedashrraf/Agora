"""Screens and actions for files and the repo, and importing a project (slice 6)."""

import mimetypes
from urllib.parse import quote

from fastapi import File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

from . import config, repo, store
from fastapi import APIRouter

from .web import _frame, page

router = APIRouter()


def _project(project_id: int) -> dict:
    found = store.get_project(project_id)
    if not found:
        raise HTTPException(404, "There is no such project.")
    return found


@router.get("/projects/{project_id}/repo", response_class=HTMLResponse)
async def repo_view(request: Request, project_id: int, problem: str = ""):
    _project(project_id)
    context = _frame(project_id, "project", project_id, None)
    context.update(files=repo.files_of(project_id), git=repo.state(project_id), problem=problem,
                   lost_hard=repo.lost_by(project_id, "hard"), lost_push=repo.lost_by(project_id, "force"))
    return page(request, "repo.html", **context)


@router.get("/files/{level}/{level_id}", response_class=HTMLResponse)
async def files_view(request: Request, level: str, level_id: int):
    if level not in ("project", "step", "task", "agent") or not store._level_row(level, level_id):
        raise HTTPException(404, "There is no such level.")
    project_id = store.project_of(level, level_id)
    open_step = {"step": lambda: level_id, "task": lambda: store._level_row("task", level_id)["step_id"],
                 "agent": lambda: store.get_agent(level_id)["step_id"]}.get(level, lambda: None)()
    context = _frame(project_id, level, level_id, open_step)
    context.update(files=repo.files_of(project_id, level, level_id))
    return page(request, "files.html", **context)


@router.post("/projects/{project_id}/repo/{action}")
async def repo_action(project_id: int, action: str, branch: str = Form(""), address: str = Form(""),
                confirm: str = Form("")):
    """Branch (switch, new), Repo (push, force push, fork the repo), Roll back (soft, hard)."""
    _project(project_id)
    if action in ("force-push", "hard-reset") and confirm != "yes":
        raise HTTPException(400, "Confirm it in the window first. Nothing was changed.")
    try:
        if action == "switch":
            repo.switch(project_id, branch)
        elif action == "new-branch":
            repo.new_branch(project_id, branch)
        elif action == "remote":
            repo.set_remote(project_id, address)
        elif action in ("push", "force-push"):
            repo.push(project_id, force=action == "force-push")
        elif action == "fork":
            folder = store.get_project(project_id)["folder"]
            return RedirectResponse(f"/import?kind=folder&address={quote(folder)}", status_code=303)
        elif action in ("soft-reset", "hard-reset"):
            repo.reset(project_id, hard=action == "hard-reset")
        else:
            raise HTTPException(404, "There is no such action.")
    except ValueError as error:
        return RedirectResponse(f"/projects/{project_id}/repo?problem={quote(str(error))}", status_code=303)
    return RedirectResponse(f"/projects/{project_id}/repo", status_code=303)


@router.get("/projects/{project_id}/open/{path:path}", response_class=HTMLResponse)
async def open_file(request: Request, project_id: int, path: str):
    """A file to read and to edit."""
    _project(project_id)
    target = store.inside(project_id, path)
    if target is None or not target.is_file():
        raise HTTPException(404, "There is no such file in the project.")
    data = target.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = None
    context = _frame(project_id, "project", project_id, None)
    context.update(file_path=path, text=text, source=repo.source(project_id, path),
                   history=repo.git(store.get_project(project_id)["folder"], "log", "--format=%an, %ad: %s",
                                    "--date=format-local:%Y-%m-%d %H:%M", "--", path, check=False).splitlines())
    return page(request, "open.html", **context)


@router.post("/projects/{project_id}/open/{path:path}")
async def save_file(project_id: int, path: str, text: str = Form(...)):
    _project(project_id)
    try:
        repo.write_file(project_id, path, text.replace("\r\n", "\n").encode("utf-8"), f"Edit {path}")
    except ValueError as error:
        raise HTTPException(400, str(error))
    return RedirectResponse(f"/projects/{project_id}/open/{path}", status_code=303)


@router.post("/projects/{project_id}/upload")
async def add_files(project_id: int, folder: str = Form(""), files: list[UploadFile] = File(default=[])):
    _project(project_id)
    for upload in files:
        if upload.filename:
            path = f"{folder.strip().strip('/')}/{upload.filename}".lstrip("/")
            try:
                repo.write_file(project_id, path, await upload.read(), f"Add {path}")
            except ValueError as error:
                raise HTTPException(400, str(error))
    return RedirectResponse(f"/projects/{project_id}/repo", status_code=303)


@router.post("/projects/{project_id}/new-file")
async def new_file(project_id: int, path: str = Form(...)):
    _project(project_id)
    target = store.inside(project_id, path)
    if target is None:
        raise HTTPException(400, "A file must be inside the project's folder.")
    if target.exists():
        raise HTTPException(409, "There is a file there already.")
    try:
        repo.write_file(project_id, path, b"", f"New file {path}")
    except (ValueError, OSError) as error:
        raise HTTPException(400, f"That file could not be made: {error}")
    return RedirectResponse(f"/projects/{project_id}/open/{path.strip().lstrip('/')}", status_code=303)


@router.get("/projects/{project_id}/download/{path:path}")
async def download(project_id: int, path: str):
    target = store.inside(project_id, path)
    if target is None or not target.is_file():
        raise HTTPException(404, "There is no such file in the project.")
    return FileResponse(target, filename=target.name, media_type=mimetypes.guess_type(target.name)[0])


@router.get("/projects/{project_id}/download.zip")
async def download_all(project_id: int):
    project = _project(project_id)
    return FileResponse(repo.zip_of(project_id), filename=f"{store._slug(project['name'])}.zip")


# ---------- import a project

@router.get("/import", response_class=HTMLResponse)
async def import_form(request: Request, kind: str = "repo", address: str = ""):
    return page(request, "import.html", kind=kind, address=address, problem="")


@router.post("/import", response_class=HTMLResponse)
async def import_project(request: Request, kind: str = Form(...), address: str = Form(...)):
    try:
        found = repo.import_from(kind, address)
    except ValueError as error:
        return page(request, "import.html", kind=kind, address=address, problem=str(error))
    from urllib.parse import urlencode
    return RedirectResponse("/projects/new?" + urlencode({"imported": str(found), "address": address.strip()}),
                            status_code=303)
