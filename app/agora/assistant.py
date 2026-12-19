"""The Assistant: one agent, opened from any page, that changes the open
project or Agora itself when the owner asks.

It changes a project by Agora's own actions, called on the running instance. It
changes Agora by editing its files; Agora commits each such change by itself,
so it can be undone, and pushes it to GitHub when the owner keeps it. A change
to Agora's logic takes a restart, which Agora does itself once it loads and
nothing else is running. The Assistant keeps one conversation and a memory
file the owner can read, change and reset.
"""

import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from . import config, prompts, providers, store
from .db import connect

ROOT = Path(__file__).resolve().parents[2]      # Agora's own repo: the folder that holds app/
RESTART = 3                                     # the exit code that asks the starter to start Agora again
_turn: asyncio.Task | None = None
state = {"thinking": False, "problem": "", "restart": "", "live": {}}      # restart: "", "waiting", or why it cannot


def memory_path() -> Path:
    return Path(config.home()) / "assistant-memory.md"


def memory() -> str:
    path = memory_path()
    return path.read_text(encoding="utf-8") if path.exists() else ""


def set_memory(text: str) -> None:
    memory_path().parent.mkdir(parents=True, exist_ok=True)
    memory_path().write_text(text.strip() + ("\n" if text.strip() else ""), encoding="utf-8")


def choice() -> dict:
    """The model and effort the owner chose for the Assistant; without one, the first model Agora knows."""
    models = store.saved_models()[0]
    chosen = store.setting("assistant-model", None) or (models[0].id if models else "")
    return {"model": chosen, "effort": store.setting("assistant-effort", "medium"), "models": models}


def messages() -> list[dict]:
    with connect() as con:
        rows = [dict(r) for r in con.execute("select * from assistant_messages order by id")]
    for row in rows:
        row["steps"] = json.loads(row["steps"]) if row["steps"] else []
        row["files"] = json.loads(row["files"]) if row["files"] else []
    return rows


def spent() -> float:
    with connect() as con:
        return con.execute("select coalesce(sum(money), 0) from assistant_messages").fetchone()[0]


def _add(sender: str, text: str, **more) -> int:
    for key in ("steps", "files"):
        if key in more:
            more[key] = json.dumps(more[key]) if more[key] else None
    keys = ["sender", "text", *more]
    with connect() as con:
        return con.execute(f"insert into assistant_messages ({', '.join(keys)}) values ({', '.join('?' * len(keys))})",
                           (sender, text, *more.values())).lastrowid


def reset() -> None:
    """Forget the conversation and the memory. Changes already made stay, and can no longer be undone from here."""
    with connect() as con:
        con.execute("delete from assistant_messages")
    for key in ("assistant-session", "assistant-compact", "assistant-context"):
        store.set_setting(key, None)
    set_memory("")


# ---------- how full its memory is, and compacting it

WINDOW = 200_000                                # the usual limit, until a turn says its model's own


def _tokens(text: str) -> int:
    return len(text or "") // 4 + 1             # near enough: about four characters to a token


def context() -> dict:
    """How full the Assistant's memory is: what its last turn held against its model's limit."""
    found = store.setting("assistant-context", None) or {}
    window = found.get("window") or WINDOW
    pct = min(100, round(100 * found.get("used", 0) / window))
    return {"used": found.get("used", 0), "window": window, "pct": pct,
            "level": "red" if pct >= 80 else "yellow" if pct >= 50 else "green"}


def _trail(steps: list[dict]) -> str:
    """One line of what a turn did: the files it changed, then added, then read, then the tests it ran."""
    def name(path: str) -> str:
        return path.replace("\\", "/").rsplit("/", 1)[-1]
    changed, added, read, ran = [], [], [], []
    for s in steps or []:
        tool, given = s.get("tool", ""), s.get("input", "")
        if tool == "Edit":
            changed.append(name(given))
        elif tool == "Write":
            (changed if name(given) in read + changed else added).append(name(given))
        elif tool == "Read":
            read.append(name(given))
        elif tool in ("Bash", "PowerShell") and "pytest" in given:
            ran += [name(t) for t in re.findall(r"tests/[\w./-]+\.py", given)] or ["tests"]
    parts = [(label, list(dict.fromkeys(found))) for label, found in
             (("Changed", changed), ("Added", added), ("Read", read), ("Ran", ran))]
    return " · ".join(f"{label}: {', '.join(found)}" for label, found in parts if found)


def _history(said: list[dict]) -> list[dict]:
    """What the Assistant is given of the conversation when it starts afresh:
    since the last compact only, with its summary first. Each of its answers
    keeps one line of the files it changed and the tests it ran."""
    kept = store.setting("assistant-compact", None) or {}
    out = [{"sender": "owner", "text": "Earlier in this conversation, in short:\n" + kept["summary"]}] if kept.get("summary") else []
    for m in said:
        if m["id"] <= kept.get("after", 0) or m["id"] in kept.get("skip", []):
            continue
        trail = _trail(m.get("steps")) if m["sender"] != "owner" else ""
        out.append({"sender": m["sender"] if m["sender"] == "owner" else "agent",
                    "text": m["text"] + (f"\n({trail})" if trail else "")})
    return out


def compact_plan(pct: int) -> dict:
    """What compacting to pct of the limit keeps: the newest messages word for
    word, and a summary of the older ones where they do not all fit."""
    pct = max(0, min(99, int(pct)))
    kept = store.setting("assistant-compact", None) or {}
    said = [m for m in messages() if m["id"] > kept.get("after", 0) and m["id"] not in kept.get("skip", [])]
    old = _tokens(kept.get("summary", "")) if kept.get("summary") else 0
    total = old + sum(_tokens(m["text"]) for m in said)
    window = context()["window"]
    budget = window * pct // 100
    whole = [m for m in said]
    if pct == 0:
        whole, summary = [], 0
    elif total <= budget:
        summary = 0
    else:                                       # the newest fit in 60%; the rest becomes a summary in 40%
        whole, room = [], budget * 6 // 10
        for m in reversed(said):
            if room - _tokens(m["text"]) < 0:
                break
            room -= _tokens(m["text"])
            whole.insert(0, m)
        summary = max(100, budget - sum(_tokens(m["text"]) for m in whole))
    fits = next((p for p in range(1, 100) if total <= window * p // 100), 99)   # the least that keeps every message
    return {"pct": pct, "whole": len(whole), "summed": len(said) - len(whole) + (1 if old else 0) if pct else 0,
            "words": summary * 3 // 4, "after": whole[0]["id"] - 1 if whole else (said[-1]["id"] if said else kept.get("after", 0)),
            "suggest": 0 if not said else min(fits, 30), "chat": round(100 * total / window), "messages": len(said)}


async def compact(pct: int) -> dict:
    """Start the Assistant afresh with only what the plan keeps. The conversation
    on screen stays; what the Assistant read and ran inside its turns is gone."""
    if state["thinking"]:
        raise ValueError("Wait until the Assistant has answered.")
    plan = compact_plan(pct)
    kept = store.setting("assistant-compact", None) or {}
    summary = ""
    if plan["pct"] and plan["summed"]:
        older = _history([m for m in messages() if m["id"] <= plan["after"]])
        chosen = choice()
        reply = await providers.get(chosen["model"]).complete(
            prompts.system("compact"), [*older, {"sender": "owner", "text": f"Sum it up in at most {plan['words']} words."}],
            model=chosen["model"], effort="low")
        summary = reply.text.strip()
        found = store.prices_for(chosen["model"]) or {}
        _add("agent", f"Compacted: {plan['summed']} older messages are now a summary of about {len(summary.split())} words.",
             money=reply.money(found.get("input_per_m", 0.0), found.get("output_per_m", 0.0)))
    else:
        _add("agent", "Compacted: I start again from nothing but my memory file." if not plan["pct"]
             else "Compacted: our messages are kept word for word.")
    last = messages()[-1]["id"]
    store.set_setting("assistant-compact", {"after": plan["after"] if plan["pct"] else last, "summary": summary,
                                            "skip": [*kept.get("skip", []), last]})
    store.set_setting("assistant-session", None)       # its old session held every file and picture of its turns
    used = _tokens(system()) + sum(_tokens(m["text"]) for m in _history(messages()))
    store.set_setting("assistant-context", {"used": used, "window": context()["window"]})
    return plan


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")


def _as_owner() -> list[str]:
    """Commits are the owner's, under the git name and email set on this computer;
    only where none is set do they go in as the Assistant."""
    if _git("config", "user.email").stdout.strip():
        return []
    return ["-c", "user.name=Assistant", "-c", "user.email=assistant@agora.local"]


def is_repo() -> bool:
    return (ROOT / ".git").exists()


def routes() -> str:
    """Agora's own actions, as the Assistant is told them: each address a form posts to."""
    from .web import app
    found = sorted({r.path for r in app.routes if "POST" in (getattr(r, "methods", None) or ()) and not r.path.startswith("/assistant")})
    return "\n".join(found)


def system() -> str:
    port = os.environ.get("AGORA_PORT", "8765")
    here = Path(__file__).parent
    brief = "\n\n".join((here / name).read_text(encoding="utf-8") for name in ("assistant.md", "glossary.md"))
    return prompts.system("assistant") + f"""

{brief}

Agora runs at http://127.0.0.1:{port}. Its code is in {ROOT} (the app is in app/agora: \
routes in web*.py, pages in templates/, look in static/).

The addresses Agora's forms post to:
{routes()}"""


def say(text: str, page: str) -> None:
    """The owner's request. The Assistant answers in the background."""
    global _turn
    if state["thinking"]:
        raise ValueError("The Assistant is still working on the last request.")
    _add("owner", text.strip(), page=page)
    state.update(thinking=True, problem="", live={})       # live: its thinking and steps so far, shown while it works
    _turn = asyncio.create_task(_answer())
    from . import runner
    runner._turns["assistant"] = _turn                     # so the tests, and a restart, wait for it


async def _answer() -> None:
    try:
        await _work()
    except providers.ProviderError as error:
        state["problem"] = str(error)
    finally:
        state["thinking"] = False


async def _work() -> None:
    asked = [m for m in messages() if m["sender"] == "owner"][-1]
    chosen = choice()
    provider = providers.get(chosen["model"])
    session = store.setting("assistant-session", None)
    kept = memory().strip()
    new = (f"The page that is open: {asked['page'] or 'not known'}\n"
           f"Your memory file says:\n{kept or '(nothing yet)'}\n\nThe request:\n{asked['text']}")
    history = _history(messages()[:-1])
    before = _git("rev-parse", "HEAD").stdout.strip() if is_repo() else ""
    ask = lambda msgs, sess: provider.complete(system(), msgs, model=chosen["model"], effort=chosen["effort"],
                                               folder=str(ROOT), work=True, session=sess, live=state["live"])
    try:
        reply = await ask([{"sender": "owner", "text": new}] if session else [*history, {"sender": "owner", "text": new}],
                          {"id": session})
    except providers.ProviderError:
        if not session:
            raise
        reply = await ask([*history, {"sender": "owner", "text": new}], {"id": None})      # its session is gone: from the record
    store.set_setting("assistant-session", reply.session)
    store.set_setting("assistant-context", {"used": reply.context or reply.tokens,
                                            "window": reply.window or context()["window"]})
    found = store.prices_for(chosen["model"]) or {}
    money = reply.money(found.get("input_per_m", 0.0), found.get("output_per_m", 0.0))
    lines = reply.text.splitlines()
    named = [l.split("COMMIT:", 1)[1].strip() for l in lines if l.strip().startswith("COMMIT:")]
    if named:                                                # the commit's name, not for the owner to read
        lines = [l for l in lines if not l.strip().startswith("COMMIT:")]
        reply.text = "\n".join(lines).strip()
    commit, files = _commit(next((n for n in named if n), "") or asked["text"], before)
    remember = [l.split("REMEMBER:", 1)[1].strip() for l in lines if l.strip().startswith("REMEMBER:")]
    if remember:
        set_memory("\n".join([kept, *(f"- {r}" for r in remember if r)]).strip())
        reply.text = "\n".join(l for l in lines if not l.strip().startswith("REMEMBER:")).strip() or "Noted."
    _add("agent", reply.text, thinking=reply.thinking or None, steps=reply.steps, money=money, commit_sha=commit, files=files)
    if any(f.endswith(".py") for f in files):
        request_restart()


def _commit(request: str, before: str) -> tuple[str | None, list[str]]:
    """Commit what the Assistant changed in Agora's files, by itself, so it can be undone. Returns the commit and its files."""
    if not is_repo():
        return None, []
    _git("add", "-A")
    if not _git("status", "--porcelain").stdout.strip():
        now = _git("rev-parse", "HEAD").stdout.strip()             # it may have committed itself
        if now == before:
            return None, []
    else:
        subject = " ".join(request.split())[:72]          # the Assistant's own name for it, else the request
        _git(*_as_owner(), "commit", "-q", "-m", subject)
    sha = _git("rev-parse", "HEAD").stdout.strip()
    files = [f for f in _git("diff", "--name-only", before, sha).stdout.splitlines() if f] if before else []
    return sha, files


def undo(message_id: int) -> None:
    """Take back one change to Agora's files, as a new commit. Later changes stay."""
    row = next((m for m in messages() if m["id"] == message_id), None)
    if not row or not row["commit_sha"] or row["undone"]:
        raise ValueError("There is no change to undo here.")
    done = _git(*_as_owner(), "revert", "--no-edit", row["commit_sha"])
    if done.returncode != 0:
        _git("revert", "--abort")
        raise ValueError("It cannot be undone by itself: a later change built on it. Ask the Assistant to take it back.")
    with connect() as con:
        con.execute("update assistant_messages set undone = 1 where id = ?", (message_id,))
    if any(f.endswith(".py") for f in row["files"]):
        request_restart()


def keep() -> str:
    """Push every change that is committed to GitHub, so it lasts. Returns what git said when it failed."""
    done = _git("push", "origin", "HEAD")
    if done.returncode != 0:
        raise ValueError("GitHub did not take it: " + (done.stderr.strip().splitlines() or ["no reason given"])[-1])
    with connect() as con:
        con.execute("update assistant_messages set pushed = 1 where commit_sha is not null")
    return "Pushed"


def unpushed() -> int:
    with connect() as con:
        return con.execute("select count(*) from assistant_messages where commit_sha is not null and pushed = 0").fetchone()[0]


def loads() -> str:
    """Whether Agora's code, as changed, still loads; the error when it does not."""
    done = subprocess.run([sys.executable, "-c", "import agora.web"], cwd=str(ROOT / "app"), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env={**os.environ, "AGORA_CHECK": "1"})
    return "" if done.returncode == 0 else (done.stderr.strip().splitlines() or ["It does not load."])[-1]


def request_restart() -> None:
    """A change to Agora's logic was made: start Agora again once it loads and nothing else is running."""
    if not os.environ.get("AGORA_CHILD"):
        state["restart"] = "Stop Agora and start it again to use the change."
        return
    problem = loads()
    if problem:
        state["restart"] = f"The change does not load, so Agora was not started again: {problem}"
        return
    state["restart"] = "waiting"
    asyncio.create_task(_restart_when_quiet())


async def _restart_when_quiet() -> None:
    from . import runner
    await asyncio.sleep(0.2)
    while any(not t.done() for key, t in runner._turns.items() if key != "assistant") or \
            any(not t.done() for t in [*runner._rounds.values(), *runner._jobs]):
        await asyncio.sleep(0.5)
    os._exit(RESTART)


def restart_now() -> None:
    """Start Agora again without waiting for the agents that are working; their turns are taken up again after."""
    if os.environ.get("AGORA_CHILD") and not loads():
        os._exit(RESTART)
