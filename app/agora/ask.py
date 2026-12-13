"""Ask: a question about the project, answered from the project's own record.

Agora finds the passages of the record that match the question best (BM25, on words),
sends only those to an agent, and keeps the numbered sources with the answer, so each
part of it can be traced back to where it was said (rule 7). Short input is followed
better than long, so only the best few passages are sent.
"""

import json
import math
import re
from collections import Counter
from pathlib import Path

from . import prompts, providers, say_back, store
from .db import connect

prompts.PROMPTS["ask"] = """You answer the person's question about their own project, from the \
numbered excerpts of its record below and nothing else. Lead with the answer in one line of at most \
25 words, then at most five points. After each claim, put the number of the excerpt it comes from, \
like [2]. If the excerpts do not answer the question, say so in one line and say what is missing. \
Do not guess."""
prompts.SHAPED.add("ask")

TABLE = """create table if not exists asks (
    id integer primary key autoincrement,
    project_id integer not null,
    question text not null,
    answer text not null,
    sources text not null,               -- JSON: the numbered excerpts sent, each with where it was said
    sent text not null,                  -- what the agent was sent, as it was sent
    model text not null default '',
    tokens_in integer not null default 0,
    tokens_out integer not null default 0,
    money real not null default 0,
    asked_at text not null default (datetime('now')))"""
STOP = set("a an and are as at be but by do does did for from had has have how i if in into is it its me my no not of "
           "on or our so than that the their them then there these they this to was we were what when where which who "
           "why will with you your".split())
TOP = 6                                   # passages sent with a question
SIZE = 110                                # words in a passage, at most


def _words(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z0-9]+", (text or "").lower()):
        if len(w) < 2 or w in STOP:
            continue
        for end in ("ing", "ed", "es", "s"):            # a light stem: book, books, booked, booking
            if len(w) > len(end) + 3 and w.endswith(end):
                w = w[: -len(end)]
                break
        out.append(w)
    return out


def _plain(text: str) -> str:
    """A message as words to search: the readable fields of a form, or the text as it is."""
    found = prompts.parse(text)
    if not found:
        return text
    said = say_back.read(text)
    if said and said.readable:
        return " ".join([said.understood, *said.assumptions, *said.flags])
    strings = []
    def walk(x):
        if isinstance(x, str):
            strings.append(x)
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(found)
    return ". ".join(s for s in strings if s.strip())


def _clean(text: str) -> str:
    """A passage as plain words: no marks for bold, tables or code fences, and a vote said in words."""
    lines = []
    for line in (text or "").splitlines():
        if re.match(r"^\s*\|?\s*:?-{3,}", line) or line.strip().startswith("```"):
            continue
        vote = re.match(r"^VOTE:\s*(.*?)\s*\|\s*(for|against)\s*\|\s*(.*)$", line.strip(), re.I)
        if vote:
            line = f"Votes {vote.group(2).lower()} “{vote.group(1)}”: {vote.group(3)}"
        line = re.sub(r"\*\*|__|`", "", line).replace(" | ", ", ").strip(" |")
        lines.append(line)
    return " ".join(l for l in lines if l.strip())


def _chunks(text: str) -> list[str]:
    words = (text or "").split()
    return [" ".join(words[i:i + SIZE]) for i in range(0, len(words), SIZE)] or []


def passages(project_id: int) -> list[dict]:
    """The project's record as short passages, each with where it was said and a link to it."""
    project = store.get_project(project_id)
    out = []
    add = lambda where, text, link: out.extend({"where": where, "text": c, "link": link} for c in _chunks(_clean(text)))
    add("Your idea", project.get("idea") or "", f"/projects/{project_id}")
    with connect() as con:
        for m in con.execute("select m.*, a.name agent_name from messages m join agents a on a.id = m.agent_id"
                             " join tasks t on t.id = a.task_id join steps s on s.id = t.step_id"
                             " where s.project_id = ? and m.hidden = 0 order by m.id", (project_id,)):
            who = "You" if m["sender"] == "owner" else m["agent_name"]
            add(f"{who}, to {m['agent_name']}, {m['created_at']}" if who == "You" else f"{who}, {m['created_at']}",
                _plain(m["text"]), f"/agents/{m['agent_id']}#m{m['id']}")
        for t in con.execute("select k.*, a.name agent_name, c.name council_name from talk k join councils c on c.id = k.council_id"
                             " left join agents a on a.id = k.agent_id join tasks t on t.id = c.task_id"
                             " join steps s on s.id = t.step_id where s.project_id = ? and k.hidden = 0"
                             " and k.sender != 'agora' order by k.id", (project_id,)):
            who = t["agent_name"] or "You"
            add(f"{who}, in {t['council_name'].removeprefix('Council: ')}, round {t['round']}",
                t["text"], f"/councils/{t['council_id']}?view=discussion#t{t['id']}")
        for c in con.execute("select c.* from councils c join tasks t on t.id = c.task_id join steps s on s.id = t.step_id"
                             " where s.project_id = ? and c.confirmed", (project_id,)):
            for p in json.loads(c["outcome"] or "[]"):
                if p.get("decided") != "Rejected":
                    reasons = "; ".join(f"{v.get('member')}: {v.get('reason')}" for v in p.get("votes", []))
                    add(f"Result of {c['name'].removeprefix('Council: ')}", f"{p.get('text')}. {reasons}".strip(),
                        f"/councils/{c['id']}?view=outcome")
    docs = Path(project["folder"], "docs")
    for path in sorted(docs.glob("*.md")) if docs.is_dir() else []:
        if path.name.endswith("-discussion.md"):
            continue                                       # the messages themselves are searched above
        for para in re.split(r"\n\s*\n", path.read_text(encoding="utf-8")):
            text = " ".join(l.strip("#-* ") for l in para.splitlines()).strip()
            if text:
                add(f"docs/{path.name}", text, f"/projects/{project_id}/open/docs/{path.name}")
    return out


def search(project_id: int, question: str, top: int = TOP) -> list[dict]:
    """The passages that match the question best, by BM25, best first."""
    found = passages(project_id)
    asked = set(_words(question))
    if not found or not asked:
        return []
    docs = [Counter(_words(p["text"])) for p in found]
    avg = sum(sum(d.values()) for d in docs) / len(docs) or 1
    seen = Counter(w for d in docs for w in d)
    scored = []
    for p, d in zip(found, docs):
        length = sum(d.values()) or 1
        score = sum(math.log(1 + (len(docs) - seen[w] + 0.5) / (seen[w] + 0.5)) * d[w] * 2.2 / (d[w] + 1.2 * (0.25 + 0.75 * length / avg))
                    for w in asked if d[w])
        if score > 0:
            scored.append((score, p))
    best, seen_text = [], set()
    for _, p in sorted(scored, key=lambda s: -s[0]):
        key = " ".join(p["text"].lower().split())
        if key not in seen_text:                          # the same words said in two places are sent once
            seen_text.add(key)
            best.append(p)
    return best[:top]


def material(question: str, found: list[dict]) -> str:
    lines = [f"Question: {question}", "", "Excerpts:"]
    lines += [f"[{n}] Where: {p['where']}. Text: {p['text']}" for n, p in enumerate(found, 1)] or ["None match the question."]
    return "\n".join(lines)


def _table() -> None:
    with connect() as con:
        con.execute(TABLE)


async def ask(project_id: int, question: str) -> int:
    """Answer a question from the record; keep the answer, its sources, what was sent and its cost."""
    _table()
    project = store.get_project(project_id)
    found = search(project_id, question)
    system, text = prompts.system("ask"), material(question, found)
    reply = await providers.get(project["model"]).complete(system, [{"sender": "owner", "text": text}],
                                                            project["model"], project["effort"])
    store.add_project_spend(project_id, reply, project["model"])
    price = store.prices_for(project["model"]) or {}
    money = reply.money(price.get("input_per_m", 0.0), price.get("output_per_m", 0.0),
                        price.get("cache_write_per_m"), price.get("cache_read_per_m"))
    sources = [dict(p, n=n) for n, p in enumerate(found, 1)]
    with connect() as con:
        return con.execute("insert into asks (project_id, question, answer, sources, sent, model, tokens_in, tokens_out, money)"
                           " values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                           (project_id, question.strip(), reply.text.strip(), json.dumps(sources), system + "\n\n" + text,
                            project["model"], reply.tokens_in, reply.tokens_out, money)).lastrowid


def asked(project_id: int) -> list[dict]:
    """Earlier questions and their answers, newest first."""
    _table()
    with connect() as con:
        rows = [dict(r) for r in con.execute("select * from asks where project_id = ? order by id desc", (project_id,))]
    for r in rows:
        r["sources"] = json.loads(r["sources"])
        r["cited"] = sorted({int(n) for n in re.findall(r"\[(\d+)\]", r["answer"])})
    return rows
