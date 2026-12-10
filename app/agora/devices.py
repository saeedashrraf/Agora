"""The code a new device types once before it can open Agora (slice 12).

The check runs on every request, where the data is kept, so hiding a link is
never the only protection. This computer itself needs no code."""

import secrets

from . import store
from .db import connect

COOKIE = "agora-device"
LOCAL = {"127.0.0.1", "::1", "localhost", "testclient"}


def code() -> str:
    found = store.setting("device-code", None)
    return found or new_code()


def new_code() -> str:
    made = f"{secrets.randbelow(10 ** 6):06d}"
    store.set_setting("device-code", made)
    return made


def pair(typed: str, name: str) -> str | None:
    """A device typed the code: it is remembered, and the code changes so it works once."""
    if not secrets.compare_digest(typed.strip(), code()):
        return None
    token = secrets.token_urlsafe(32)
    with connect() as con:
        con.execute("insert into devices (token, name) values (?, ?)", (token, name.strip() or "A device"))
    new_code()
    return token


def known(token: str | None) -> bool:
    if not token:
        return False
    with connect() as con:
        return con.execute("select 1 from devices where token = ?", (token,)).fetchone() is not None


def listed() -> list[dict]:
    with connect() as con:
        return [{"token": r["token"], "name": r["name"], "added_at": r["added_at"]}
                for r in con.execute("select * from devices order by added_at")]


def forget(token: str) -> None:
    with connect() as con:
        con.execute("delete from devices where token = ?", (token,))


def allowed(host: str | None, token: str | None) -> bool:
    return (host or "") in LOCAL or known(token)
