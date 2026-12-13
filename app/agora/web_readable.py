"""Readable replies: the filters that draw a message's titles, lists, tables, code, emphasis and links (see md.py)."""

from fastapi import APIRouter

from . import md
from .web import templates

templates.env.filters["md"] = md.render
# A vote is shown under its turn, so its VOTE line is left out of the drawn text; the plain text keeps it.
templates.env.filters["novote"] = lambda text: "\n".join(l for l in str(text or "").split("\n") if not l.startswith("VOTE:")).strip()
templates.env.filters["mdi"] = md.line        # one line of a reply's form: bold, italics, code and links drawn
router = APIRouter()
