"""The data file: one SQLite file.

Every change is committed before the function returns, so what a screen
shows as done is already saved.
"""

import sqlite3
import threading
from contextlib import contextmanager

from . import config

_lock = threading.Lock()

SCHEMA = """
create table if not exists projects (
    id integer primary key,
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
    id integer primary key,
    project_id integer not null references projects(id),
    number integer not null,
    name text not null,
    state text not null default 'Running',   -- Running, Confirmed
    run text not null default 'Running',     -- Running, Paused, Stopped
    confirmed_at text
);
create table if not exists tasks (
    id integer primary key,
    step_id integer not null references steps(id),
    position integer not null,
    name text not null,
    state text not null default 'Not started',  -- Not started, Running, Done
    run text not null default 'Running',        -- Running, Paused, Stopped
    added_by text not null default 'Agora'
);
create table if not exists agents (
    id integer primary key,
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
    id integer primary key,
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
    id integer primary key,
    project_id integer not null references projects(id),
    kind text not null,                  -- 'file' or 'link'
    name text not null,
    target text not null,                -- the file's path in the project folder, or the link
    added_at text not null default (datetime('now'))
);
create table if not exists councils (
    id integer primary key,
    task_id integer not null references tasks(id),
    name text not null,
    comparison text,                     -- JSON: points the members share and differ on
    created_at text not null default (datetime('now'))
);
create table if not exists requests (
    id integer primary key,
    agent_id integer not null references agents(id),   -- the agent that asks
    message_id integer not null references messages(id),
    kind text not null default 'add agent',
    job text not null,
    reason text not null,
    name text, role text, background text, model text, effort text,
    state text not null default 'Waiting',             -- Waiting, Approved, Declined
    council_id integer references councils(id)
);
create table if not exists saved (
    key text primary key,                -- e.g. 'models'
    value text not null,                 -- JSON
    saved_at text not null default (datetime('now'))
);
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
]


@contextmanager
def connect():
    """One short connection per piece of work, committed on the way out."""
    with _lock:
        con = sqlite3.connect(config.database_file())
        con.row_factory = sqlite3.Row
        con.execute("pragma foreign_keys = on")
        try:
            yield con
            con.commit()
        finally:
            con.close()


def setup() -> None:
    with connect() as con:
        con.executescript(SCHEMA)
        for table, column, kind in ADDED_COLUMNS:
            have = {row["name"] for row in con.execute(f"pragma table_info({table})")}
            if column not in have:
                con.execute(f"alter table {table} add column {column} {kind}")
