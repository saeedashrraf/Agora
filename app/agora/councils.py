"""Councils: setup, discussion and outcome (slices 8 and 9).

A council's seats are agents with its council id. Who hears whom comes only
from its conversations: two seats hear each other when they share one, so the
canvas and the conversations can never disagree. Each member is given four
things only: its background, the rules and files that matter, who else is
present, and what it can and cannot do.
"""

import json

from . import prompts, say_back, store
from .db import connect


def get(council_id: int) -> dict | None:
    with connect() as con:
        row = con.execute("select c.*, t.step_id, s.project_id, t.name task_name from councils c"
                          " join tasks t on t.id = c.task_id join steps s on s.id = t.step_id where c.id = ?",
                          (council_id,)).fetchone()
        if not row:
            return None
        out = dict(row)
        out["seats"] = [dict(r) for r in con.execute(
            "select * from agents where council_id = ? order by id", (council_id,))]
        out["conversations"] = [dict(r, members=json.loads(r["members"])) for r in con.execute(
            "select * from conversations where council_id = ? order by id", (council_id,))]
        out["files"] = [dict(r, members=json.loads(r["members"])) for r in con.execute(
            "select * from council_files where council_id = ? order by id", (council_id,))]
        out["messages"] = con.execute("select count(*) from talk where council_id = ? and hidden = 0 and path_id = ?",
                                      (council_id, out["path_id"])).fetchone()[0]
    out["links"] = json.loads(out["links"] or "[]")
    out["definition"] = out["way_definition"] or prompts.WAY_MEANS.get(out["way"], "")
    out["comparison"] = say_back.read_comparison(out["comparison"]) if out["comparison"] else None
    out["outcome"] = json.loads(out["outcome"]) if out["outcome"] else None
    out["moderator"] = next((s for s in out["seats"] if s["id"] == out["moderator_id"]), None)
    out["members"] = [s for s in out["seats"] if s["id"] != out["moderator_id"]]
    out["hears"] = hears(out)
    out["warnings"] = [f"{s['name']} hears no one and is heard by no one." for s in out["members"]
                       if not out["hears"].get(s["id"])]
    out["asks"] = sum(1 for t in talk(council_id) if t["question"] and not t["answered"])
    out["waiting"] = out["asks"] + sum(1 for p in (out["outcome"] or []) if not p.get("decided"))
    return out


def hears(council: dict) -> dict[int, set[int]]:
    """Who hears whom: members who share a conversation."""
    out: dict[int, set[int]] = {s["id"]: set() for s in council["seats"]}
    for c in council["conversations"]:
        for a in c["members"]:
            out.setdefault(a, set()).update(b for b in c["members"] if b != a)
    return out


def create(task_id: int, question: str, suggested: dict, files: list[str] = (), name: str = "") -> int:
    """A council in a task, with the setup Agora recommends; it waits in Setup."""
    project = store.get_project(store.project_of("task", task_id))
    way = suggested.get("way") if suggested.get("way") in prompts.WAYS else prompts.WAYS[0]
    with connect() as con:
        council_id = con.execute(
            "insert into councils (task_id, name, question, way, why_way, recommended_way, state) values (?, ?, ?, ?, ?, ?, 'Setup')",
            (task_id, name or "Council: " + question[:50], question.strip(), way, suggested.get("why", ""), way)).lastrowid
    for seat in suggested.get("seats", [])[:8]:
        add_seat(council_id, seat.get("name") or "Member", seat.get("role", ""), seat.get("background", ""),
                 seat.get("why", ""), bool(seat.get("votes", True)), project["model"], project["effort"])
    if suggested.get("moderator"):
        add_moderator(council_id)
    for path in files:
        add_file(council_id, path)
    return council_id


def add_seat(council_id: int, name: str, role: str, background: str, why: str, votes: bool,
             model: str, effort: str | None) -> int:
    """A seat: everyone hears everyone unless the owner changes it, so a new
    seat joins the first conversation (made if there is none)."""
    with connect() as con:
        task_id = con.execute("select task_id from councils where id = ?", (council_id,)).fetchone()[0]
        agent_id = con.execute(
            "insert into agents (task_id, name, role, background, why, votes, model, effort, mode, council_id, state)"
            " values (?, ?, ?, ?, ?, ?, ?, ?, 'member', ?, 'Idle')",
            (task_id, name.strip(), role.strip(), background.strip(), why.strip(), int(votes), model, effort,
             council_id)).lastrowid
        first = con.execute("select id, members from conversations where council_id = ? order by id limit 1",
                            (council_id,)).fetchone()
        if first:
            con.execute("update conversations set members = ? where id = ?",
                        (json.dumps(json.loads(first["members"]) + [agent_id]), first["id"]))
        else:
            con.execute("insert into conversations (council_id, name, members) values (?, 'Everyone', ?)",
                        (council_id, json.dumps([agent_id])))
        con.execute("update council_files set members = json_insert(members, '$[#]', ?) where council_id = ?",
                    (agent_id, council_id))
    changed(council_id)
    return agent_id


def add_moderator(council_id: int) -> int:
    with connect() as con:
        row = con.execute("select c.task_id, p.model, p.effort from councils c join tasks t on t.id = c.task_id"
                          " join steps s on s.id = t.step_id join projects p on p.id = s.project_id where c.id = ?",
                          (council_id,)).fetchone()
        agent_id = con.execute(
            "insert into agents (task_id, name, role, model, effort, mode, council_id, votes, state, prompt)"
            " values (?, 'Moderator', 'Keeps the discussion moving; does not vote', ?, ?, 'moderator', ?, 0, 'Idle', ?)",
            (row["task_id"], row["model"], row["effort"], council_id, prompts.system("moderator"))).lastrowid
        con.execute("update councils set moderator_id = ? where id = ?", (agent_id, council_id))
    changed(council_id)
    return agent_id


def add_file(council_id: int, path: str, members: list[int] | None = None) -> None:
    found = get(council_id)
    given = members if members is not None else [s["id"] for s in found["members"]]
    with connect() as con:
        con.execute("insert into council_files (council_id, path, members) values (?, ?, ?)",
                    (council_id, path.strip(), json.dumps(given)))
    changed(council_id)


def set_file_members(file_id: int, members: list[int]) -> None:
    with connect() as con:
        council_id = con.execute("select council_id from council_files where id = ?", (file_id,)).fetchone()[0]
        con.execute("update council_files set members = ? where id = ?", (json.dumps(members), file_id))
    changed(council_id)


def add_link(council_id: int, link: str) -> None:
    with connect() as con:
        links = json.loads(con.execute("select links from councils where id = ?", (council_id,)).fetchone()[0] or "[]")
        con.execute("update councils set links = ? where id = ?", (json.dumps(links + [link.strip()]), council_id))
    changed(council_id)


def set_way(council_id: int, way: str, shared_prompt: str | None = None, definition: str | None = None) -> None:
    """Pick a way of discussing. Its definition follows the way: picking another
    way brings that way's usual meaning, unless the owner wrote their own just now."""
    if way not in prompts.WAYS:
        raise ValueError("Pick one of the ways of discussing.")
    found = get(council_id)
    given = (definition or "").strip()
    if given in ("", found["definition"], prompts.WAY_MEANS[way]):
        given = found["way_definition"] if way == found["way"] else None      # unchanged: keep, or follow the new way
    with connect() as con:
        con.execute("update councils set way = ?, way_definition = ? where id = ?", (way, given, council_id))
        if shared_prompt is not None:
            con.execute("update councils set shared_prompt = ? where id = ?", (shared_prompt.strip(), council_id))
    changed(council_id)


def set_rules(council_id: int, definition: str, shared_prompt: str) -> None:
    """The definition and the shared prompt Agora wrote from the owner's rough idea."""
    with connect() as con:
        con.execute("update councils set way_definition = ?, shared_prompt = ? where id = ?",
                    (definition.strip() or None, shared_prompt.strip(), council_id))
    changed(council_id)


def set_seat_prompt(agent_id: int, prompt: str) -> None:
    with connect() as con:
        con.execute("update agents set prompt = ? where id = ?", (prompt.strip() or None, agent_id))
        council_id = con.execute("select council_id from agents where id = ?", (agent_id,)).fetchone()[0]
    changed(council_id)


def about(council: dict, seat: dict | None = None, idea: str = "") -> str:
    """What Agora is told to write a council's rules or one seat's prompt."""
    lines = [f"Question: {council['question']}", f"Way of discussing: {council['way']}. {council['definition']}",
             "Members: " + ", ".join(f"{s['name']} ({s['role']})" for s in council["members"]),
             "It has a moderator." if council["moderator"] else "It has no moderator."]
    if seat:
        lines += [f"The member: {seat['name']}. Role: {seat['role']}. Background: {seat.get('background') or 'not said'}. "
                  f"Why it sits: {seat.get('why') or 'not said'}."]
    return "\n".join(lines) + f"\nRough idea: {' '.join(idea.split())}"


def full_prompt(council: dict, seat: dict) -> str:
    """Exactly what a member is sent: its own instructions, then its brief."""
    own = seat.get("prompt") or prompts.PROMPTS["member"]
    return "MODE: member\n" + own + "\n\n" + brief(council, seat)


def start_conversation(council_id: int, name: str, members: list[int]) -> int:
    with connect() as con:
        made = con.execute("insert into conversations (council_id, name, members) values (?, ?, ?)",
                           (council_id, name.strip() or "A conversation", json.dumps(members))).lastrowid
    changed(council_id)
    return made


def set_members(conversation_id: int, members: list[int]) -> None:
    with connect() as con:
        council_id = con.execute("select council_id from conversations where id = ?", (conversation_id,)).fetchone()[0]
        con.execute("update conversations set members = ? where id = ?", (json.dumps(members), conversation_id))
    changed(council_id)


def changed(council_id: int) -> None:
    """A change to the setup while the council runs stops the current round
    and starts it again: that round's words leave the record shown."""
    with connect() as con:
        row = con.execute("select state, round from councils where id = ?", (council_id,)).fetchone()
        if row and row["state"] == "Running" and row["round"]:
            con.execute("update talk set hidden = 1 where council_id = ? and round = ?", (council_id, row["round"]))
            con.execute("update councils set round = round - 1 where id = ?", (council_id,))
            con.execute("insert into saved (key, value) values (?, '1') on conflict(key) do update set value = '1'",
                        (f"restart-{council_id}",))


def take_restart(council_id: int) -> bool:
    with connect() as con:
        row = con.execute("select value from saved where key = ?", (f"restart-{council_id}",)).fetchone()
        con.execute("delete from saved where key = ?", (f"restart-{council_id}",))
    return bool(row)


# ---------- the discussion

def talk(council_id: int, conversation_id: int | None = None) -> list[dict]:
    """Every message shown, in time order; each with its votes and question."""
    with connect() as con:
        path = con.execute("select path_id from councils where id = ?", (council_id,)).fetchone()[0]
        rows = [dict(r) for r in con.execute(
            "select t.*, a.name speaker, w.name as_name, v.name conv from talk t left join agents a on a.id = t.agent_id"
            " left join agents w on w.id = t.as_agent left join conversations v on v.id = t.conversation_id"
            " where t.council_id = ? and t.hidden = 0 and t.path_id = ?" +
            (" and t.conversation_id = ?" if conversation_id else "") + " order by t.id",
            (council_id, path, conversation_id) if conversation_id else (council_id, path))]
    answered = {r["conversation_id"] for r in rows if r["sender"] == "owner"}
    last_owner = {}
    for r in rows:
        if r["sender"] == "owner":
            last_owner[r["conversation_id"]] = r["id"]
    for r in rows:
        r["votes"], r["question"] = prompts.votes_and_asks(r["text"]) if r["sender"] == "agent" else ([], None)
        r["answered"] = r["conversation_id"] in answered and last_owner.get(r["conversation_id"], 0) > r["id"]
        r["lonely"] = False
    return rows


def say(council_id: int, conversation_id: int, text: str, as_agent: int | None = None) -> dict:
    """The owner writes in a conversation, as themselves or as a member. A
    mention (@Name) makes that member answer next. Returns who answers, if anyone."""
    found = get(council_id)
    conv = next((c for c in found["conversations"] if c["id"] == conversation_id), None)
    if not conv:
        raise ValueError("There is no such conversation.")
    others = [m for m in conv["members"] if m != as_agent]
    with connect() as con:
        message_id = con.execute(
            "insert into talk (council_id, conversation_id, round, sender, as_agent, text, path_id)"
            " values (?, ?, ?, 'owner', ?, ?, ?)", (council_id, conversation_id, found["round"], as_agent,
                                                   text.strip(), found["path_id"])).lastrowid
    mentioned = next((s for s in found["members"] if f"@{s['name'].lower()}" in text.lower() and s["id"] in others), None)
    return {"id": message_id, "lonely": not others, "next": mentioned["id"] if mentioned else None}


def brief(council: dict, seat: dict) -> str:
    """The four things a member is given, and nothing else."""
    present = [s for s in council["seats"] if s["id"] != seat["id"]]
    files = [f["path"] for f in council["files"] if seat["id"] in f["members"]]
    turn = ("A moderator passes the turn." if council["moderator"] else
            "Turns pass in this order: " + ", ".join(s["name"] for s in council["members"]) + ".")
    shared = council.get("shared_prompt") or ""
    return "\n".join([
        f"You are {seat['name']}. Your background: {seat.get('background') or seat['role']}.",
        f"Why you sit: {seat.get('why') or seat['role']}.",
        f"Rules that matter: {shared} {turn} The way of discussing: {council['way']}. {council['definition']}",
        f"Question: {council['question']}",
        "Files that matter: " + (", ".join(files) or "none."), *_contents(council["project_id"], files),
        "Who else is present:", *[f"- {s['name']}: {s['role']}" for s in present],
        "What you can do: speak, vote, and ask the person." if seat["votes"] else
        "What you can do: speak and ask the person. You do not vote.",
        "What you cannot do: write files, run anything, or tell another member what to say."])


def _contents(project_id: int, paths: list[str]) -> list[str]:
    """The text of the files listed for a member, and of no other file."""
    out = []
    for path in paths:
        target = store.inside(project_id, path)
        if target and target.is_file():
            try:
                out.append(f"--- {path} ---\n" + target.read_text(encoding="utf-8")[:20000])
            except UnicodeDecodeError:
                out.append(f"--- {path} is not text ---")
    return out


def seen_by(council_id: int, seat_id: int, alone: bool) -> list[dict]:
    """What a member has heard: the messages of the conversations it is in.
    A first turn is written alone, so it hears nothing yet."""
    if alone:
        return []
    found = get(council_id)
    mine = {c["id"] for c in found["conversations"] if seat_id in c["members"]}
    return [m for m in talk(council_id) if m["conversation_id"] in mine]


def add_turn(council_id: int, conversation_id: int, seat_id: int, text: str, alone: bool, moderator: bool = False) -> int:
    with connect() as con:
        row = con.execute("select round, path_id from councils where id = ?", (council_id,)).fetchone()
        return con.execute("insert into talk (council_id, conversation_id, round, agent_id, sender, text, alone, path_id)"
                           " values (?, ?, ?, ?, ?, ?, ?, ?)",
                           (council_id, conversation_id, row["round"], seat_id, "moderator" if moderator else "agent",
                            text, int(alone), row["path_id"])).lastrowid


def begin_round(council_id: int) -> int:
    with connect() as con:
        con.execute("update councils set state = 'Running', round = round + 1 where id = ?", (council_id,))
        return con.execute("select round from councils where id = ?", (council_id,)).fetchone()[0]


def end(council_id: int, outcome_text: str) -> None:
    points = prompts.parse(outcome_text).get("points", [])
    with connect() as con:
        con.execute("update councils set state = 'Ended', ended_at = datetime('now'), outcome = ? where id = ?",
                    (json.dumps(points), council_id))
        con.execute("update agents set state = 'Done' where council_id = ?", (council_id,))


def decide(council_id: int, index: int, decision: str, text: str | None = None) -> None:
    """Accept, reject or edit a point of the outcome. An edit keeps the point open."""
    with connect() as con:
        points = json.loads(con.execute("select outcome from councils where id = ?", (council_id,)).fetchone()[0])
        point = points[index]
        if decision == "edit":
            point.setdefault("versions", []).append(point["text"])
            point["text"] = (text or point["text"]).strip()
        elif decision in ("accept", "reject"):
            point["decided"] = "Accepted" if decision == "accept" else "Rejected"
        else:
            raise ValueError("Accept, reject or edit.")
        con.execute("update councils set outcome = ? where id = ?", (json.dumps(points), council_id))


def call_again(council_id: int, same: bool, give_outcome: bool) -> int:
    """The council again, in the same task, with the same members (who keep
    what they said) or fresh ones, given the earlier outcome or not."""
    old = get(council_id)
    shared = old.get("shared_prompt") or ""
    if give_outcome and old["outcome"]:
        shared += "\nThe earlier council's outcome:\n" + "\n".join(f"- {p['text']} ({p['state']})" for p in old["outcome"])
    with connect() as con:
        new_id = con.execute("insert into councils (task_id, name, question, way, why_way, shared_prompt, state, links,"
                             " way_definition, recommended_way)"
                             " values (?, ?, ?, ?, ?, ?, 'Setup', ?, ?, ?)",
                             (old["task_id"], old["name"] + " again", old["question"], old["way"], old["why_way"],
                              shared.strip(), json.dumps(old["links"]),
                              old["way_definition"], old["recommended_way"])).lastrowid
    seats = {}
    for s in old["members"]:
        background = s["background"] or ""
        if same:
            said = [m["text"] for m in talk(council_id) if m["agent_id"] == s["id"]]
            background += "\nYou sat in the earlier council and said:\n" + "\n".join(said[-3:])
        seats[s["id"]] = add_seat(new_id, s["name"], s["role"], background, s["why"] or "", bool(s["votes"]),
                                  s["model"], s["effort"])
    if old["moderator"]:
        add_moderator(new_id)
    with connect() as con:
        con.execute("delete from conversations where council_id = ?", (new_id,))
    for c in old["conversations"]:
        start_conversation(new_id, c["name"], [seats[m] for m in c["members"] if m in seats])
    for f in old["files"]:
        add_file(new_id, f["path"], [seats[m] for m in f["members"] if m in seats])
    return new_id


# ---------- saved setups, from this project or another

def save_setup(council_id: int, name: str) -> int:
    found = get(council_id)
    data = {"way": found["way"], "shared_prompt": found.get("shared_prompt"), "moderator": bool(found["moderator"]),
            "seats": [{k: s[k] for k in ("name", "role", "background", "why", "votes", "model", "effort")}
                      for s in found["members"]]}
    with connect() as con:
        return con.execute("insert into setups (name, project_id, data) values (?, ?, ?)",
                           (name.strip() or found["name"], found["project_id"], json.dumps(data))).lastrowid


def setups() -> list[dict]:
    with connect() as con:
        return [dict(r) for r in con.execute(
            "select s.id, s.name, s.saved_at, p.name project from setups s left join projects p on p.id = s.project_id"
            " order by s.id desc")]


def use_setup(council_id: int, setup_id: int) -> None:
    with connect() as con:
        data = json.loads(con.execute("select data from setups where id = ?", (setup_id,)).fetchone()[0])
        old = [r[0] for r in con.execute("select id from agents where council_id = ?", (council_id,))]
        con.execute("delete from conversations where council_id = ?", (council_id,))
        con.execute("update councils set way = ?, shared_prompt = ?, moderator_id = null where id = ?",
                    (data["way"], data.get("shared_prompt"), council_id))
    from . import past
    for agent_id in old:
        past.delete("agent", agent_id)
    for s in data["seats"]:
        add_seat(council_id, s["name"], s["role"], s["background"] or "", s["why"] or "", bool(s["votes"]),
                 s["model"], s["effort"])
    if data.get("moderator"):
        add_moderator(council_id)


# ---------- edit, go back and fork in a discussion; its paths

def _talk_row(talk_id: int) -> dict:
    with connect() as con:
        row = con.execute("select * from talk where id = ?", (talk_id,)).fetchone()
    if not row:
        raise ValueError("There is no such message.")
    return dict(row)


def _hide_from(row: dict, label: str) -> None:
    """The message and what came after it on this path move to Deleted."""
    with connect() as con:
        ids = [r[0] for r in con.execute("select id from talk where council_id = ? and path_id = ? and hidden = 0"
                                         " and id >= ?", (row["council_id"], row["path_id"], row["id"]))]
        project_id = con.execute("select s.project_id from councils c join tasks t on t.id = c.task_id"
                                 " join steps s on s.id = t.step_id where c.id = ?", (row["council_id"],)).fetchone()[0]
        con.execute("insert into trash (kind, item_id, project_id, label, place, also, data) values ('talk', ?, ?, ?, ?, ?, ?)",
                    (row["council_id"], project_id, label, "A council's discussion", f"{len(ids)} messages",
                     json.dumps({"hide": ids})))
        con.executemany("update talk set hidden = 1 where id = ?", [(i,) for i in ids])


def edit_talk(talk_id: int, text: str) -> int:
    """A new version of a message, as its sender; the original stays in the
    record, and what came after it moves to Deleted. Returns the new id."""
    row = _talk_row(talk_id)
    _hide_from(row, "Messages after an edit")
    with connect() as con:
        return con.execute("insert into talk (council_id, conversation_id, round, agent_id, sender, as_agent, text, alone, path_id)"
                           " values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                           (row["council_id"], row["conversation_id"], row["round"], row["agent_id"], row["sender"],
                            row["as_agent"], text.strip(), row["alone"], row["path_id"])).lastrowid


def go_back_talk(talk_id: int) -> dict:
    """Back to just before a message: it waits in the send box, as its sender."""
    row = _talk_row(talk_id)
    _hide_from(row, "Messages after going back")
    draft = {"text": row["text"], "as": row["agent_id"] or row["as_agent"], "conversation": row["conversation_id"]}
    store.set_setting(f"council-draft-{row['council_id']}", draft)
    return draft


def fork_talk(talk_id: int, name: str) -> int:
    """A new path of the discussion from a message; the old path stays as it was."""
    row = _talk_row(talk_id)
    with connect() as con:
        path_id = con.execute("insert into paths (kind, item_id, name, from_id) values ('council', ?, ?, ?)",
                              (row["council_id"], name.strip() or "A new path", talk_id)).lastrowid
        for t in con.execute("select * from talk where council_id = ? and path_id = ? and hidden = 0 and id <= ? order by id",
                             (row["council_id"], row["path_id"], talk_id)).fetchall():
            con.execute("insert into talk (council_id, conversation_id, round, agent_id, sender, as_agent, text, alone,"
                        " path_id, created_at) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (t["council_id"], t["conversation_id"], t["round"], t["agent_id"], t["sender"], t["as_agent"],
                         t["text"], t["alone"], path_id, t["created_at"]))
        con.execute("update councils set path_id = ? where id = ?", (path_id, row["council_id"]))
    return path_id


def discussion_paths(council_id: int) -> list[dict]:
    with connect() as con:
        return [{"id": 0, "name": "Main"}] + [dict(r) for r in con.execute(
            "select id, name from paths where kind = 'council' and item_id = ? order by id", (council_id,))]


def switch_path(council_id: int, path_id: int) -> None:
    with connect() as con:
        con.execute("update councils set path_id = ? where id = ?", (path_id, council_id))
