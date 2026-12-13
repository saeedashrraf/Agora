"""Find: any item by its name, and anything that was said, across all projects."""

import json
import re

from markupsafe import Markup, escape

from .db import connect

SHOWN = 8                                  # results of each kind


def words(q: str) -> list[str]:
    return [w for w in (q or "").lower().split() if w][:6]


def _has(text: str, ws: list[str]) -> bool:
    low = (text or "").lower()
    return all(w in low for w in ws)


def marked(text: str, ws: list[str]) -> Markup:
    """The text, with each word found marked."""
    html = str(escape(text or ""))
    for w in sorted(set(ws), key=len, reverse=True):
        html = re.sub(f"({re.escape(str(escape(w)))})(?![^<]*>)", r"<mark>\1</mark>", html, flags=re.I)
    return Markup(html)


def _plain(text: str) -> str:
    """Said text as plain words: the strings of a form, without the marks for code, bold, lists and tables."""
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        data = None
    if isinstance(data, (dict, list)):
        strings = []
        def walk(x):
            if isinstance(x, str):
                strings.append(x)
            for v in (x.values() if isinstance(x, dict) else x if isinstance(x, list) else []):
                walk(v)
        walk(data)
        text = ". ".join(s for s in strings if s.strip())
    text = re.sub(r"```\w*|\*\*|__|`", " ", text or "")
    text = re.sub(r"^\s*(?:[-*]|\d+\.|#+)\s+", "", text, flags=re.M)
    return re.sub(r"\s*\|\s*", ", ", text)


def snippet(text: str, ws: list[str], width: int = 70) -> str:
    """A short piece of the text around the first word found, on one line."""
    flat = " ".join(_plain(text).split()).strip(", ")
    at = min((flat.lower().find(w) for w in ws if w in flat.lower()), default=0)
    start = max(0, at - width // 2)
    piece = flat[start:start + width * 2]
    return ("…" if start else "") + piece + ("…" if start + width * 2 < len(flat) else "")


def names(q: str) -> list[dict]:
    """Projects, steps, tasks, subtasks, councils and agents whose name holds every word; names that start with them first."""
    ws = words(q)
    if not ws:
        return []
    sql = [("Project", "select id, name, '' place, '/projects/' || id link from projects"),
           ("Step", "select s.id, s.name, p.name place, '/projects/' || p.id || '/steps/' || s.number link"
                    " from steps s join projects p on p.id = s.project_id"),
           ("Task", "select t.id, t.name, p.name || ' / ' || s.name place, '/tasks/' || t.id link from tasks t"
                    " join steps s on s.id = t.step_id join projects p on p.id = s.project_id"),
           ("Subtask", "select u.id, u.name, t.name place, '/tasks/' || t.id || '#sub' || u.id link from subtasks u"
                       " join tasks t on t.id = u.task_id"),
           ("Council", "select c.id, c.name, t.name place, '/councils/' || c.id link from councils c join tasks t on t.id = c.task_id"),
           ("Agent", "select a.id, a.name, t.name place, '/agents/' || a.id link from agents a join tasks t on t.id = a.task_id")]
    found = []
    with connect() as con:
        for kind, query in sql:
            for row in con.execute(query):
                name = str(row["name"] or "").removeprefix("Council: ")
                if _has(name, ws):
                    found.append({"kind": kind, "name": name, "place": row["place"], "link": row["link"],
                                  "rank": (not name.lower().startswith(ws[0]), len(name))})
    return sorted(found, key=lambda f: f["rank"])[:SHOWN]


def said(q: str) -> list[dict]:
    """Messages to agents and talk in councils that hold every word, newest first."""
    ws = words(q)
    if not ws:
        return []
    like = "%" + ws[0].replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    found = []
    with connect() as con:
        for m in con.execute("select m.id, m.agent_id, m.sender, m.text, m.created_at at, a.name who from messages m"
                             " join agents a on a.id = m.agent_id where m.hidden = 0 and m.text like ? escape '\\'"
                             " order by m.id desc limit 300", (like,)):
            if _has(m["text"], ws):
                found.append({"who": "You" if m["sender"] == "owner" else m["who"], "text": snippet(m["text"], ws),
                              "place": f"with {m['who']}", "link": f"/agents/{m['agent_id']}#m{m['id']}", "at": m["at"]})
        for t in con.execute("select k.id, k.council_id, k.sender, k.text, k.round, k.created_at at, a.name who, c.name council"
                             " from talk k join councils c on c.id = k.council_id left join agents a on a.id = k.agent_id"
                             " where k.hidden = 0 and k.sender != 'agora' and k.text like ? escape '\\'"
                             " order by k.id desc limit 300", (like,)):
            if _has(t["text"], ws):
                found.append({"who": t["who"] or "You", "text": snippet(t["text"], ws),
                              "place": f"in {str(t['council']).removeprefix('Council: ')}, round {t['round']}",
                              "link": f"/councils/{t['council_id']}?view=discussion#t{t['id']}", "at": t["at"]})
    return sorted(found, key=lambda f: f["at"], reverse=True)[:SHOWN]
