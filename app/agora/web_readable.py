"""Readable replies: the filter that draws a message's lists, tables, code and links (see md.py)."""

from fastapi import APIRouter

from . import md
from .web import templates

templates.env.filters["md"] = md.render
# A vote is shown under its turn, so its VOTE line is left out of the drawn text; the plain text keeps it.
templates.env.filters["novote"] = lambda text: "\n".join(l for l in str(text or "").split("\n") if not l.startswith("VOTE:")).strip()
router = APIRouter()
