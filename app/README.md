# Agora

One thin path through the whole program: start a project from a rough idea,
an agent says the idea back, you reply, you confirm, and the understanding is
saved as files in the project's own git folder.

## Start it

You need [uv](https://docs.astral.sh/uv/) and git. uv fetches Python and
everything else the first time.

```
cd app
uv run agora
```

Then open http://127.0.0.1:8765 in a browser on the same computer.
Stop it with Ctrl+C. Run the same command to start it again; your
projects stay.

### Which agent answers

- **Your Claude plan** (the default). Needs Claude Code installed and signed in
  on this computer. Agora reaches it through the Claude Agent SDK and uses no
  API key. Usage draws from your plan's limits.
- **A stand-in** that calls no model and gives canned answers. Use it to see
  the screens work before anything else:

```
AGORA_PROVIDER=stand-in uv run agora                              (macOS, Linux)
$env:AGORA_PROVIDER="stand-in"; uv run agora                      (Windows PowerShell)
```

On Windows the setting lasts until that PowerShell window is closed, or until
`Remove-Item Env:AGORA_PROVIDER`.

To try Pause and Stop on a call that is still running, make the stand-in take
its time, for example six seconds: `AGORA_STANDIN_DELAY=6` (PowerShell:
`$env:AGORA_STANDIN_DELAY="6"`).

### Which models are offered

None are written into Agora. On New project it asks Claude Code for its models
and each model's effort levels, by itself the first time and again when you
press Refresh models. The list comes from the Claude Code that ships inside
the Agent SDK, so a newer model may need a newer SDK: `uv sync --upgrade`.

### What the agents may do

An agent in Understanding reads the material you attach (saved in the
project folder's `material/`) and may search and open web pages. It cannot
change anything: Agora gives it only tools that read. What it looked up is
linked under its say-back.

### Spend, limits and your plan

Each call's tokens are counted at the prices in Settings for all projects
(filled in from Claude Code; you can change them). On your Claude plan no
money is charged; the money shown is what the same use would cost at those
prices. A level that reaches its spend limit pauses, marked "limit reached".

Settings for all projects also shows your plan's usage, through a request
Claude Code marks experimental; it may change shape in a later Claude Code.

### Open it on your phone

```
uv run agora --phone
```

It prints an address to open on a phone that is on the same network. The code
that a new device must type is not built yet, so any device on that network
can open Agora while it runs this way.

## Where things are kept

Everything is under `~/.agora` (change it with `AGORA_HOME`):

- `agora.sqlite`: projects, steps, tasks, agents, messages.
- `projects/<number>-<name>/`: one git folder per project.

## Run the tests

```
uv run pytest
```

The tests use the stand-in. The call on a Claude plan is not tested by them.

## What each file does

| File | What it does |
| --- | --- |
| `agora/web.py` | Receives every click and hands back a page |
| `agora/templates/` | The pages |
| `agora/static/` | Styling, fonts, HTMX, and a few lines that listen for changes |
| `agora/runner.py` | Runs agents' turns in the background and tells open pages |
| `agora/providers.py` | Asks a model and brings back its answer; swappable |
| `agora/say_back.py` | What the first agent is told, and how its answer is read |
| `agora/store.py` | Reads and writes what Agora remembers; writes the project folder |
| `agora/db.py` | The SQLite file and its tables |
| `agora/config.py` | Where data is kept, which provider is used, the starting effort |
| `pyproject.toml` | What Agora needs, and the `agora` command |

HTMX is under the Zero-Clause BSD licence. The fonts Instrument Serif and
Bricolage Grotesque are under the SIL Open Font Licence.
