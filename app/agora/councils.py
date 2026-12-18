"""Councils: setup, discussion and outcome (slices 8 and 9).

A council's seats are agents with its council id. Who hears whom comes only
from its conversations: two seats hear each other when they share one, so the
canvas and the conversations can never disagree. Each member is given four
things only: its background, the rules and files that matter, who else is
present, and what it can and cannot do.
"""

import json
import re

from . import prompts, say_back, store, ways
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
            "select * from agents where council_id = ? order by mode = 'moderator', seat_order, id", (council_id,))]
        out["questions"] = [dict(r, options=json.loads(r["options"])) for r in con.execute(
            "select * from questions where council_id = ? and path_id = ? and answer is null order by id",
            (council_id, out["path_id"]))]
        out["conversations"] = [dict(r, members=json.loads(r["members"])) for r in con.execute(
            "select * from conversations where council_id = ? order by id", (council_id,))]
        out["files"] = [dict(r, members=json.loads(r["members"])) for r in con.execute(
            "select * from council_files where council_id = ? order by id", (council_id,))]
        out["messages"] = con.execute("select count(*) from talk where council_id = ? and hidden = 0 and path_id = ?",
                                      (council_id, out["path_id"])).fetchone()[0]
    out["links"] = json.loads(out["links"] or "[]")
    out["ask"], out["ask_rest"] = short(out["question"] or "")
    if out["name"] == "Council: " + (out["question"] or "")[:50] and len(out["question"] or "") > 50:
        out["name"] = "Council: " + out["ask"]          # an older council, named by cutting its question mid-word
    out["way"] = out["way"] or ways.FIRST            # a council of agents that joined each other was given no way
    out["table"] = ways.clean(json.loads(out["way_table"])) if out["way_table"] else \
        ways.everything().get(out["way"]) or ways.LIBRARY[ways.FIRST]
    out["definition"] = ways.describe(out["table"])      # written by code from the table
    out["comparison"] = say_back.read_comparison(out["comparison"]) if out["comparison"] else None
    out["outcome"] = json.loads(out["outcome"]) if out["outcome"] else None
    out["moderator"] = next((s for s in out["seats"] if s["id"] == out["moderator_id"]), None)
    out["members"] = [s for s in out["seats"] if s["id"] != out["moderator_id"]]
    for c in out["conversations"]:                      # each conversation runs its own rounds
        c["turns"] = json.loads(c["turns"] or "[]")
        c["outcome"] = json.loads(c["outcome"]) if c["outcome"] else None
        c["resting"] = bool(c["resting"]) and not c["ended"] and out["state"] == "Running"
    out["round"] = max([c["round"] for c in out["conversations"]], default=0)
    out["turns"] = [t for c in out["conversations"] for t in c["turns"]]
    out["order"] = order_in(out, out["conversations"][0]) if out["conversations"] else out["seats"]
    for s in out["seats"]:
        s["asks"] = sum(1 for q in out["questions"] if q["agent_id"] == s["id"])
        s["files"] = sorted({f["path"] for f in out["files"] if s["id"] in f["members"]})
    out["hears"] = hears(out)
    out["warnings"] = [f"{s['name']} hears no one and is heard by no one." for s in out["members"]
                       if not out["hears"].get(s["id"])]
    out["asks"] = len(out["questions"])
    undecided = sum(1 for p in (out["outcome"] or []) if not p.get("decided"))
    out["resting"] = any(c["resting"] for c in out["conversations"])
    out["waiting"] = out["asks"] + sum(1 for c in out["conversations"] if c["resting"]) + (0 if out["confirmed"] else undecided or int(out["state"] == "Ended"))
    return out


def short(question: str, limit: int = 90) -> tuple[str, str]:
    """A question's first line or sentence, for a title, and the rest of it."""
    text = (question or "").strip()
    head, _, rest = text.partition("\n")
    for mark in ("? ", ". ", ": "):
        at = head.find(mark)
        if 0 < at < limit:
            head, rest = head[:at + 1], (head[at + 2:] + "\n" + rest).strip()
            break
    if len(head) > limit:
        cut = head[:limit].rsplit(" ", 1)[0]
        head, rest = cut + "…", ("…" + head[len(cut):] + "\n" + rest).strip()
    return head.strip(), rest.strip()


def question_of(council: dict) -> str:
    """The council's question as its members are told it; a council of agents that joined each other has none."""
    return council.get("question") or "None was set. Go by what the person writes in the conversation."


def view(found: dict, conv: dict) -> dict:
    """The council as one conversation sees it: that conversation only, with
    its own round, the members writing in it, and its own questions."""
    return dict(found, conv=conv, conversations=[conv], round=conv["round"], turns=conv["turns"], epoch=conv["epoch"],
                force=conv["force"], resting=conv["resting"],
                questions=[q for q in found["questions"] if q["conversation_id"] == conv["id"]])


def at(council_id: int, conversation_id: int) -> dict | None:
    """A conversation's view of its council as it stands now; None when it is gone."""
    found = get(council_id)
    conv = next((c for c in found["conversations"] if c["id"] == conversation_id), None) if found else None
    return view(found, conv) if conv else None


def order_in(council: dict, conv: dict) -> list[dict]:
    """A conversation's speaking order: its members as the owner ordered them,
    with the moderator, where there is one, after the member chosen for it."""
    seats = {s["id"]: s for s in council["members"]}
    members = [seats[m] for m in conv["members"] if m in seats]
    mod = council["moderator"]
    if not mod or conv.get("moderator_off"):            # no moderator, or the owner took it out of this conversation
        return members
    after = conv.get("moderator_after") if conv.get("moderator_after") in conv["members"] else None
    out = []
    for s in members:
        out += [s] + ([mod] if s["id"] == after else [])
    return out if after else members + [mod]


def conversation(council: dict, conv_id: int | None = None, seat_id: int | None = None) -> dict | None:
    """The conversation asked for; else the first one the member is in; else the first."""
    convs = council["conversations"]
    return (next((c for c in convs if c["id"] == conv_id and (seat_id is None or seat_id in c["members"])), None)
            or next((c for c in convs if seat_id is not None and seat_id in c["members"]), None)
            or (convs[0] if convs else None))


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
    way = suggested.get("way") if suggested.get("way") in ways.LIBRARY else prompts.WAYS[0]
    with connect() as con:
        council_id = con.execute(
            "insert into councils (task_id, name, question, way, why_way, recommended_way, state) values (?, ?, ?, ?, ?, ?, 'Setup')",
            (task_id, name or "Council: " + (" ".join(str(suggested.get("name") or "").split()[:8]) or short(question)[0]),
             question.strip(), way, suggested.get("why", ""), way)).lastrowid
        con.execute("update councils set shared_prompt = ? where id = ?", ((suggested.get("shared_prompt") or "").strip() or None, council_id))
    for seat in suggested.get("seats", [])[:8]:
        made = add_seat(council_id, seat.get("name") or "Member", seat.get("role", ""), seat.get("background", ""),
                        seat.get("why", ""), bool(seat.get("votes", True)), project["model"], project["effort"])
        if (seat.get("instructions") or "").strip():      # its instructions, written with the setup
            with connect() as con:
                con.execute("update agents set prompt = ? where id = ?", (seat["instructions"].strip(), made))
    if suggested.get("moderator", True):                  # the summarizer is there unless the owner removes it
        add_moderator(council_id)
    from . import herald
    from . import foundation
    for path in [*foundation.files(project["id"]), *herald.files_for_task(task_id), *files]:      # every member reads the foundation and the approved handovers above it
        add_file(council_id, path)
    return council_id


def add_seat(council_id: int, name: str, role: str, background: str, why: str, votes: bool,
             model: str, effort: str | None) -> int:
    """A seat: everyone hears everyone unless the owner changes it, so a new
    seat joins the first conversation (made if there is none)."""
    with connect() as con:
        task_id = con.execute("select task_id from councils where id = ?", (council_id,)).fetchone()[0]
        last = con.execute("select coalesce(max(seat_order), 0) from agents where council_id = ?", (council_id,)).fetchone()[0]
        agent_id = con.execute(
            "insert into agents (task_id, name, role, background, why, votes, model, effort, mode, council_id, state, seat_order)"
            " values (?, ?, ?, ?, ?, ?, ?, ?, 'member', ?, 'Idle', ?)",
            (task_id, name.strip(), role.strip(), background.strip(), why.strip(), int(votes), model, effort,
             council_id, last + 1)).lastrowid
        first = con.execute("select id, members from conversations where council_id = ? order by id limit 1",
                            (council_id,)).fetchone()
        if first:
            con.execute("update conversations set members = ? where id = ?",
                        (json.dumps(json.loads(first["members"]) + [agent_id]), first["id"]))
        else:
            con.execute("insert into conversations (council_id, name, members) values (?, 'Everyone', ?)",
                        (council_id, json.dumps([agent_id])))
        if first:                                   # a new seat gets the files given in the conversation it joins
            con.execute("update council_files set members = json_insert(members, '$[#]', ?) where council_id = ?"
                        " and conversation_id = ?", (agent_id, council_id, first["id"]))
    changed(council_id)
    return agent_id


def add_moderator(council_id: int) -> int:
    with connect() as con:
        row = con.execute("select c.task_id, p.model, p.effort from councils c join tasks t on t.id = c.task_id"
                          " join steps s on s.id = t.step_id join projects p on p.id = s.project_id where c.id = ?",
                          (council_id,)).fetchone()
        agent_id = con.execute(
            "insert into agents (task_id, name, role, model, effort, mode, council_id, votes, state, prompt)"
            " values (?, 'Summarizer', 'Sums up each round and the conversation where it has a dot; does not vote', ?, ?, 'moderator', ?, 0, 'Idle', ?)",
            (row["task_id"], row["model"], row["effort"], council_id, prompts.system("moderator"))).lastrowid
        con.execute("update councils set moderator_id = ? where id = ?", (agent_id, council_id))
    changed(council_id)
    return agent_id


def move_seat(agent_id: int, up: bool, conversation_id: int) -> None:
    """Move a member one place earlier or later in one conversation's speaking order."""
    with connect() as con:
        row = con.execute("select council_id, members from conversations where id = ?", (conversation_id,)).fetchone()
        ids = json.loads(row["members"])
        if agent_id not in ids:
            raise ValueError("That member is not in this conversation.")
        at = ids.index(agent_id)
        to = at - 1 if up else at + 1
        if 0 <= to < len(ids):
            ids[at], ids[to] = ids[to], ids[at]
        con.execute("update conversations set members = ? where id = ?", (json.dumps(ids), conversation_id))
    changed(row["council_id"], conversation_id)


def moderator_after(conversation_id: int, agent_id: int) -> None:
    """In this conversation the moderator speaks after this member, in every round."""
    with connect() as con:
        row = con.execute("select council_id, members from conversations where id = ?", (conversation_id,)).fetchone()
        if agent_id not in json.loads(row["members"]):
            raise ValueError("Pick a member of this conversation.")
        con.execute("update conversations set moderator_after = ? where id = ?", (agent_id, conversation_id))
    changed(row["council_id"], conversation_id)


def reorder(conversation_id: int, ids: list[str]) -> None:
    """A conversation's whole speaking order at once, as dragged: its members'
    ids in order, with "M" where the moderator speaks."""
    with connect() as con:
        row = con.execute("select council_id, members from conversations where id = ?", (conversation_id,)).fetchone()
        seated = {r[0] for r in con.execute("select id from agents where council_id = ?", (row["council_id"],))}
        was = [m for m in json.loads(row["members"]) if m in seated]        # a deleted seat no longer counts
        members = [int(i) for i in ids if i != "M"]
        if sorted(members) != sorted(was):
            raise ValueError("The order must hold the conversation's members, each once.")
        at = ids.index("M") if "M" in ids else None
        after = members[max(at - 1, 0)] if at is not None and members else None      # dropped first: after the first member
        con.execute("update conversations set members = ?, moderator_after = coalesce(?, moderator_after) where id = ?",
                    (json.dumps(members), after, conversation_id))
    changed(row["council_id"], conversation_id)


def toggle_member(conversation_id: int, agent_id: int) -> None:
    """Put a member into a conversation, at the end of its order, or take it out."""
    with connect() as con:
        row = con.execute("select v.council_id, k.moderator_id from conversations v join councils k on k.id = v.council_id"
                          " where v.id = ?", (conversation_id,)).fetchone()
        if row and agent_id == row["moderator_id"]:      # the moderator's dot: it speaks here, or it does not
            con.execute("update conversations set moderator_off = 1 - moderator_off where id = ?", (conversation_id,))
    if row and agent_id == row["moderator_id"]:
        return changed(row["council_id"], conversation_id)
    with connect() as con:
        row = con.execute("select council_id, members from conversations where id = ?", (conversation_id,)).fetchone()
        ids = json.loads(row["members"])
        ids = [m for m in ids if m != agent_id] if agent_id in ids else ids + [agent_id]
        con.execute("update conversations set members = ? where id = ?", (json.dumps(ids), conversation_id))
    changed(row["council_id"], conversation_id)


def add_file(council_id: int, path: str, members: list[int] | None = None, conversation_id: int | None = None) -> None:
    """Give a file in one conversation, or in every conversation, to all of its
    members or to those named. A member reads it only when it writes there."""
    found = get(council_id)
    with connect() as con:
        for conv in found["conversations"]:
            if conversation_id in (None, conv["id"]):
                given = [m for m in conv["members"] if members is None or m in members]
                if given:
                    con.execute("insert into council_files (council_id, path, members, conversation_id) values (?, ?, ?, ?)",
                                (council_id, path.strip(), json.dumps(given), conv["id"]))
    changed(council_id, conversation_id)


def remove_file(file_id: int, member: int | None = None) -> None:
    """Take a file away from the council, or from one member only."""
    with connect() as con:
        row = con.execute("select council_id, members, conversation_id from council_files where id = ?", (file_id,)).fetchone()
        if not row:
            raise ValueError("There is no such file here.")
        left = [m for m in json.loads(row["members"]) if m != member] if member else []
        if left:
            con.execute("update council_files set members = ? where id = ?", (json.dumps(left), file_id))
        else:
            con.execute("delete from council_files where id = ?", (file_id,))
    changed(row["council_id"], row["conversation_id"])


def set_file_members(file_id: int, members: list[int]) -> None:
    with connect() as con:
        council_id, conv_id = con.execute("select council_id, conversation_id from council_files where id = ?", (file_id,)).fetchone()
        con.execute("update council_files set members = ? where id = ?", (json.dumps(members), file_id))
    changed(council_id, conv_id)


def add_link(council_id: int, link: str) -> None:
    with connect() as con:
        links = json.loads(con.execute("select links from councils where id = ?", (council_id,)).fetchone()[0] or "[]")
        con.execute("update councils set links = ? where id = ?", (json.dumps(links + [link.strip()]), council_id))
    changed(council_id)


def set_way(council_id: int, way: str) -> None:
    """Pick a way from the library or the owner's own: its table becomes the
    council's, and the seats it needs (a judge, say) are added if missing."""
    table = ways.everything().get(way)
    if not table:
        raise ValueError("Pick one of the ways of discussion.")
    found = get(council_id)
    with connect() as con:
        con.execute("update councils set way = ?, way_table = ? where id = ?", (way, json.dumps(table), council_id))
    project = store.get_project(found["project_id"])
    for seat in table["seats"]:
        if seat["name"].lower() not in [s["name"].lower() for s in found["seats"]]:
            add_seat(council_id, seat["name"], seat.get("role", ""), seat.get("background", ""), seat.get("why", ""),
                     bool(seat.get("votes", True)), project["model"], project["effort"])
    changed(council_id)


def set_table(council_id: int, table: dict, name: str = "", shared_prompt: str | None = None) -> None:
    """The owner's changes to the way's table, for this council."""
    found = get(council_id)
    table = dict(ways.clean(table), about=found["table"]["about"], when=found["table"].get("when", ""),
                 seats=found["table"]["seats"], tag=found["table"]["tag"])
    with connect() as con:
        con.execute("update councils set way = ?, way_table = ? where id = ?",
                    (" ".join(name.split()) or found["way"], json.dumps(table), council_id))
        if shared_prompt is not None:
            con.execute("update councils set shared_prompt = ? where id = ?", (shared_prompt.strip(), council_id))
    changed(council_id)


def propose(council_id: int, wrote: dict | None) -> None:
    """A table Agora filled from the owner's description; it waits for the owner to use it or drop it."""
    store.set_setting(f"council-proposed-{council_id}",
                      dict(ways.clean(wrote), shared_prompt=str(wrote.get("shared_prompt") or "")) if wrote else None)


def proposed(council_id: int) -> dict | None:
    found = store.setting(f"council-proposed-{council_id}", None)
    return dict(found, definition=ways.describe(found)) if found else None


def set_shared_draft(council_id: int, text: str | None) -> None:
    with connect() as con:
        con.execute("update councils set shared_draft = ? where id = ?", ((text or "").strip() or None, council_id))


def task_output(task: dict) -> str:
    """What a task came to, for a helper that writes from earlier work: each
    agent's last message, and each council's result."""
    lines = []
    for agent in task["agents"]:
        if agent["mode"] in ("member", "moderator"):
            continue
        last = [m["text"] for m in store.messages(agent["id"]) if m["sender"] == "agent"][-1:]
        said = say_back.read(last[0]) if last else None
        lines += [f"{agent['name']}: {(said.understood if said and said.readable and said.understood else last[0])[:1500]}"] if last else []
    for council in task["councils"]:
        points = get(council["id"])["outcome"] or []
        lines += [f"Council {council['name']}: " + "; ".join(f"{p['text']} ({p['state']})" for p in points)] if points else []
    return "\n".join(lines)


def set_seat_prompt(agent_id: int, prompt: str) -> None:
    with connect() as con:
        con.execute("update agents set prompt = ? where id = ?", (prompt.strip() or None, agent_id))
        council_id = con.execute("select council_id from agents where id = ?", (agent_id,)).fetchone()[0]
    changed(council_id)


def about(council: dict, seat: dict | None = None, idea: str = "") -> str:
    """What Agora is told to write a council's rules or one seat's prompt."""
    lines = [f"Question: {question_of(council)}", f"Present way of discussion: {council['way']}. {council['definition']}",
             "Seats: " + ", ".join(f"{s['name']} ({s['role']})" for s in council["members"]),
             "Agora runs the rounds: all members write at the same time, then their turns are posted in order.",
             "A moderator speaks once a round." if council["moderator"] else "It has no moderator."]
    if seat:
        lines += [f"The member: {seat['name']}. Role: {seat['role']}. Background: {seat.get('background') or 'not said'}. "
                  f"Why it sits: {seat.get('why') or 'not said'}."]
    return "\n".join(lines) + f"\nRough idea: {' '.join(idea.split())}"


def full_prompt(council: dict, seat: dict, conv: dict | None = None) -> str:
    """Exactly what a member is sent when it writes in a conversation: its own
    instructions, then its brief for that conversation."""
    own = seat.get("prompt") or prompts.PROMPTS["member"]
    return "MODE: member\n" + own + "\n\n" + brief(council, seat, conv) + "\n" + prompts.naming()


def start_conversation(council_id: int, name: str, members: list[int]) -> int:
    with connect() as con:
        made = con.execute("insert into conversations (council_id, name, members) values (?, ?, ?)",
                           (council_id, name.strip() or "Conversation", json.dumps(members))).lastrowid
    return made                                         # it starts on its own; the other conversations go on untouched


def rename_conversation(conversation_id: int, name: str) -> None:
    if not name.strip():
        raise ValueError("Give the conversation a name.")
    with connect() as con:
        con.execute("update conversations set name = ? where id = ?", (name.strip(), conversation_id))


def delete_conversation(conversation_id: int) -> None:
    """A conversation goes to Deleted with its messages and files; it can be
    brought back from there. A council keeps at least one conversation."""
    with connect() as con:
        conv = con.execute("select * from conversations where id = ?", (conversation_id,)).fetchone()
        if not conv:
            raise ValueError("There is no such conversation.")
        if con.execute("select count(*) from conversations where council_id = ?", (conv["council_id"],)).fetchone()[0] < 2:
            raise ValueError("A council needs at least one conversation. Add another before deleting this one.")
        said = [r[0] for r in con.execute("select id from talk where conversation_id = ? and hidden = 0", (conversation_id,))]
        files = [dict(r) for r in con.execute("select * from council_files where conversation_id = ?", (conversation_id,))]
        project_id, council_name = con.execute("select s.project_id, c.name from councils c join tasks t on t.id = c.task_id"
                                               " join steps s on s.id = t.step_id where c.id = ?", (conv["council_id"],)).fetchone()
        con.execute("insert into trash (kind, item_id, project_id, label, place, also, data) values ('talk', ?, ?, ?, ?, ?, ?)",
                    (conv["council_id"], project_id, conv["name"], council_name,
                     f"{len(said)} message{'' if len(said) == 1 else 's'}, {len(files)} file{'' if len(files) == 1 else 's'}",
                     json.dumps({"hide": said, "conversation": dict(conv), "files": files})))
        con.executemany("update talk set hidden = 1 where id = ?", [(i,) for i in said])
        con.execute("delete from council_files where conversation_id = ?", (conversation_id,))
        con.execute("delete from drafts where conversation_id = ?", (conversation_id,))
        con.execute("delete from questions where conversation_id = ? and answer is null", (conversation_id,))
        con.execute("delete from conversations where id = ?", (conversation_id,))


def set_members(conversation_id: int, members: list[int]) -> None:
    with connect() as con:
        council_id = con.execute("select council_id from conversations where id = ?", (conversation_id,)).fetchone()[0]
        was = json.loads(con.execute("select members from conversations where id = ?", (conversation_id,)).fetchone()[0])
        kept = [m for m in was if m in members] + [m for m in members if m not in was]      # the speaking order stays
        con.execute("update conversations set members = ? where id = ?", (json.dumps(kept), conversation_id))
    changed(council_id, conversation_id)


def changed(council_id: int, conversation_id: int | None = None) -> None:
    """A change to the setup while the council runs stops the current round
    and starts it again: that round's words leave the record shown. A change
    to one conversation does so for that conversation only."""
    with connect() as con:
        if con.execute("select state from councils where id = ?", (council_id,)).fetchone()[0] != "Running":
            return
        for c in con.execute("select id, round from conversations where council_id = ? and ended = 0 and round > 0",
                             (council_id,)).fetchall():
            if conversation_id in (None, c["id"]):
                con.execute("update talk set hidden = 1 where council_id = ? and conversation_id = ? and round = ?",
                            (council_id, c["id"], c["round"]))
                _clear(con, council_id, c["round"], c["id"])
                con.execute("update conversations set round = round - 1 where id = ?", (c["id"],))


def _clear(con, council_id: int, from_round: int, conversation_id: int | None = None) -> None:
    """Forget what was under way from a round on, in one conversation or in all: drafts and open questions."""
    only, value = (" and conversation_id = ?", (conversation_id,)) if conversation_id else ("", ())
    con.execute("delete from drafts where council_id = ?" + only, (council_id, *value))
    con.execute("delete from questions where council_id = ? and answer is null and round >= ?" + only, (council_id, from_round, *value))
    con.execute("update conversations set turns = '[]', epoch = epoch + 1 where council_id = ?" + only.replace("conversation_id", "id"),
                (council_id, *value))
    con.execute("update agents set state = 'Idle' where council_id = ? and state in ('Asks you', 'Thinking', 'Ready')",
                (council_id,))
    if conversation_id:                                 # a member still waits in another conversation: it shows that
        con.execute("update agents set state = 'Ready' where council_id = ? and state = 'Idle' and id in"
                    " (select agent_id from drafts where council_id = ? and text != '')", (council_id, council_id))
        con.execute("update agents set state = 'Asks you' where council_id = ? and id in (select agent_id from questions"
                    " where council_id = ? and answer is null and path_id = (select path_id from councils where id = ?))",
                    (council_id, council_id, council_id))


# ---------- the discussion

def talk(council_id: int, conversation_id: int | None = None) -> list[dict]:
    """Every message shown, in time order; each with its votes and question."""
    with connect() as con:
        path = con.execute("select path_id from councils where id = ?", (council_id,)).fetchone()[0]
        rows = [dict(r) for r in con.execute(
            "select t.*, a.name speaker, w.name as_name, v.name conv,"
            " (select group_concat(c.thinking, char(10) || char(10)) from calls c where c.talk_id = t.id) thinking"
            " from talk t left join agents a on a.id = t.agent_id"
            " left join agents w on w.id = t.as_agent left join conversations v on v.id = t.conversation_id"
            " where t.council_id = ? and t.hidden = 0 and t.path_id = ?" +
            (" and t.conversation_id in (?, 0)" if conversation_id else "") + " order by t.id",
            (council_id, path, conversation_id) if conversation_id else (council_id, path))]
    for r in rows:
        if r["sender"] == "vote" and not r["agent_id"]:
            r["speaker"] = "Vote"                        # a vote's result, posted by Agora for everyone to read
        r["votes"] = prompts.votes(r["text"]) if r["sender"] in ("agent", "vote") else []
        r["passed"] = r["sender"] == "agent" and prompts.passed(r["text"])
        r["to"] = json.loads(r["to_members"]) if r["to_members"] else None
        r["lonely"] = False
    _ballots(rows)
    return rows


def _ballots(rows: list[dict]) -> dict[int, list[dict]]:
    """One ballot per conversation, read from its messages in order: a POINT
    line adds a numbered point; a vote names a point by its number (or, as
    before the ballot, by its words) and counts on that point. Each vote is
    rewritten to its point's words and number, so the count groups them."""
    ballots: dict[int, list[dict]] = {}
    norm = lambda s: " ".join(s.lower().split())
    def find(ballot, ref):
        number = re.match(r"\s*P(\d+)\b", ref, re.I) or re.fullmatch(r"\s*(\d+)\s*", ref)   # "50 words" is words
        if number and 0 < int(number.group(1)) <= len(ballot):
            return ballot[int(number.group(1)) - 1]
        return next((p for p in ballot if norm(p["text"]) == norm(ref)), None)
    def add(ballot, text, r):
        found = find(ballot, text)
        if found:
            return found
        ballot.append({"id": f"P{len(ballot) + 1}", "text": text.strip(), "raised_by": r["speaker"] or "You", "by": {}})
        return ballot[-1]
    for r in rows:
        if r["sender"] not in ("agent", "owner", "vote") or r["passed"]:
            continue
        ballot = ballots.setdefault(r["conversation_id"], [])
        for text in prompts.points(r["text"]):
            add(ballot, text, r)
        for v in r["votes"]:
            point = find(ballot, v["point"]) or add(ballot, v["point"], r)
            v["point"], v["pid"] = point["text"], point["id"]
            point["by"][r["speaker"]] = v["vote"]
    for ballot in ballots.values():
        for p in ballot:
            sides = [s.lower() for s in p["by"].values()]
            p["count"] = ", ".join(f"{sides.count(s)} {s}" for s in sorted(set(sides)))
    return ballots


def add_vote(council_id: int, conversation_id: int, seat_id: int | None, text: str) -> int:
    """A member's vote on a called point, or (no seat) the vote's result, in the round just ended."""
    with connect() as con:
        row = con.execute("select v.round, k.path_id from conversations v join councils k on k.id = v.council_id where v.id = ?",
                          (conversation_id,)).fetchone()
        return con.execute("insert into talk (council_id, conversation_id, round, agent_id, sender, text, alone, path_id)"
                           " values (?, ?, ?, ?, 'vote', ?, 0, ?)",
                           (council_id, conversation_id, row["round"], seat_id, text, row["path_id"])).lastrowid


def pending_calls(found: dict) -> list[dict]:
    """The votes members called in the round just ended, one per member, that
    Agora has not held yet. A call names a point on the ballot and its case."""
    conv_id, rnd = found["conv"]["id"], found["round"]
    said = talk(found["id"], conv_id)
    ballot_now = _ballots(said).get(conv_id, [])
    held = {m.group(1) for t in said if t["sender"] == "vote" and not t["agent_id"] and t["round"] == rnd
            and (m := re.match(r"Result on (P\d+)", t["text"]))}
    out = []
    for t in said:
        if t["sender"] != "agent" or t["round"] != rnd or t["conversation_id"] != conv_id or t["passed"]:
            continue
        for ref, case in prompts.calls(t["text"])[:1]:
            point = next((p for p in ballot_now if p["id"].lower() == ref.strip().lower()
                          or " ".join(p["text"].lower().split()) == " ".join(ref.lower().split())), None)
            if point and point["id"] not in held and point["id"] not in {c["pid"] for c in out}:
                out.append({"pid": point["id"], "text": point["text"], "case": case, "caller": t["speaker"]})
    return out


def ballot(council_id: int, conversation_id: int) -> list[dict]:
    """A conversation's ballot: its numbered points, each with its count."""
    return _ballots(talk(council_id, conversation_id)).get(conversation_id, [])


def say(council_id: int, conversation_id: int, text: str, as_agent: int | None = None, to: list[int] | None = None) -> dict:
    """The owner writes in a conversation, as themselves or as a member, to all
    of its members or to some. The members it is for take part in the next round."""
    found = get(council_id)
    conv = next((c for c in found["conversations"] if c["id"] == conversation_id), None)
    if not conv:
        raise ValueError("There is no such conversation.")
    others = [m for m in conv["members"] if m != as_agent]
    to = [m for m in to or [] if m in others]
    if 0 < len(to) < len(others):
        others = to
    else:
        to = None
    with connect() as con:
        message_id = con.execute(
            "insert into talk (council_id, conversation_id, round, sender, as_agent, text, path_id, to_members)"
            " values (?, ?, ?, 'owner', ?, ?, ?, ?)", (council_id, conversation_id, conv["round"], as_agent,
                                                      text.strip(), found["path_id"], json.dumps(to) if to else None)).lastrowid
    if conv["ended"] and others:
        reopen(council_id, conversation_id)
    return {"id": message_id, "lonely": not others}


def agora_line(council_id: int, text: str, conversation_id: int) -> None:
    """A short line by Agora itself, shown in its conversation and given to no member."""
    with connect() as con:
        row = con.execute("select v.round, k.path_id from conversations v join councils k on k.id = v.council_id where v.id = ?",
                          (conversation_id,)).fetchone()
        con.execute("insert into talk (council_id, conversation_id, round, sender, text, path_id) values (?, ?, ?, 'agora', ?, ?)",
                    (council_id, conversation_id, row["round"], text, row["path_id"]))


def brief_parts(council: dict, seat: dict, conv: dict | None = None) -> list[dict]:
    """The four things a member is given in a conversation, each under a plain label for showing."""
    conv = conv or conversation(council, seat_id=seat["id"])
    present = [s for s in council["seats"] if s["id"] != seat["id"]]
    files = [f["path"] for f in council["files"] if seat["id"] in f["members"] and conv and f["conversation_id"] == conv["id"]]
    order = order_in(council, conv) if conv else council["order"]
    turn = prompts.MEMBER_RULES + ". Turns are posted in this order: " + ", ".join(s["name"] for s in order) + "."
    shared = council.get("shared_prompt") or ""
    examples = marked_examples()
    part = lambda label, lines, long=False: {"label": label, "text": "\n".join(lines), "long": long}
    return [p for p in [
        part("Background", [f"You are {seat['name']}. Your background: {seat.get('background') or seat['role']}.",
                           f"Why you sit: {seat.get('why') or seat['role']}."]),
        part("Rules", [f"Rules that matter: {shared} {turn} The way of discussion: {council['way']}. {council['definition']}"]),
        part("Marked questions", examples) if examples else None,
        part("Question", [f"Question: {question_of(council)}"]),
        part("Files", ["Files that matter: " + (", ".join(files) or "none.")]),
        *[part(c.splitlines()[0].strip("- "), [c], True) for c in _contents(council["project_id"], files)],
        part("Others", ["Who else is present:", *[f"- {s['name']}: {s['role']}" for s in present]]),
        part("Permissions", can_do(tools_of(council, seat)[0], bool(seat["votes"])))] if p]


def brief(council: dict, seat: dict, conv: dict | None = None) -> str:
    """The four things a member is given, and nothing else."""
    return "\n".join(p["text"] for p in brief_parts(council, seat, conv))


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


def seen_by(council_id: int, seat_id: int, conversation_id: int) -> list[dict]:
    """What a member has heard in one conversation: its posted messages, but
    for an owner's message meant for other members only. A member that sits in
    two conversations is two of itself: what it hears in one stays there."""
    return [m for m in talk(council_id) if m["conversation_id"] == conversation_id and m["sender"] != "agora" and
            (not m["to"] or seat_id in m["to"] or seat_id == m["as_agent"])]


def add_turn(council_id: int, conversation_id: int, seat_id: int, text: str, moderator: bool = False, whole: bool = False) -> int:
    """Post a turn; it was written without seeing the other turns of its round."""
    with connect() as con:
        row = con.execute("select v.round, k.path_id from conversations v join councils k on k.id = v.council_id where v.id = ?",
                          (conversation_id,)).fetchone()
        con.execute("delete from drafts where council_id = ? and agent_id = ? and conversation_id = ?",
                    (council_id, seat_id, conversation_id))
        made = con.execute("insert into talk (council_id, conversation_id, round, agent_id, sender, text, alone, path_id, whole)"
                           " values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                           (council_id, conversation_id, row["round"], seat_id, "moderator" if moderator else "agent",
                            text, int(not moderator), row["path_id"], int(whole))).lastrowid
    store.link_calls(seat_id, conversation_id, talk_id=made)       # the calls that led to this turn
    return made


# ---------- the round Agora runs

def rest(council_id: int, conversation_id: int, why: str) -> None:
    """A conversation's rounds stop and wait for the owner, who goes on or ends it."""
    with connect() as con:
        resting = con.execute("select resting from conversations where id = ?", (conversation_id,)).fetchone()[0]
        con.execute("update conversations set resting = 1 where id = ?", (conversation_id,))
    if not resting:
        agora_line(council_id, why, conversation_id)


def under_way() -> list[int]:
    with connect() as con:
        return [r[0] for r in con.execute("select id from councils where state = 'Running' and run = 'Running'")]


def start(council_id: int) -> None:
    with connect() as con:
        con.execute("update councils set state = 'Running' where id = ? and state = 'Setup'", (council_id,))


def _taking_part(found: dict) -> list[list[int]]:
    """Who writes a turn in the next round, and where: the seats the way's row
    for that round names. While the last row repeats, a member that had nothing
    to add sits out until someone it hears adds something new."""
    table, rnd = found["table"], found["round"]
    if not table["repeat"] and rnd >= len(table["rounds"]) and not found["force"]:
        return []                                        # the way's last round is done
    row = ways.row_for(table, rnd + 1)
    seats = [s for s in found["members"] if s["run"] == "Running" and ways.writes(row, s["name"])]
    pairs = [[s["id"], c["id"]] for c in found["conversations"] for s in seats if s["id"] in c["members"]]
    if rnd == 0 or found["force"] or rnd < len(table["rounds"]):
        return pairs                                     # a round with its own row asks something new of everyone
    out = []
    for seat_id, conv_id in pairs:
        heard = seen_by(found["id"], seat_id, conv_id)
        own = [n for n, m in enumerate(heard) if m["agent_id"] == seat_id and m["sender"] == "agent"]
        new = [m for m in heard[own[-1] + 1:] if m["sender"] in ("agent", "owner") and not m["passed"]] if own else []
        if not own or not heard[own[-1]]["passed"] or new:
            out.append([seat_id, conv_id])
    return out


def begin_round(found: dict) -> bool:
    """Start a conversation's next round. False when no member in it has anything to answer."""
    turns = _taking_part(found)
    if not turns:
        return False
    with connect() as con:
        con.execute("delete from drafts where council_id = ? and conversation_id = ?", (found["id"], found["conv"]["id"]))
        con.execute("update conversations set round = round + 1, turns = ?, force = 0, resting = 0 where id = ?",
                    (json.dumps(turns), found["conv"]["id"]))
    return True


def turn_states(found: dict) -> list[dict]:
    """Each turn of the round under way: none (to be written), asking, drafted,
    spoken, or failed (no turn this round). For a whole council: every conversation's."""
    if "conv" not in found:
        return [t for c in found["conversations"] for t in turn_states(view(found, c))]
    rnd = found["round"]
    spoken = {(t["agent_id"], t["conversation_id"]) for t in talk(found["id"]) if t["round"] == rnd and t["sender"] == "agent"}
    with connect() as con:
        drafted = {(r["agent_id"], r["conversation_id"]): r["text"] for r in con.execute(
            "select * from drafts where council_id = ? and round = ?", (found["id"], rnd))}
    asking = {(q["agent_id"], q["conversation_id"]) for q in found["questions"] if q["round"] == rnd}
    seats = {s["id"]: s for s in found["members"]}
    convs = {c["id"]: c for c in found["conversations"]}
    out = []
    for seat_id, conv_id in found["turns"]:
        if seat_id in seats and conv_id in convs and seat_id in convs[conv_id]["members"]:
            key = (seat_id, conv_id)
            status = ("spoken" if key in spoken else "asking" if key in asking else "none" if key not in drafted
                      else "drafted" if drafted[key] else "failed")
            out.append({"seat": seats[seat_id], "conv": convs[conv_id], "status": status, "text": drafted.get(key)})
    return out


def states_in(found: dict, conv: dict) -> dict[int, str]:
    """What each member of a conversation is doing in it right now."""
    if found["state"] != "Running" or conv["ended"]:
        return {m: "Idle" if found["state"] == "Setup" else "Done" for m in conv["members"]}
    turns = {t["seat"]["id"]: t for t in turn_states(view(found, conv))}
    last = {}
    for t in talk(found["id"], conv["id"]):
        if t["sender"] == "agent":
            last[t["agent_id"]] = t["passed"]
    seats = {s["id"]: s for s in found["members"]}
    out = {}
    for m in conv["members"]:
        t, seat = turns.get(m), seats.get(m, {})
        if seat.get("run") in ("Paused", "Stopped"):
            out[m] = seat["run"]
        elif not t or t["status"] == "spoken":
            out[m] = "Nothing to add" if last.get(m) else "Spoke" if m in last else "Idle"
        else:
            out[m] = {"asking": "Asks you", "drafted": "Ready", "failed": "Failed"}.get(
                t["status"], "Thinking" if seat.get("state") == "Thinking" else "Idle")
    return out


def save_draft(found: dict, seat_id: int, conv_id: int, text: str) -> None:
    """A member's turn, kept until every turn of the round is in. Empty: no turn this round."""
    with connect() as con:
        con.execute("delete from drafts where council_id = ? and agent_id = ? and conversation_id = ?",
                    (found["id"], seat_id, conv_id))
        con.execute("insert into drafts (council_id, round, agent_id, conversation_id, text) values (?, ?, ?, ?, ?)",
                    (found["id"], found["round"], seat_id, conv_id, text))


# ---------- the members' questions to the owner, and the record of them

def asked(found: dict, seat_id: int) -> list[dict]:
    """The questions a member asked in its conversation's round under way, with the answers given."""
    with connect() as con:
        return [dict(r) for r in con.execute(
            "select * from questions where council_id = ? and agent_id = ? and round = ? and path_id = ? and conversation_id = ?"
            " order by id", (found["id"], seat_id, found["round"], found["path_id"], found["conv"]["id"]))]


def ask(found: dict, seat: dict, conv_id: int, told: str, reply: str, questions: list[dict]) -> None:
    """Agora collects a member's questions; each is kept for good with where it came from."""
    project = store.get_project(found["project_id"])
    with connect() as con:
        for q in questions:
            con.execute(
                "insert into questions (council_id, agent_id, conversation_id, project_id, project, council, about, member,"
                " role, round, path_id, turn_prompt, reply, question, options) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (found["id"], seat["id"], conv_id, found["project_id"], project["name"], found["name"], found["question"],
                 seat["name"], seat["role"], found["round"], found["path_id"], told, reply, q["text"], json.dumps(q["options"])))


def answer(question_id: int, text: str, mark: str = "", why: str = "") -> dict:
    """The owner answers one question. The answer goes to the member that asked,
    and closes that question only. Returns the question."""
    if not text.strip():
        raise ValueError("Give an answer.")
    with connect() as con:
        row = con.execute("select * from questions where id = ? and answer is null", (question_id,)).fetchone()
        if not row:
            raise ValueError("There is no such question waiting.")
        con.execute("update questions set answer = ?, answered_at = datetime('now') where id = ?", (text.strip(), question_id))
        left = con.execute("select count(*) from questions where agent_id = ? and answer is null", (row["agent_id"],)).fetchone()[0]
        if not left:
            con.execute("update agents set state = 'Idle' where id = ? and state = 'Asks you'", (row["agent_id"],))
    if mark:
        mark_question(question_id, mark, why)
    return dict(row)


def mark_question(question_id: int, mark: str, why: str = "") -> None:
    """Was the question necessary? The owner's mark and reason, shown to members as an example."""
    if mark not in ("necessary", "unnecessary"):
        raise ValueError("Mark it necessary or unnecessary.")
    with connect() as con:
        con.execute("update questions set mark = ?, why = ? where id = ?", (mark, why.strip(), question_id))


def question_record() -> list[dict]:
    """Every question ever asked in a council, newest first."""
    with connect() as con:
        return [dict(r, options=json.loads(r["options"])) for r in con.execute("select * from questions order by id desc")]


def marked_examples(each: int = 3) -> list[str]:
    """The most recent questions the owner marked, from all projects, for a member to learn from."""
    with connect() as con:
        rows = [r for mark in ("necessary", "unnecessary") for r in con.execute(
            "select * from questions where mark = ? order by id desc limit ?", (mark, each))]
    if not rows:
        return []
    return ["Earlier questions the person marked, to help you judge when to ask:"] + [
        f'- In a council on "{r["about"]}", a member ({r["role"] or r["member"]}) was told: "{r["turn_prompt"]}" It asked: '
        f'"{r["question"]}" The person marked this {r["mark"]}' + (f' because: {r["why"]}' if r["why"] else "") + "."
        for r in rows]


def reopen(council_id: int, conversation_id: int | None = None) -> None:
    """The owner adds input or asks for a round after the end: the discussion
    goes on, in that conversation or in all, and the council's result is dropped."""
    with connect() as con:
        con.execute("update councils set state = 'Running', outcome = null, confirmed = 0, ended_at = null"
                    " where id = ? and state = 'Ended'", (council_id,))
        con.execute("update conversations set ended = 0, outcome = null where council_id = ?" +
                    (" and id = ?" if conversation_id else ""), (council_id, conversation_id) if conversation_id else (council_id,))
        con.execute("update agents set state = 'Idle' where council_id = ? and state = 'Done'", (council_id,))


def new_round(council_id: int, conversation_id: int | None = None) -> None:
    """The owner asks for a round, in one conversation or in all: every member of it takes part."""
    reopen(council_id, conversation_id)
    with connect() as con:
        con.execute("update conversations set force = 1 where council_id = ?" + (" and id = ?" if conversation_id else ""),
                    (council_id, conversation_id) if conversation_id else (council_id,))


def end_conversation(council_id: int, conversation_id: int, points: list[dict]) -> None:
    """A conversation ends with its own result."""
    with connect() as con:
        con.execute("update conversations set ended = 1, resting = 0, outcome = ? where id = ?", (json.dumps(points), conversation_id))
        _clear(con, council_id, 0, conversation_id)


def end(council_id: int, points: list[dict]) -> None:
    """Every conversation has ended: the council's result is suggested to the owner."""
    with connect() as con:
        con.execute("update councils set state = 'Ended', ended_at = datetime('now'), outcome = ?, confirmed = 0"
                    " where id = ?", (json.dumps(points), council_id))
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


def add_point(council_id: int, text: str) -> None:
    """The owner adds a point of their own to the result Agora suggested."""
    if not text.strip():
        raise ValueError("Write the point.")
    with connect() as con:
        points = json.loads(con.execute("select outcome from councils where id = ?", (council_id,)).fetchone()[0] or "[]")
        points.append({"text": text.strip(), "state": "yours", "raised_by": "you", "votes": [], "decided": "Accepted"})
        con.execute("update councils set outcome = ? where id = ?", (json.dumps(points), council_id))


def confirm(council_id: int) -> None:
    """The owner confirms the result: every point not rejected is kept."""
    with connect() as con:
        row = con.execute("select outcome, state from councils where id = ?", (council_id,)).fetchone()
        if row["state"] != "Ended":
            raise ValueError("The discussion has not ended.")
        points = json.loads(row["outcome"] or "[]")
        for p in points:
            p.setdefault("decided", "Accepted")
            p["decided"] = p["decided"] or "Accepted"
        con.execute("update councils set outcome = ?, confirmed = 1 where id = ?", (json.dumps(points), council_id))
    from . import records
    records.council_done(council_id)                   # its result and its discussion, as two files
    from . import work
    work.council_decided(council_id)                   # the subtasks it works on are finished with its result


def call_again(council_id: int, same: bool, give_outcome: bool) -> int:
    """The council again, in the same task, with the same members (who keep
    what they said) or fresh ones, given the earlier outcome or not."""
    old = get(council_id)
    shared = old.get("shared_prompt") or ""
    if give_outcome and old["outcome"]:
        shared += "\nThe earlier council's result:\n" + "\n".join(f"- {p['text']} ({p['state']})" for p in old["outcome"])
    with connect() as con:
        new_id = con.execute("insert into councils (task_id, name, question, way, why_way, shared_prompt, state, links,"
                             " way_table, recommended_way)"
                             " values (?, ?, ?, ?, ?, ?, 'Setup', ?, ?, ?)",
                             (old["task_id"], old["name"] + " again", old["question"], old["way"], old["why_way"],
                              shared.strip(), json.dumps(old["links"]),
                              old["way_table"], old["recommended_way"])).lastrowid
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
        con.execute("delete from council_files where council_id = ?", (new_id,))
        con.execute("delete from conversations where council_id = ?", (new_id,))
    for c in old["conversations"]:
        made = start_conversation(new_id, c["name"], [seats[m] for m in c["members"] if m in seats])
        with connect() as con:
            con.execute("update conversations set moderator_after = ?, moderator_off = ? where id = ?",
                        (seats.get(c["moderator_after"]), c.get("moderator_off", 0), made))
        for f in old["files"]:
            if f["conversation_id"] == c["id"]:
                add_file(new_id, f["path"], [seats[m] for m in f["members"] if m in seats], made)
    return new_id


# ---------- saved setups, from this project or another

def save_setup(council_id: int, name: str) -> int:
    found = get(council_id)
    data = {"way": found["way"], "table": found["table"], "shared_prompt": found.get("shared_prompt"), "moderator": bool(found["moderator"]),
            "seats": [dict({k: s[k] for k in ("name", "role", "background", "why", "votes", "model", "effort")},
                           instructions=s.get("prompt") or "") for s in found["members"]]}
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
        known = data.get("table") or data["way"] in ways.everything()
        con.execute("update councils set way = ?, way_table = ?, shared_prompt = ?, moderator_id = null where id = ?",
                    (data["way"] if known else prompts.WAYS[0], json.dumps(ways.clean(data["table"])) if data.get("table") else None,
                     data.get("shared_prompt"), council_id))
    from . import past
    for agent_id in old:
        past.delete("agent", agent_id)
    for s in data["seats"]:
        made = add_seat(council_id, s["name"], s["role"], s["background"] or "", s["why"] or "", bool(s["votes"]),
                        s["model"], s["effort"])
        if s.get("instructions"):
            set_seat_prompt(made, s["instructions"])
    if data.get("moderator"):
        add_moderator(council_id)


# ---------- set up again: Agora writes a new setup from the owner's words and the files picked

def setup_again_text(found: dict, idea: str, paths: list[str], keep: bool, discussion: bool) -> str:
    """What Agora is given to write a new setup: the owner's words, the question
    and the files' text; with keep, the present setup too, and with discussion,
    each conversation's ballot and last summary."""
    lines = [f"Question: {question_of(found)}", f"The person asks: {' '.join(idea.split())}"]
    if keep:
        lines += ["Change the present setup only where the person asks, and keep the rest as it is.",
                  f"Present name: {found['name']}", f"Present way of discussion: {found['way']}",
                  f"Present shared prompt: {found.get('shared_prompt') or 'none'}",
                  "A summarizer sums up each round." if found["moderator"] else "There is no summarizer.",
                  "Present seats:"]
        lines += [f"- {s['name']} ({s['role']}). Votes: {'yes' if s['votes'] else 'no'}. Background: {s.get('background') or 'not said'}."
                  f" Instructions: {s.get('prompt') or 'the usual ones'}" for s in found["members"]]
    if keep and discussion:
        for c in found["conversations"]:
            said = talk(found["id"], c["id"])
            summary = next((t["text"] for t in reversed(said) if t.get("whole") or t["sender"] == "moderator"), "")
            if said:
                lines += [f"The discussion so far in {c['name']}:", prompts.ballot_text(ballot(found["id"], c["id"])),
                          f"Last summary: {summary or 'none yet'}"]
    read = _contents(found["project_id"], paths)
    return "\n".join(lines + (["Files:", *read] if read else []))


def set_setup_draft(council_id: int, draft: dict | None) -> None:
    store.set_setting(f"council-setup-{council_id}", draft)


def setup_draft(council_id: int) -> dict | None:
    return store.setting(f"council-setup-{council_id}", None)


def use_setup_draft(council_id: int) -> None:
    """The new setup replaces the present one. The present one is kept under
    Saved setups; every conversation starts again with no messages."""
    draft = setup_draft(council_id)
    if not draft:
        raise ValueError("No new setup waits.")
    found, wrote = get(council_id), draft["wrote"]
    save_setup(council_id, f"{found['name']}, before Set up again")
    for c in found["conversations"]:
        try:
            reset_conversation(council_id, c["id"])
        except ValueError:                                # no messages there yet
            pass
    old = [s["id"] for s in found["seats"]]
    way = wrote.get("way") if wrote.get("way") in ways.LIBRARY else prompts.WAYS[0]
    with connect() as con:
        con.execute("delete from council_files where council_id = ?", (council_id,))
        con.execute("delete from conversations where council_id = ?", (council_id,))
        if not (draft["keep"] and way == found["way"]):   # a new way starts from its usual rounds
            con.execute("update councils set way = ?, why_way = ?, way_table = null where id = ?",
                        (way, wrote.get("why", ""), council_id))
        con.execute("update councils set shared_prompt = ?, moderator_id = null where id = ?",
                    ((wrote.get("shared_prompt") or "").strip() or None, council_id))
    from . import past
    for agent_id in old:
        past.delete("agent", agent_id)
    project = store.get_project(found["project_id"])
    for seat in wrote.get("seats", [])[:8]:
        made = add_seat(council_id, seat.get("name") or "Member", seat.get("role", ""), seat.get("background", ""),
                        seat.get("why", ""), bool(seat.get("votes", True)), project["model"], project["effort"])
        if (seat.get("instructions") or "").strip():
            set_seat_prompt(made, seat["instructions"].strip())
    if wrote.get("moderator", bool(found["moderator"])):
        add_moderator(council_id)
    for path in draft["files"]:
        add_file(council_id, path)
    set_setup_draft(council_id, None)
    changed(council_id)


# ---------- edit, go back and fork in a discussion; its paths

def _talk_row(talk_id: int) -> dict:
    with connect() as con:
        row = con.execute("select * from talk where id = ?", (talk_id,)).fetchone()
    if not row:
        raise ValueError("There is no such message.")
    return dict(row)


def _hide_from(row: dict, label: str) -> None:
    """The message and what came after it in its conversation, on this path, move to Deleted."""
    with connect() as con:
        ids = [r[0] for r in con.execute("select id from talk where council_id = ? and path_id = ? and hidden = 0"
                                         " and id >= ? and conversation_id = ?",
                                         (row["council_id"], row["path_id"], row["id"], row["conversation_id"]))]
        project_id, council_name = con.execute("select s.project_id, c.name from councils c join tasks t on t.id = c.task_id"
                                               " join steps s on s.id = t.step_id where c.id = ?", (row["council_id"],)).fetchone()
        con.execute("insert into trash (kind, item_id, project_id, label, place, also, data) values ('talk', ?, ?, ?, ?, ?, ?)",
                    (row["council_id"], project_id, label, council_name, f"{len(ids)} message{'' if len(ids) == 1 else 's'}",
                     json.dumps({"hide": ids})))
        con.executemany("update talk set hidden = 1 where id = ?", [(i,) for i in ids])
        conv = con.execute("select members, ended from conversations where id = ?", (row["conversation_id"],)).fetchone()
        if conv and not conv["ended"] and \
                con.execute("select state from councils where id = ?", (row["council_id"],)).fetchone()[0] == "Running":
            _clear(con, row["council_id"], row["round"], row["conversation_id"])     # the round of that message is written again
            pairs = [[m, row["conversation_id"]] for m in json.loads(conv["members"])]
            con.execute("update conversations set round = ?, turns = ?, resting = 0 where id = ?",
                        (max(row["round"], 1), json.dumps(pairs), row["conversation_id"]))


def edit_talk(talk_id: int, text: str) -> int:
    """A new version of a message, as its sender; the original stays in the
    record, and what came after it moves to Deleted. Returns the new id."""
    row = _talk_row(talk_id)
    _hide_from(row, "Messages after an edit")
    with connect() as con:
        return con.execute("insert into talk (council_id, conversation_id, round, agent_id, sender, as_agent, text, alone, path_id,"
                           " to_members) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",          # for the same members as before
                           (row["council_id"], row["conversation_id"], row["round"], row["agent_id"], row["sender"],
                            row["as_agent"], text.strip(), row["alone"], row["path_id"], row["to_members"])).lastrowid


def go_back_talk(talk_id: int) -> dict:
    """Back to just before a message: it waits in the send box, as its sender."""
    row = _talk_row(talk_id)
    _hide_from(row, "Messages after a restore")
    draft = {"text": row["text"], "as": row["agent_id"] or row["as_agent"], "conversation": row["conversation_id"],
             "to": json.loads(row["to_members"]) if row["to_members"] else []}
    store.set_setting(f"council-draft-{row['council_id']}", draft)
    return draft


def reset_conversation(council_id: int, conversation_id: int) -> dict:
    """A conversation from scratch: Restore at its first message, so every
    message moves to Deleted and the members keep no memory of them."""
    with connect() as con:
        first = con.execute("select t.id from talk t join councils k on k.id = t.council_id where t.council_id = ?"
                            " and t.conversation_id = ? and t.hidden = 0 and t.path_id = k.path_id order by t.id limit 1",
                            (council_id, conversation_id)).fetchone()
    if not first:
        raise ValueError("The conversation has no messages yet.")
    go_back_talk(first[0])
    store.set_setting(f"council-draft-{council_id}", None)      # from scratch: nothing waits in the send box
    return {}


def fork_talk(talk_id: int, name: str) -> int:
    """A new path of the discussion from a message; the old path stays as it was."""
    row = _talk_row(talk_id)
    with connect() as con:
        path_id = con.execute("insert into paths (kind, item_id, name, from_id) values ('council', ?, ?, ?)",
                              (row["council_id"], name.strip() or "New path", talk_id)).lastrowid
        for t in con.execute("select * from talk where council_id = ? and path_id = ? and hidden = 0 and id <= ? order by id",
                             (row["council_id"], row["path_id"], talk_id)).fetchall():
            con.execute("insert into talk (council_id, conversation_id, round, agent_id, sender, as_agent, text, alone,"
                        " path_id, created_at, to_members) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (t["council_id"], t["conversation_id"], t["round"], t["agent_id"], t["sender"], t["as_agent"],
                         t["text"], t["alone"], path_id, t["created_at"], t["to_members"]))
        con.execute("update councils set path_id = ? where id = ?", (path_id, row["council_id"]))
    return path_id


def discussion_paths(council_id: int) -> list[dict]:
    with connect() as con:
        return [{"id": 0, "name": "Main"}] + [dict(r) for r in con.execute(
            "select id, name from paths where kind = 'council' and item_id = ? order by id", (council_id,))]


def switch_path(council_id: int, path_id: int) -> None:
    with connect() as con:
        con.execute("update councils set path_id = ? where id = ?", (path_id, council_id))


def named(task_id: int, name: str) -> int | None:
    """The council of that name in the task that has not started yet, if there is one."""
    with connect() as con:
        row = con.execute("select id from councils where task_id = ? and name = ? and state = 'Setup' order by id limit 1",
                          (task_id, name)).fetchone()
    return row[0] if row else None


def also_asked(council_id: int, question: str) -> None:
    """One more thing a council that has not started is asked."""
    with connect() as con:
        con.execute("update councils set question = question || ? where id = ?", ("\n\nAlso: " + question, council_id))


USUAL_TOOLS = ["Read", "Glob", "Grep", "WebSearch", "WebFetch"]      # a new member can read files and search the web


def tools_of(council: dict, seat: dict) -> tuple[list[str], str]:
    """What a member can do, and where that is set: on the member, the council or
    the project. The deeper level wins; with none set, the usual."""
    if seat.get("tools") is not None:
        return json.loads(seat["tools"]), "member"
    if council.get("member_tools") is not None:
        return json.loads(council["member_tools"]), "council"
    with connect() as con:
        row = con.execute("select member_tools from projects where id = ?", (council["project_id"],)).fetchone()
    if row and row[0] is not None:
        return json.loads(row[0]), "project"
    return list(USUAL_TOOLS), "usual"


def set_tools(level: str, level_id: int, keys: list[str] | None) -> None:
    """Set what members can do for a project, a council or one member; None leaves it to the level above."""
    from . import context
    value = json.dumps(context.tools_from(keys)) if keys is not None else None
    table, column = {"project": ("projects", "member_tools"), "council": ("councils", "member_tools"),
                     "member": ("agents", "tools")}[level]
    with connect() as con:
        con.execute(f"update {table} set {column} = ? where id = ?", (value, level_id))


def can_do(tools: list[str], votes: bool) -> list[str]:
    """A member's permissions, as it is told them."""
    can = ["speak", "vote" if votes else None, "ask the person",
           "read any file in the project folder" if "Read" in tools else None,
           "search and open web pages" if "WebSearch" in tools else None,
           "write and change files in the project folder" if "Write" in tools else None,
           "run commands in the project folder" if "Bash" in tools else None]
    cannot = [None if "Read" in tools else "open files other than the ones given to you",
              None if "Write" in tools else "write files", None if "Bash" in tools else "run anything",
              "tell another member what to say"]
    lines = ["What you can do: " + ", ".join(c for c in can if c) + "." + ("" if votes else " You do not vote."),
             "What you cannot do: " + ", ".join(c for c in cannot if c) + "."]
    if "Write" in tools or "Bash" in tools:
        lines.append("The person lets you carry out work here, so you may do what the discussion needs, and say what you did.")
    return lines


def set_profile(agent_id: int, name: str | None = None, role: str | None = None, background: str | None = None) -> None:
    """A member's name, role and background, each changed only when given."""
    given = {k: " ".join(v.split()) if k != "background" else v.strip()
             for k, v in (("name", name), ("role", role), ("background", background)) if v is not None and v.strip()}
    if not given:
        return
    with connect() as con:
        con.execute(f"update agents set {', '.join(k + ' = ?' for k in given)} where id = ?", (*given.values(), agent_id))
        council_id = con.execute("select council_id from agents where id = ?", (agent_id,)).fetchone()[0]
    changed(council_id)


def about_member(council: dict, seat: dict, fields: list[str], idea: str) -> str:
    """What Agora is told to write a member's name, role, background or instructions:
    the person's sentences, the council's question, shared prompt and files, the
    other members, the understanding and the handover."""
    from . import steps
    project = store.get_project(council["project_id"])
    others = [s for s in council["members"] if s["id"] != seat["id"]]
    paths = sorted({f["path"] for f in council["files"]})
    lines = ["Write: " + ", ".join(fields),
             f"The person says: {' '.join(idea.split()) or 'nothing more; use what is below.'}", "",
             f"The member now: {seat['name']}. Role: {seat['role'] or 'not said'}. Background: {seat.get('background') or 'not said'}.",
             f"Its instructions now: {seat.get('prompt') or 'the usual ones'}", "",
             f"The council's question: {question_of(council)}",
             f"Its shared prompt: {council.get('shared_prompt') or 'none'}",
             "The other members:", *([f"- {s['name']}: {s['role']}. {s.get('background') or ''}" for s in others] or ["- none"]), "",
             "The project, as understood:", steps.understanding(project)[:6000], ""]
    for text in _contents(council["project_id"], paths)[:8]:      # the council's files, the handover among them
        lines += [text[:6000], ""]
    return "\n".join(lines)
