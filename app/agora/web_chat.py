"""The Listener's chat: files attached to a message are shown in it, each a click away."""

import re

from fastapi import APIRouter

from .web import templates


def attached(text: str) -> list[str]:
    """The project files a message brought, from its Material lines."""
    if "\nMaterial:\n" not in str(text or ""):
        return []
    return re.findall(r"^- (material/\S.*?)\s*$", str(text).split("\nMaterial:\n", 1)[1], re.M)


templates.env.filters["attached"] = attached
router = APIRouter()
