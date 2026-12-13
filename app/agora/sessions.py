"""A session per agent: the model continues the conversation it already has, and
Agora sends only what is new.

Agora's record stays the truth. A session is used only while it still matches
that record: the same instructions and model, the same messages up to the last
one sent, the same run of the round, and a last call that finished. Otherwise
it is dropped and a fresh one starts from the record.
"""
import hashlib
import json

from .db import connect

OFF: dict[str, str] = {}        # providers whose sessions failed since Agora started, with why: not tried again until a restart
KEEP = ("member", "moderator", "work", "understand", "herald")     # the agents that keep a session; the others start fresh each time


def _mark(system: str, model: str, messages: list[dict]) -> str:
    text = json.dumps([system, model, [[m["sender"], m["text"]] for m in messages]])
    return hashlib.sha256(text.encode()).hexdigest()


def plan(agent_id: int, conversation_id: int, provider: str, system: str, model: str,
         messages: list[dict], epoch: int = 0, need_new: bool = True) -> tuple[str | None, list[dict]]:
    """The session to continue and the messages it has not seen; or (None, all
    of them) when a fresh session must start. The agent's own earlier words are
    left out of the new ones: its session already holds them."""
    with connect() as con:
        row = con.execute("select * from sessions where agent_id = ? and conversation_id = ?",
                          (agent_id, conversation_id)).fetchone()
        ok = row and not row["busy"] and row["provider"] == provider and row["epoch"] == epoch and \
            row["sent"] <= len(messages) and row["mark"] == _mark(system, model, messages[:row["sent"]])
        new = [m for m in messages[row["sent"]:] if m["sender"] != "agent"] if ok else []
        if not ok or (need_new and not new):
            con.execute("delete from sessions where agent_id = ? and conversation_id = ?", (agent_id, conversation_id))
            return None, messages
        con.execute("update sessions set busy = 1 where id = ?", (row["id"],))      # until the call comes back
        return row["session"], new


def keep(agent_id: int, conversation_id: int, provider: str, session: str | None, system: str, model: str,
         messages: list[dict], sent: int, epoch: int = 0) -> None:
    """Remember the session after a call that finished: it has seen the first `sent` messages."""
    with connect() as con:
        con.execute("delete from sessions where agent_id = ? and conversation_id = ?", (agent_id, conversation_id))
        if session:
            con.execute("insert into sessions (agent_id, conversation_id, provider, session, sent, mark, epoch)"
                        " values (?, ?, ?, ?, ?, ?, ?)",
                        (agent_id, conversation_id, provider, session, sent, _mark(system, model, messages[:sent]), epoch))


def drop(agent_id: int, conversation_id: int | None = None) -> None:
    with connect() as con:
        con.execute("delete from sessions where agent_id = ?" + (" and conversation_id = ?" if conversation_id is not None else ""),
                    (agent_id, conversation_id) if conversation_id is not None else (agent_id,))


def of(agent_id: int) -> list[dict]:
    with connect() as con:
        return [dict(r) for r in con.execute("select * from sessions where agent_id = ?", (agent_id,))]
