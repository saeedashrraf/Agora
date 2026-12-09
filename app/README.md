# Agora: the first slice

One thin path through the whole program: start a project from a rough idea,
an agent says the idea back, you reply, you confirm, and the understanding is
saved as files in the project's own git folder.

## Start it

You need Python 3.11 or newer and git.

```
cd app
pip install -r requirements.txt
python -m agora
```

Then open http://127.0.0.1:8765 in a browser on the same computer.

### Which agent answers

- **Your Claude plan** (the default). Needs Claude Code installed and signed in
  on this computer. Agora reaches it through the Claude Agent SDK and uses no
  API key. Usage draws from your plan's limits.
- **A stand-in** that calls no model and gives canned answers. Use it to see
  the screens work before anything else:

```
AGORA_PROVIDER=stand-in python -m agora        (macOS, Linux)
set AGORA_PROVIDER=stand-in && python -m agora  (Windows)
```

### Open it on your phone

```
python -m agora --phone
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
python -m pytest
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
| `agora/config.py` | Where data is kept and which provider is used |

HTMX is under the Zero-Clause BSD licence. The fonts Instrument Serif and
Bricolage Grotesque are under the SIL Open Font Licence.
