"""Where Agora keeps its data, and which model provider it uses.

Both can be changed with environment variables, so nothing here is
written into the code of a particular computer.
"""

import os
from pathlib import Path


def home() -> Path:
    """The folder that holds the data file and every project's folder."""
    path = Path(os.environ.get("AGORA_HOME", Path.home() / ".agora"))
    path.mkdir(parents=True, exist_ok=True)
    (path / "projects").mkdir(exist_ok=True)
    return path


def database_file() -> Path:
    return home() / "agora.sqlite"


def provider_name() -> str:
    """'claude-plan' uses the person's Claude plan through the Claude Agent SDK.
    'stand-in' answers by itself and needs nothing; it is for trying Agora out
    and for the tests."""
    return os.environ.get("AGORA_PROVIDER", "claude-plan")


# The effort a new project starts on, when the chosen model offers it.
STARTING_EFFORT = "medium"

DEFAULT_USER = "You"

# How many agents may work at the same time unless the owner sets another
# number in Settings for all projects; the rest wait their turn.
AGENTS_AT_ONCE = 4
COUNCIL_ROUNDS = 12      # Agora ends a discussion after this many rounds; the owner may ask for more
