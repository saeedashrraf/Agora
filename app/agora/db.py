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
