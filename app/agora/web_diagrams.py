"""Diagrams in chat: what the owner asked to be drawn shows in the conversation it was asked from."""

from fastapi import APIRouter

from . import visuals
from .web import templates

templates.env.globals["chat_diagrams"] = lambda agent_id: visuals.stored("agent", agent_id)
router = APIRouter()
