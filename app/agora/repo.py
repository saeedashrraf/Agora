"""A project's files and its git repo (slice 6).

Every change to the folder is committed under the name of whoever made it, an
agent or the owner, and noted with the message it came from, so every file
leads back to its discussion.
"""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import config, store
from .db import connect


def git(folder: str, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", "-c", "user.name=Agora", "-c", "user.email=agora@localhost", *args],
                          cwd=folder, capture_output=True, text=True, env={**os.environ, "TZ": "UTC"})
    if check and done.returncode:
        raise ValueError((done.stderr or done.stdout).strip() or "git failed")
    return done.stdout.strip()


def _folder(project_id: int) -> str:
    return store.get_project(project_id)["folder"]


def commit(project_id: int, message: str, who: str, paths: list[str] | None = None,
           agent_id: int | None = None, message_id: int | None = None) -> str | None:
    """Commit what changed, under who's name, and note each file with the
    discussion it came from. Returns the commit, or None when nothing changed."""
    folder = _folder(project_id)
    git(folder, "add", "-A", *(["--", *paths] if paths else []))
    if not git(folder, "status", "--porcelain", check=False):
        return None
    if not git(folder, "diff", "--cached", "--name-only", check=False):
        return None
    git(folder, "-c", f"user.name={who}", "commit", "-q", "-m", message)
    changed = git(folder, "show", "--name-status", "--format=", "HEAD").splitlines()
    with connect() as con:
        for line in changed:
            status, path = line.split("\t", 1)
            action = {"A": "made", "D": "deleted"}.get(status[0], "changed")
            con.execute("insert into files (project_id, path, action, who, agent_id, message_id) values (?, ?, ?, ?, ?, ?)",
                        (project_id, path.split("\t")[-1], action, who, agent_id, message_id))
    return git(folder, "rev-parse", "HEAD")


_seen: dict[str, tuple] = {}


def _tracked_and_log(folder: str) -> tuple[list[str], str]:
    """git ls-files and git log, asked again only when the repo has changed
    (each call is slow on Windows, and every page shows files)."""
    git_dir = os.path.join(folder, ".git")
    stamp = tuple(os.stat(os.path.join(git_dir, name)).st_mtime_ns if os.path.exists(os.path.join(git_dir, name)) else 0
                  for name in ("index", "HEAD", os.path.join("logs", "HEAD")))
    found = _seen.get(folder)
    if found and found[0] == stamp:
        return found[1], found[2]
    tracked = [p for p in git(folder, "ls-files", check=False).splitlines() if p]
    log = git(folder, "log", "--name-only", "--format=@%an|%ad", "--date=format-local:%Y-%m-%d %H:%M", check=False)
    _seen[folder] = (stamp, tracked, log)
    return tracked, log


def files_of(project_id: int, level: str = "project", level_id: int | None = None) -> list[dict]:
    """The files in the folder, each with who made or changed it last and when.
    Inside a step, task or agent: only the files its agents made or changed."""
    folder = _folder(project_id)
    tracked, log = _tracked_and_log(folder)
    last = {}
    who = when = ""
    for line in log.splitlines():
        if line.startswith("@"):
            who, when = line[1:].split("|", 1)
        elif line and line not in last:
            last[line] = {"who": who, "at": when}
    noted = {}
    with connect() as con:
        for row in con.execute("select f.*, a.task_id, t.step_id from files f left join agents a on a.id = f.agent_id"
                               " left join tasks t on t.id = a.task_id where f.project_id = ? order by f.id", (project_id,)):
            noted.setdefault(row["path"], []).append(dict(row))
    out = []
    for path in tracked:
        rows = noted.get(path, [])
        if level != "project":
            key = {"step": "step_id", "task": "task_id", "agent": "agent_id"}[level]
            if not any(r[key] == level_id for r in rows):
                continue
        latest = rows[-1] if rows else None
        out.append({"path": path, "who": latest["who"] if latest else last.get(path, {}).get("who", ""),
                    "at": latest["at"] if latest else last.get(path, {}).get("at", ""),
                    "source": source(project_id, path)})
    return out


def source(project_id: int, path: str) -> str | None:
    """The discussion a file came from: the agent's message that made it."""
    with connect() as con:
        row = con.execute("select agent_id, message_id from files where project_id = ? and path = ?"
                          " and agent_id is not null order by id desc limit 1", (project_id, path)).fetchone()
    if not row:
        return None
    return f"/agents/{row['agent_id']}" + (f"#m{row['message_id']}" if row["message_id"] else "")


def write_file(project_id: int, path: str, content: bytes, message: str) -> str:
    target = store.inside(project_id, path)
    if target is None:
        raise ValueError("A file must be inside the project's folder.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    commit(project_id, message, config.DEFAULT_USER, paths=[str(target.relative_to(_folder(project_id)))])
    return str(target.relative_to(_folder(project_id)))


# ---------- branches, push, reset

def state(project_id: int) -> dict:
    folder = _folder(project_id)
    branch = git(folder, "branch", "--show-current", check=False) or "main"
    branches = [b.strip("* ").strip() for b in git(folder, "branch", check=False).splitlines()]
    remote = git(folder, "remote", "get-url", "origin", check=False)
    upstream = git(folder, "rev-parse", "--abbrev-ref", "@{upstream}", check=False)
    span = f"{upstream}..HEAD" if upstream else "HEAD"
    count = git(folder, "rev-list", "--count", span, check=False)
    return {"branch": branch, "branches": branches, "remote": remote,
            "unpushed": int(count) if count.isdigit() else 0}


def switch(project_id: int, branch: str) -> None:
    git(_folder(project_id), "checkout", "-q", branch)


def new_branch(project_id: int, branch: str) -> None:
    git(_folder(project_id), "checkout", "-q", "-b", branch.strip())


def set_remote(project_id: int, address: str) -> None:
    folder = _folder(project_id)
    git(folder, "remote", "remove", "origin", check=False)
    git(folder, "remote", "add", "origin", address.strip())


def push(project_id: int, force: bool = False) -> str:
    folder = _folder(project_id)
    branch = state(project_id)["branch"]
    return git(folder, "push", *(["--force"] if force else []), "-u", "origin", branch)


def lost_by(project_id: int, how: str) -> list[str]:
    """What a hard reset or a force push would lose, in plain lines."""
    folder = _folder(project_id)
    if how == "hard":
        return [l for l in git(folder, "status", "--porcelain", check=False).splitlines()] + \
            [git(folder, "log", "-1", "--format=The last commit: %s", check=False)]
    upstream = git(folder, "rev-parse", "--abbrev-ref", "@{upstream}", check=False)
    if not upstream:
        return ["Nothing on the remote yet."]
    gone = git(folder, "log", "--format=%s", f"HEAD..{upstream}", check=False).splitlines()
    return [f"The remote's commit: {g}" for g in gone] or ["Nothing: the remote has no commit you lack."]


def reset(project_id: int, hard: bool) -> None:
    folder = _folder(project_id)
    if git(folder, "rev-list", "--count", "HEAD", check=False) in ("", "1"):
        raise ValueError("There is no earlier commit to go back to.")
    git(folder, "reset", "--hard" if hard else "--soft", "HEAD~1")


def zip_of(project_id: int) -> Path:
    """The folder, without its git history, as one zip file."""
    folder = Path(_folder(project_id))
    out = Path(tempfile.mkdtemp()) / folder.name
    shutil.make_archive(str(out), "zip", folder, logger=None)
    return out.with_suffix(".zip")


# ---------- import a project from a repo or a folder

def import_from(kind: str, address: str) -> Path:
    """Copy a repo or a folder into Agora's import area. Returns where it is."""
    address = address.strip()
    target = config.home() / "imports" / next(tempfile._get_candidate_names())
    target.parent.mkdir(parents=True, exist_ok=True)
    if kind == "repo":
        done = subprocess.run(["git", "clone", "-q", "--depth", "1", address, str(target)],
                              capture_output=True, text=True)
        if done.returncode:
            raise ValueError(f"Could not get the repo: {done.stderr.strip()}")
    elif kind == "folder":
        source = Path(address).expanduser()
        if not source.is_dir():
            raise ValueError("There is no such folder on this computer.")
        shutil.copytree(source, target, ignore=shutil.ignore_patterns(".git"))
    else:
        raise ValueError("Choose a repo or a folder.")
    if (target / ".git").exists():
        from .past import remove_tree
        remove_tree(target / ".git")
    return target


def bring_in(project_id: int, imported: str, address: str) -> None:
    """Put an imported repo or folder into a new project's folder."""
    source = Path(imported)
    if config.home() / "imports" not in source.parents or not source.is_dir():
        raise ValueError("That import is not there any more.")
    shutil.copytree(source, _folder(project_id), dirs_exist_ok=True)
    from .past import remove_tree
    remove_tree(source)
    commit(project_id, f"Import from {address}", config.DEFAULT_USER)
