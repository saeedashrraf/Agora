"""New since: a line where the messages I have not seen start, and a link at the top that jumps to it."""

from fastapi import APIRouter, Request

from . import seen
from .web import templates

router = APIRouter()


def seen_since(request: Request, kind: str, item_id: int, rows: list) -> int | None:
    """Called by the page as it is drawn. A fresh look is a plain GET of the page; a live update
    asks for a part of it. Asked twice in one request, it answers the same."""
    key = f"seen_{kind}_{item_id}"
    if not hasattr(request.state, key):
        opened = request.method == "GET" and not request.query_params.get("part")
        newest = max((r["id"] for r in rows), default=0)
        setattr(request.state, key, seen.since(kind, item_id, newest, opened))
    return getattr(request.state, key)


def fresh(rows: list, mark: int | None) -> list:
    """The messages after the mark that I did not write myself."""
    if mark is None:
        return []
    return [r for r in rows if r["id"] > mark and r["sender"] not in ("owner", "agora")]


templates.env.globals["seen_since"] = seen_since
templates.env.globals["fresh_of"] = fresh
