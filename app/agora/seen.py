"""New since: where the messages I have not seen start, in an agent's conversation or a council's discussion.

Each time I open the page, what was newest when I last opened it is kept as the mark for this visit,
so the line stays put while the page updates live. Messages that arrive while I watch are counted as seen.
"""

from .db import connect

TABLE = """create table if not exists seen (
    kind text not null,                  -- agent or council
    item_id integer not null,
    last_id integer not null default 0,  -- the newest message I have seen
    mark_id integer,                     -- for this visit: messages after it are new; null on a first visit
    primary key (kind, item_id))"""


def since(kind: str, item_id: int, newest: int, opened: bool) -> int | None:
    """The id after which messages are new to me on this visit. `opened` is a fresh look at the page;
    otherwise the page is only updating while I watch it."""
    with connect() as con:
        con.execute(TABLE)
        row = con.execute("select last_id, mark_id from seen where kind = ? and item_id = ?", (kind, item_id)).fetchone()
        if opened:
            mark = row["last_id"] if row else None
            con.execute("insert into seen (kind, item_id, last_id, mark_id) values (?, ?, ?, ?) on conflict (kind, item_id)"
                        " do update set last_id = excluded.last_id, mark_id = excluded.mark_id", (kind, item_id, newest, mark))
            return mark
        if row is None:
            return None
        if newest > row["last_id"]:
            con.execute("update seen set last_id = ? where kind = ? and item_id = ?", (newest, kind, item_id))
        return row["mark_id"]
