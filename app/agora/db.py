"""The data file: one SQLite file.

Every change is committed before the function returns, so what a screen
shows as done is already saved.
"""

import sqlite3
import threading
from contextlib import contextmanager

from . import config

_lock = threading.RLock()
_local = threading.local()

# Tables whose rows can move to Deleted and come back with the same ids. None of
# them gives an id out twice, so what comes back never lands on something newer,
# and a lasting record (a call, a question) never points at the wrong item.
KEPT_IDS = ("projects", "steps", "tasks", "councils", "agents", "subtasks", "messages", "requests",
            "conversations", "talk", "council_files", "paths", "visuals", "material", "files", "snapshots")

SCHEMA = """
create table if not exists projects (
    id integer primary key autoincrement,
    name text not null,
    idea text not null,
    model text not null,               -- the exact version, e.g. claude-opus-5-5
    effort text,                       -- null: the model's own default
    limit_amount real not null,
    limit_unit text not null,          -- 'money' or 'tokens'
    state text not null default 'Running',
    folder text not null,
    owner text not null,
    spent_money real not null default 0,
    spent_tokens integer not null default 0,
    created_at text not null default (datetime('now')),
    worked_at text not null default (datetime('now'))
);
create table if not exists steps (
    id integer primary key autoincrement,
    project_id integer not null references projects(id),
    number integer not null,
    name text not null,
    state text not null default 'Running',   -- Running, Confirmed
    run text not null default 'Running',     -- Running, Paused, Stopped
    confirmed_at text
);
create table if not exists tasks (
    id integer primary key autoincrement,
    step_id integer not null references steps(id),
    position integer not null,
    name text not null,
    state text not null default 'Not started',  -- Not started, Running, Done
    run text not null default 'Running',        -- Running, Paused, Stopped
    added_by text not null default 'Agora'
);
create table if not exists agents (
    id integer primary key autoincrement,
    task_id integer not null references tasks(id),
    name text not null,
    role text not null,
    model text not null,
    effort text,
    state text not null default 'Thinking',  -- Thinking, Asks you, Idle, Failed, Done
    run text not null default 'Running',     -- Running, Paused, Stopped
    failure text,
    draft text,                              -- what the send box holds after a Stop
    spent_money real not null default 0,
    spent_tokens integer not null default 0
);
create table if not exists messages (
    id integer primary key autoincrement,
    agent_id integer not null references agents(id),
    sender text not null,                -- 'agent' or 'owner'
    text text not null,                  -- exactly what was sent or returned
    created_at text not null default (datetime('now'))
);
create table if not exists prices (
    model_id text primary key,           -- the exact version, e.g. claude-opus-5-5
    name text not null,
    input_per_m real not null,           -- dollars per million tokens in
    output_per_m real not null,          -- dollars per million tokens out
    edited integer not null default 0    -- 1 once the owner changed it; a refresh then leaves it
);
create table if not exists material (
    id integer primary key autoincrement,
    project_id integer not null references projects(id),
    kind text not null,                  -- 'file' or 'link'
    name text not null,
    target text not null,                -- the file's path in the project folder, or the link
    added_at text not null default (datetime('now'))
);
create table if not exists councils (
    id integer primary key autoincrement,
    task_id integer not null references tasks(id),
    name text not null,
    comparison text,                     -- JSON: points the members share and differ on
    created_at text not null default (datetime('now'))
);
create table if not exists requests (
    id integer primary key autoincrement,
    agent_id integer not null references agents(id),   -- the agent that asks
    message_id integer not null references messages(id),
    kind text not null default 'add agent',
    job text not null,
    reason text not null,
    name text, role text, background text, model text, effort text,
    state text not null default 'Waiting',             -- Waiting, Approved, Declined
    council_id integer references councils(id)
);
create table if not exists subtasks (
    id integer primary key autoincrement,
    task_id integer not null references tasks(id),
    position integer not null,
    name text not null,
    success text not null default '',    -- what success means for it
    checks text not null default '[]',   -- JSON: its success checks
    requirements text not null default '[]',  -- JSON: [{text, met}]
    agent_id integer,                    -- who works on it: an agent ...
    council_id integer,                  -- ... or a council
    state text not null default 'Not started',  -- Not started, Saying back, Working, Finished, Accepted, Rejected
    report text,                         -- JSON: the worker's evidence
    verdict text,                        -- JSON: the second agent's check
    checker_id integer,
    reason text                          -- why the owner rejected it
);
create table if not exists files (
    id integer primary key autoincrement,
    project_id integer not null references projects(id),
    path text not null,
    action text not null,                -- made, changed, deleted
    who text not null,                   -- an agent's name or the owner
    agent_id integer,
    message_id integer,                  -- the discussion it came from
    at text not null default (datetime('now'))
);
create table if not exists conversations (
    id integer primary key autoincrement,
    council_id integer not null references councils(id),
    name text not null,
    members text not null default '[]'   -- JSON: agent ids; the canvas lines come from these
);
create table if not exists talk (
    id integer primary key autoincrement,
    council_id integer not null references councils(id),
    conversation_id integer not null,
    round integer not null default 0,
    agent_id integer,                    -- the speaker; null for the owner
    sender text not null,                -- agent, owner, moderator
    as_agent integer,                    -- the owner writing as this member
    text text not null,                  -- exactly as the model returned it
    alone integer not null default 0,    -- a first turn, written without seeing the others
    path_id integer not null default 0,
    hidden integer not null default 0,
    created_at text not null default (datetime('now'))
);
create table if not exists council_files (
    id integer primary key autoincrement,
    council_id integer not null references councils(id),
    path text not null,
    members text not null default '[]'   -- JSON: agent ids it is given to
);
create table if not exists setups (
    id integer primary key,
    name text not null,
    project_id integer,
    data text not null,                  -- JSON: seats, way, shared prompt, conversations
    saved_at text not null default (datetime('now'))
);
create table if not exists trash (
    id integer primary key,
    kind text not null,                  -- project, step, task, council, agent, file, messages
    item_id integer,
    project_id integer,
    label text not null,
    place text not null,                 -- where it was
    also text not null default '',       -- what restoring it also restores
    data text not null,                  -- JSON: the rows, as they were
    deleted_at text not null default (datetime('now'))
);
create table if not exists snapshots (
    id integer primary key autoincrement,
    kind text not null,                  -- step or task
    item_id integer not null,
    project_id integer not null,
    label text not null,                 -- e.g. "Start of step 2", "End of task Build it"
    data text not null,                  -- JSON: the rows then
    git_commit text,
    at text not null default (datetime('now'))
);
create table if not exists paths (
    id integer primary key autoincrement,
    kind text not null,                  -- agent or council
    item_id integer not null,
    name text not null,
    from_id integer,                     -- the message it forked from
    created_at text not null default (datetime('now'))
);
create table if not exists visuals (
    id integer primary key autoincrement,
    level text not null,
    level_id integer not null,
    title text not null,
    source text not null,                -- understanding, agora, you
    reason text not null default '',
    diagram text not null,               -- Mermaid
    made_at text not null default (datetime('now'))
);
create table if not exists devices (
    token text primary key,
    name text not null,
    added_at text not null default (datetime('now'))
);
create table if not exists keys (
    provider text primary key,
    secret blob not null,                -- encrypted; never shown again in full
    last4 text not null,
    added_at text not null default (datetime('now'))
);
create table if not exists calls (        -- one call to a model: what it read, wrote and cost, kept for good
    id integer primary key,
    agent_id integer not null,
    project_id integer,
    conversation_id integer not null default 0,
    message_id integer,                  -- the agent's message this call led to
    talk_id integer,                     -- or its turn in a council
    model text,
    session text not null default '',    -- continued, fresh, or '' when no session was used
    sent integer not null default 0,     -- how many messages the call carried
    tokens_in integer not null default 0, cache_write integer not null default 0,
    cache_read integer not null default 0, tokens_out integer not null default 0,
    money_in real not null default 0, money_write real not null default 0,
    money_read real not null default 0, money_out real not null default 0,
    at text not null default (datetime('now'))
);
create table if not exists sessions (     -- the provider's own session of an agent, continued while it matches the record
    id integer primary key,
    agent_id integer not null,
    conversation_id integer not null default 0,   -- a council's conversation; 0 for an agent's own
    provider text not null,
    session text not null,               -- the provider's id to continue from
    sent integer not null,               -- how many of the record's messages it has seen
    mark text not null,                  -- of the instructions, the model and those messages: any change starts a fresh session
    epoch integer not null default 0,    -- the run of the round it was last used in
    busy integer not null default 0      -- a call is under way, or was cut off: not continued
);
create table if not exists drafts (       -- a member's turn of a round, written but not yet posted
    id integer primary key,
    council_id integer not null,
    round integer not null,
    agent_id integer not null,
    conversation_id integer not null,
    text text not null,                  -- exactly as the model returned it
    tokens text
);
create table if not exists questions (    -- every question a member asked the owner; kept for good,
    id integer primary key,              -- also when its council, member or project is deleted
    council_id integer, agent_id integer, conversation_id integer, project_id integer,
    project text, council text, about text, member text, role text,
    round integer, path_id integer not null default 0,
    turn_prompt text,                    -- what the member was told when it asked
    reply text,                          -- the member's whole answer, as returned
    question text not null, options text not null default '[]',
    answer text, mark text, why text,    -- mark: necessary or unnecessary, with the owner's reason
    asked_at text not null default (datetime('now')), answered_at text
);
create table if not exists ways (         -- the owner's own ways of discussing, for all projects
    id integer primary key,
    name text not null,
    data text not null                   -- JSON: the table of rounds
);
create table if not exists foundation (   -- the project foundation, one row for each part that is written
    project_id integer not null,
    part text not null,                   -- references, language, style, blocks
    text text not null default ''
);

create table if not exists foundation_changes (   -- a change to the foundation an agent proposed; it waits for the owner
    id integer primary key autoincrement,
    project_id integer not null,
    agent_id integer,
    by text not null,
    part text not null,
    text text not null,
    reason text,
    state text not null default 'Waiting',   -- Waiting, Approved, Declined
    made_at text not null default (datetime('now'))
);

create table if not exists assistant_messages (   -- the Assistant's one conversation
    id integer primary key autoincrement,
    sender text not null,                 -- owner, agent
    text text not null,
    page text,                            -- the page that was open when the owner asked
    thinking text,
    steps text,                           -- JSON: what it did inside the turn
    money real not null default 0,
    commit_sha text,                      -- the commit of its change to Agora's files, if it made one
    files text,                           -- JSON: the files that commit changed
    undone integer not null default 0,
    pushed integer not null default 0,
    created_at text not null default (datetime('now'))
);

create table if not exists handovers (    -- what the Herald hands on to a step, a task or a subtask, kept on that item
    id integer primary key autoincrement,
    project_id integer not null,
    level text not null,                  -- step, task, subtask
    level_id integer not null,
    name text not null,                   -- the item's name when the handover was asked for
    state text not null default 'Queued', -- Queued, Writing, Asks you, Draft, Approved, Failed
    brief text,
    files text,                           -- JSON list of result files it names
    question text,                        -- what the Herald asks the owner
    options text,                         -- JSON list: the earlier work it offers to choose from
    chosen text,                          -- JSON list: what the owner chose
    note text,                            -- what the owner said with Ask again
    thinking text,
    made_at text not null default (datetime('now')),
    approved_at text
);

create table if not exists saved (
    key text primary key,                -- e.g. 'models'
    value text not null,                 -- JSON
    saved_at text not null default (datetime('now'))
);
"""

INDEXES = """
create index if not exists i_tasks_step on tasks(step_id);
create index if not exists i_agents_task on agents(task_id);
create index if not exists i_messages_agent on messages(agent_id);
create index if not exists i_subtasks_task on subtasks(task_id);
create index if not exists i_talk_council on talk(council_id);
create index if not exists i_files_project on files(project_id);
"""

# Columns added after the first slice, for data files made before them.
ADDED_COLUMNS = [
    ("projects", "effort", "text"),
    ("agents", "effort", "text"),
    ("steps", "run", "text not null default 'Running'"),
    ("tasks", "run", "text not null default 'Running'"),
    ("agents", "run", "text not null default 'Running'"),
    ("agents", "draft", "text"),
    ("agents", "spent_money", "real not null default 0"),
    ("agents", "spent_tokens", "integer not null default 0"),
    # slice 2: limits and settings on every level, and why a level was paused
    ("projects", "paused_reason", "text"),
    ("steps", "limit_amount", "real"), ("steps", "limit_unit", "text"),
    ("steps", "model", "text"), ("steps", "effort", "text"), ("steps", "paused_reason", "text"),
    ("tasks", "limit_amount", "real"), ("tasks", "limit_unit", "text"),
    ("tasks", "model", "text"), ("tasks", "effort", "text"), ("tasks", "paused_reason", "text"),
    ("agents", "limit_amount", "real"), ("agents", "limit_unit", "text"), ("agents", "paused_reason", "text"),
    # slice 3: a council in a task, an agent's background, what a message looked up
    ("agents", "council_id", "integer"),
    ("agents", "background", "text"),
    ("messages", "kind", "text"),          # owner: reply, comment, expand; agent: say, expand
    ("messages", "looked_up", "text"),     # JSON list of what the agent read or searched
    # prices fetched from the provider's published list, cache prices included
    ("prices", "cache_write_per_m", "real"),
    ("prices", "cache_read_per_m", "real"),
    # slice 4: the plan, success, finishing a step, the next step's options
    ("steps", "goal", "text"),                 # the step's known end
    ("steps", "success", "text"),              # JSON list: what success means, agreed
    ("steps", "plan", "text"),                 # JSON: the agreed plan
    ("steps", "proposed", "text"),             # JSON: a plan or change that waits for the owner
    ("steps", "options", "text"),              # JSON: options for the next step
    ("steps", "finished_at", "text"),
    ("steps", "not_yet", "integer not null default 0"),   # the owner answered Not yet
    ("tasks", "kind", "text not null default 'work'"),   # understand, plan, work, join, whole, choose
    ("tasks", "goal", "text"),                 # its measurable end
    ("tasks", "ways", "text"),                 # join: JSON ways suggested; whole: JSON results
    ("tasks", "agreed", "text"),               # join: the way agreed; whole: the owner's answer
    ("tasks", "finished_at", "text"),
    # slice 5: an agent's mode, its own prompt, what it is given, the subtask it works on
    ("agents", "mode", "text not null default 'understand'"),
    ("agents", "prompt", "text"),
    ("agents", "given", "text"),               # JSON: files and links it is given
    ("agents", "subtask_id", "integer"),
    ("agents", "path_id", "integer not null default 0"),
    ("agents", "why", "text"),                 # why it sits in its council
    ("agents", "votes", "integer not null default 1"),
    # slice 8: councils
    ("councils", "question", "text"),
    ("councils", "way", "text"),
    ("councils", "why_way", "text"),
    ("councils", "shared_prompt", "text"),
    ("councils", "links", "text"),
    ("councils", "state", "text not null default 'Setup'"),   # Setup, Running, Ended
    ("councils", "run", "text not null default 'Running'"),
    ("councils", "round", "integer not null default 0"),
    ("councils", "outcome", "text"),           # JSON points
    ("councils", "moderator_id", "integer"),
    ("councils", "path_id", "integer not null default 0"),
    ("councils", "ended_at", "text"),
    ("councils", "way_definition", "text"),      # the owner's or Agora's own wording; null = the way's usual meaning
    ("councils", "recommended_way", "text"),
    ("councils", "limit_amount", "real"), ("councils", "limit_unit", "text"),
    ("councils", "model", "text"), ("councils", "effort", "text"), ("councils", "paused_reason", "text"),
    ("requests", "question", "text"),
    # slice 10: paths and versions
    ("messages", "path_id", "integer not null default 0"),
    ("messages", "hidden", "integer not null default 0"),
    ("messages", "edited_from", "integer"),
    ("projects", "path_of", "integer"),        # a forked path of this project
    ("projects", "path_name", "text"),
    ("projects", "remote", "text"),
    # the round loop Agora runs for every council
    ("councils", "turns", "text"),             # JSON: [member, conversation] pairs taking part in the round
    ("councils", "epoch", "integer not null default 0"),   # grows when the setup changes mid-round
    ("councils", "moderator_after", "integer"),            # the member after whom the moderator speaks
    ("councils", "confirmed", "integer not null default 0"),
    ("councils", "force", "integer not null default 0"),
    ("councils", "resting", "integer not null default 0"),
    ("councils", "way_table", "text"),
    # a conversation is its own discussion: its own rounds and its own result
    ("conversations", "round", "integer not null default 0"),
    ("conversations", "turns", "text"),                # JSON: the members writing in its round
    ("conversations", "epoch", "integer not null default 0"),   # grows when its round is started again
    ("conversations", "force", "integer not null default 0"),   # the owner asked for a round with everyone
    ("conversations", "resting", "integer not null default 0"), # no member has more to add: it waits for the owner
    ("conversations", "ended", "integer not null default 0"),
    ("conversations", "outcome", "text"),              # JSON: its own result, once it ended
    ("talk", "whole", "integer not null default 0"),           # 1: the summarizer's summary of the whole conversation
    ("councils", "shared_draft", "text"),                       # a shared prompt Agora wrote, not saved yet
    ("conversations", "moderator_off", "integer not null default 0"),   # 1: the moderator does not speak in this conversation
    ("conversations", "moderator_after", "integer"),   # the member after whom the moderator speaks in this conversation
    ("council_files", "conversation_id", "integer"),   # the conversation a file is given in         # JSON: the way's table as changed for this council; null = the library's # no member has more to add: it waits for the owner   # the owner asked for a round with everyone
    ("agents", "seat_order", "integer not null default 0"),
    ("talk", "to_members", "text"),            # JSON: the members an owner's message is for; null = all
    # slice 13: which provider a stored price or model belongs to
    ("prices", "provider", "text"),
    # an agent's turn: its thinking, what it did inside the turn, and where its memory stood after it
    ("messages", "thinking", "text"),          # the model's thinking, as the provider shows it
    ("messages", "steps", "text"),             # JSON list: each tool it used, what it gave, and what came back
    ("messages", "session", "text"),           # the provider's session after this turn
    ("messages", "point", "text"),             # the last entry of this turn in that session: memory goes back to here
    # the owner's edit of an agent's full prompt
    ("agents", "tools", "text"),               # JSON: the permissions the owner set; null = the usual ones
    ("agents", "context", "text"),             # the messages as the owner edited them; null = as they happened
    ("agents", "context_upto", "integer"),     # the last message that edit covers
    ("messages", "handover_id", "integer"),    # the handover a message of the Herald's belongs to
    # the plan's order and who works on a task
    ("tasks", "after", "text"),                # JSON list: the tasks this one comes after; it starts when each is confirmed
    ("tasks", "by", "text"),                   # agents, or council: a council works on the task and decides
    ("tasks", "planned", "text"),              # JSON: the task as the plan has it, kept until the task starts
    ("subtasks", "after", "text"),             # JSON list: the subtasks of its task this one comes after
    ("subtasks", "by", "text"),                # agent or council
    ("subtasks", "who", "text"),               # the job title of its agent, or its council's name
    ("subtasks", "planned", "text"),           # JSON: the subtask as the plan has it, kept until it starts
    # what council members can do, set for a project or a council; a member's own is agents.tools
    ("projects", "member_tools", "text"),      # JSON list of tools; null = the usual: read files and search the web
    ("councils", "member_tools", "text"),      # JSON list of tools; null = as the project
    ("projects", "foundation_state", "text"),  # Draft, Confirmed; null = not drafted
    ("calls", "thinking", "text"),             # the model's thinking in this call, shown under a member's turn
]


@contextmanager
def connect():
    """One short connection per piece of work, committed on the way out.
    A connection opened inside another on the same thread shares it."""
    if getattr(_local, "con", None) is not None:
        yield _local.con
        return
    with _lock:
        con = sqlite3.connect(config.database_file())
        con.row_factory = sqlite3.Row
        con.execute("pragma foreign_keys = on")
        _local.con = con
        try:
            yield con
            con.commit()
        finally:
            _local.con = None
            con.close()


def _per_conversation(con) -> None:
    """Once: each conversation takes the council's speaking order and moderator
    place, and each file is given in every conversation its members are in."""
    import json
    for c in con.execute("select v.id, v.members, k.moderator_after from conversations v join councils k on k.id = v.council_id").fetchall():
        rank = {r["id"]: (r["seat_order"], r["id"]) for r in con.execute(
            "select id, seat_order from agents where id in (%s)" % ",".join("?" * len(json.loads(c["members"]))), json.loads(c["members"]))}
        ordered = sorted(json.loads(c["members"]), key=lambda m: rank.get(m, (0, m)))
        con.execute("update conversations set members = ?, moderator_after = ? where id = ?", (json.dumps(ordered), c["moderator_after"], c["id"]))
    for f in con.execute("select * from council_files where conversation_id is null").fetchall():
        given, placed = set(json.loads(f["members"])), False
        for c in con.execute("select id, members from conversations where council_id = ?", (f["council_id"],)).fetchall():
            here = [m for m in json.loads(c["members"]) if m in given]
            if here:
                con.execute("insert into council_files (council_id, path, members, conversation_id) values (?, ?, ?, ?)",
                            (f["council_id"], f["path"], json.dumps(here), c["id"]))
                placed = True
        if placed:
            con.execute("delete from council_files where id = ?", (f["id"],))


def setup() -> None:
    with connect() as con:
        con.executescript(SCHEMA)
        own_rounds = "round" not in {r["name"] for r in con.execute("pragma table_info(conversations)")}
        per_conversation = "moderator_after" not in {r["name"] for r in con.execute("pragma table_info(conversations)")}
        for table, column, kind in ADDED_COLUMNS:
            have = {row["name"] for row in con.execute(f"pragma table_info({table})")}
            if column not in have:
                con.execute(f"alter table {table} add column {column} {kind}")
        if "kind" in {row["name"] for row in con.execute("pragma table_info(tasks)")}:
            con.execute("update tasks set kind = 'understand' where kind = 'work' and name in"
                        " ('Read the material', 'Say the idea back') and step_id in (select id from steps where number = 1)")
        from .ways import OLD_NAMES                 # ways were renamed: old councils keep working under the new names
        for old, new in OLD_NAMES.items():
            con.execute("update councils set way = ? where way = ?", (new, old))
            con.execute("update councils set recommended_way = ? where recommended_way = ?", (new, old))
        if own_rounds:                              # once: each conversation takes the council's round as its own
            import json
            for k in con.execute("select id, round, turns, force, resting, state from councils").fetchall():
                for v in con.execute("select id from conversations where council_id = ?", (k["id"],)).fetchall():
                    mine = [t for t in json.loads(k["turns"] or "[]") if t[1] == v["id"]]
                    con.execute("update conversations set round = ?, turns = ?, force = ?, resting = ?, ended = ? where id = ?",
                                (k["round"], json.dumps(mine), k["force"], k["resting"], int(k["state"] == "Ended"), v["id"]))
        if per_conversation:                        # order, moderator's place and files became per conversation
            _per_conversation(con)
        from .councils import short                 # councils named by cutting a long question mid-word get a clean title
        for row in con.execute("select id, question from councils where length(question) > 50"
                               " and name = 'Council: ' || substr(question, 1, 50)").fetchall():
            con.execute("update councils set name = ? where id = ?", ("Council: " + short(row["question"])[0], row["id"]))
        for statement in INDEXES.strip().splitlines():
            try:
                con.execute(statement)
            except sqlite3.OperationalError:
                pass   # a table from before that lacks the column; the screens still work
    _keep_ids_apart()


def _keep_ids_apart() -> None:
    """Once, for a data file made before ids were kept apart: each table in
    KEPT_IDS is built again so that it never gives a deleted row's id to a new
    row. Every row keeps its id and its content. A copy of the file is made
    first, next to it. Nothing is changed unless all of it worked."""
    import re
    import shutil
    file = str(config.database_file())
    con = sqlite3.connect(file, isolation_level=None)
    con.row_factory = sqlite3.Row
    try:
        again = lambda sql: re.sub(r"(?i)\bid\s+integer\s+primary\s+key\b", "id integer primary key autoincrement", sql, count=1)
        old = [(r["name"], r["sql"]) for r in con.execute("select name, sql from sqlite_master where type = 'table'")
               if r["name"] in KEPT_IDS and "autoincrement" not in r["sql"].lower() and again(r["sql"]) != r["sql"]]
        if not old:
            return
        if any(con.execute(f"select 1 from {name} limit 1").fetchone() for name, _ in old):
            shutil.copy2(file, file + ".before-ids")
        con.execute("pragma foreign_keys = off")
        broken = {tuple(r) for r in con.execute("pragma foreign_key_check")}
        con.execute("begin immediate")
        try:
            for name, sql in old:
                made = re.sub(r"(?i)^\s*create\s+table\s+(if\s+not\s+exists\s+)?[\"`\[]?%s[\"`\]]?" % name,
                              f"create table ids_{name}", again(sql), count=1)
                indexes = [r["sql"] for r in con.execute(
                    "select sql from sqlite_master where type = 'index' and tbl_name = ? and sql is not null", (name,))]
                con.execute(made)
                con.execute(f"insert into ids_{name} select * from {name}")
                con.execute(f"drop table {name}")
                con.execute(f"alter table ids_{name} rename to {name}")
                for index in indexes:
                    con.execute(index)
            if {tuple(r) for r in con.execute("pragma foreign_key_check")} - broken:
                raise sqlite3.IntegrityError("A link between two tables was lost while the tables were built again.")
            _lift_sequences(con)
            con.execute("commit")
        except Exception:
            con.execute("rollback")
            raise
    finally:
        con.close()


def _lift_sequences(con) -> None:
    """A new row's id stands above every id still in Deleted, and above every
    id a lasting record (a call, a question) still names."""
    import json
    floor = dict.fromkeys(KEPT_IDS, 0)
    ids = lambda rows: [r["id"] for r in rows if isinstance(r, dict) and isinstance(r.get("id"), int)]
    for row in con.execute("select data from trash"):
        try:
            data = json.loads(row["data"] or "{}")
        except ValueError:
            continue
        if "conversation" in data:                  # a deleted conversation: its own row, and its files
            data = {"conversations": [data["conversation"]], "council_files": data.get("files", [])}
        for table, rows in data.items():
            if table in floor and isinstance(rows, list):
                floor[table] = max([floor[table]] + ids(rows))
    named = (("calls", "agent_id", "agents"), ("calls", "message_id", "messages"), ("calls", "talk_id", "talk"),
             ("calls", "conversation_id", "conversations"), ("calls", "project_id", "projects"),
             ("questions", "council_id", "councils"), ("questions", "agent_id", "agents"),
             ("questions", "conversation_id", "conversations"), ("questions", "project_id", "projects"))
    for record, column, table in named:
        floor[table] = max(floor[table], con.execute(f"select max({column}) from {record}").fetchone()[0] or 0)
    for table, least in floor.items():
        have = con.execute("select seq from sqlite_sequence where name = ?", (table,)).fetchone()
        if have is None and least:
            con.execute("insert into sqlite_sequence (name, seq) values (?, ?)", (table, least))
        elif have is not None and have[0] < least:
            con.execute("update sqlite_sequence set seq = ? where name = ?", (least, table))
