"""The project foundation: what every agent after Understanding builds on.

Four short parts, drafted in Understanding and edited by the owner: References
(things like what is wanted, to follow), Language (the project's own terms),
Style (how drawings and text look) and Blocks (the fixed starting pieces).
They are confirmed with the understanding and kept as files. An agent can
propose a change, which waits for the owner.
"""

import json
from pathlib import Path

from . import prompts, repo, store
from .db import connect

DRAFTS_ITSELF = True        # the tests turn this off: the first draft is then asked for by hand
PARTS = [("references", "References", "Things like what you want to build, for agents to follow"),
         ("language", "Language", "The project's own terms, and what each means"),
         ("style", "Style", "How drawings and text look"),
         ("blocks", "Blocks", "The fixed starting pieces: formats, structure, tools")]
NAMES = {key: name for key, name, _ in PARTS}


def path_of(part: str) -> str:
    return f"docs/foundation/{part}.md"


RULES_HEAD = "Rules for every name and text:"


def language_start() -> str:
    """What the Language part starts with: the glossary's rules."""
    return RULES_HEAD + "\n" + "\n".join(f"{n}. {rule}" for n, rule in enumerate(prompts.glossary()[0], 1))


def get(project_id: int) -> dict:
    """The foundation: its state, each part's text, and the changes that wait for the owner."""
    with connect() as con:
        rows = {r["part"]: r["text"] for r in con.execute("select part, text from foundation where project_id = ?", (project_id,))}
        state = con.execute("select foundation_state from projects where id = ?", (project_id,)).fetchone()[0]
        waiting = [dict(r) for r in con.execute(
            "select * from foundation_changes where project_id = ? and state = 'Waiting' order by id", (project_id,))]
    drafted = any(text.strip() for text in rows.values())            # the glossary's rules alone are not a draft
    rows.setdefault("language", language_start())                    # Language starts with the glossary's rules
    parts = [{"key": key, "name": name, "about": about, "text": rows.get(key, ""), "path": path_of(key)} for key, name, about in PARTS]
    return {"state": state or ("Draft" if drafted else "Not drafted"), "parts": parts, "drafted": drafted, "waiting": waiting}


def set_part(project_id: int, part: str, text: str) -> None:
    if part not in NAMES:
        raise ValueError("The foundation has four parts: References, Language, Style and Blocks.")
    with connect() as con:
        con.execute("delete from foundation where project_id = ? and part = ?", (project_id, part))
        con.execute("insert into foundation (project_id, part, text) values (?, ?, ?)", (project_id, part, text.strip()))
        if not con.execute("select foundation_state from projects where id = ?", (project_id,)).fetchone()[0]:
            con.execute("update projects set foundation_state = 'Draft' where id = ?", (project_id,))
    if get(project_id)["state"] == "Confirmed":
        write(project_id, f"Change the foundation: {NAMES[part]}")


def write(project_id: int, commit: str | None = None) -> list[str]:
    """Keep each part as a file in the project folder; with `commit`, commit them under that message."""
    project = store.get_project(project_id)
    paths = []
    for part in get(project_id)["parts"]:
        if not part["text"].strip():
            continue
        target = Path(project["folder"], part["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"# {part['name']}\n\n{part['text'].strip()}\n", encoding="utf-8")
        paths.append(part["path"])
    if commit and paths:
        repo.commit(project_id, commit, "Agora", paths=paths)
    return paths


def confirm(project_id: int) -> list[str]:
    """Confirmed with the understanding: its files are written, to be saved with it."""
    paths = write(project_id)
    with connect() as con:
        con.execute("update projects set foundation_state = 'Confirmed' where id = ?", (project_id,))
    return paths


def words(project_id: int) -> str:
    """The foundation as every later agent is given it; empty while nothing is written."""
    parts = [p for p in get(project_id)["parts"] if p["text"].strip()]
    if not parts:
        return ""
    return "The project foundation, which everything here builds on:\n\n" + \
        "\n\n".join(f"## {p['name']}\n{p['text'].strip()}" for p in parts)


def files(project_id: int) -> list[str]:
    """The foundation's files that exist, for a council's members to read."""
    project = store.get_project(project_id)
    return [p["path"] for p in get(project_id)["parts"] if Path(project["folder"], p["path"]).is_file()]


def about(project_id: int, thoughts: str = "") -> str:
    """What the agent that drafts the foundation is told: the idea, the conversation so far, the material."""
    project = store.get_project(project_id)
    step = store.get_step(project_id, 1)
    listener = next((a for t in step["tasks"] for a in t["agents"] if a["mode"] == "understand"), None)
    lines = [f"The idea: {project['idea']}", ""]
    latest = store.latest_say_back(listener["id"]) if listener else None
    if latest:
        from . import say_back
        lines += ["The understanding so far:", say_back.as_markdown(latest), ""]
    if listener:
        said = [m["text"] for m in store.messages(listener["id"]) if m["sender"] == "owner"]
        lines += ["What the person said, in order:", *[f"- {' '.join(t.split())[:1500]}" for t in said], ""]
    given = store.material(project_id)
    lines += ["Material the person gave:", *([f"- {g['target']}" for g in given] or ["- none"]), ""]
    now = [p for p in get(project_id)["parts"] if p["text"].strip()]
    if now:
        lines += ["The foundation now:", *[f"## {p['name']}\n{p['text']}" for p in now], ""]
    lines += [f"The person's thoughts: {' '.join(thoughts.split()) or 'none'}"]
    return "\n".join(lines)


def save_draft(project_id: int, text: str) -> bool:
    """Read the drafted parts from an answer and keep them. False when none could be read."""
    found = prompts.parse(text)
    got = {key: str(found[key]).strip() for key in NAMES if str(found.get(key) or "").strip()}
    if "language" in got and RULES_HEAD not in got["language"]:      # a draft adds the project's terms under the rules, and keeps them
        now = next(p["text"] for p in get(project_id)["parts"] if p["key"] == "language")
        rules = now if RULES_HEAD in now and "\n\nTerms:" not in now else language_start()
        got["language"] = rules.split("\n\nTerms:")[0].rstrip() + "\n\nTerms:\n" + got["language"]
    for key, value in got.items():
        set_part(project_id, key, value)
    return bool(got)


def propose(project_id: int, agent: dict, asked: dict) -> int | None:
    """An agent's change to the foundation: a line to add to one part, with its reason. It waits for the owner."""
    part, text = str(asked.get("part") or "").lower().strip(), str(asked.get("text") or "").strip()
    if part not in NAMES or not text:
        return None
    with connect() as con:
        return con.execute("insert into foundation_changes (project_id, agent_id, by, part, text, reason) values (?, ?, ?, ?, ?, ?)",
                           (project_id, agent["id"], agent["name"], part, text, str(asked.get("reason") or "").strip())).lastrowid


def decide(change_id: int, approve: bool) -> int:
    """The owner approves a proposed change, which is added to its part, or declines it. Returns the project."""
    with connect() as con:
        row = con.execute("select * from foundation_changes where id = ? and state = 'Waiting'", (change_id,)).fetchone()
        if not row:
            raise ValueError("There is no such change waiting.")
        con.execute("update foundation_changes set state = ? where id = ?", ("Approved" if approve else "Declined", change_id))
    if approve:
        now = next(p["text"] for p in get(row["project_id"])["parts"] if p["key"] == row["part"])
        set_part(row["project_id"], row["part"], (now.rstrip() + "\n" if now.strip() else "") + row["text"])
    return row["project_id"]
