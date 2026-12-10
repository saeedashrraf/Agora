"""Provider keys, kept encrypted in Agora's data (slice 13).

A key is never shown again in full, never written to a file, a log or the
repo, and never sent to an agent. The encryption key itself is a separate
file in Agora's folder, readable only by its owner."""

import os

from cryptography.fernet import Fernet, InvalidToken

from . import config
from .db import connect

PROVIDERS = {"openai": "OpenAI", "gemini": "Gemini"}


def _box() -> Fernet:
    path = config.home() / "secret.key"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(Fernet.generate_key())
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    return Fernet(path.read_bytes())


def save(provider: str, key: str) -> None:
    with connect() as con:
        con.execute("insert into keys (provider, secret, last4) values (?, ?, ?) on conflict(provider) do update set"
                    " secret = excluded.secret, last4 = excluded.last4, added_at = datetime('now')",
                    (provider, _box().encrypt(key.encode()), key[-4:]))


def get(provider: str) -> str | None:
    with connect() as con:
        row = con.execute("select secret from keys where provider = ?", (provider,)).fetchone()
    if not row:
        return None
    try:
        return _box().decrypt(row[0]).decode()
    except InvalidToken:
        return None


def remove(provider: str) -> None:
    with connect() as con:
        con.execute("delete from keys where provider = ?", (provider,))


def status() -> list[dict]:
    with connect() as con:
        have = {r["provider"]: dict(r) for r in con.execute("select provider, last4, added_at from keys")}
    out = [{"id": "claude", "name": "Claude", "connected": True, "how": "Your Claude plan, through Claude Code. No key."}]
    for pid, name in PROVIDERS.items():
        row = have.get(pid)
        out.append({"id": pid, "name": name, "connected": bool(row),
                    "how": f"Key ending in {row['last4']}, added {row['added_at']}" if row else "Not connected"})
    return out
