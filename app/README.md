# Agora

Start a project from a rough idea. An agent says the idea back until you
confirm it. Each later step starts with a plan you agree; agents then work on
its subtasks, a second agent can check their work, you accept or reject it,
the parts are joined and the whole is checked. Councils of agents discuss a
question and leave an outcome you decide point by point. Anything can be
copied, deleted and restored, and any conversation forked.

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

In any step, agents may read the material (in the project folder's
`material/`), search and open web pages, edit files and run commands, inside
the project folder only. An agent working on a subtask says it back first and
starts when you press Start the work. A checking agent only looks. Every file it writes and every command it runs is shown
under its message and in What it made, and each change is committed under its
name, so Source on a file leads back to that message. A council member can read files and
search the web; you can let one edit files and run commands too, for the project, a council or one member.

At most four agents work at once unless you change it in Settings for all
projects; the rest wait, marked Queued.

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

It prints an address to open on a phone that is on the same network. A new
device must type the code shown in Settings for all projects on this computer,
once. The check runs on every request.

### Other providers

Connect OpenAI or Gemini with your own key in Settings for all projects. The
key is kept encrypted (the encryption key is `~/.agora/secret.key`) and never
shown again in full. Their models then appear in every model list. These
agents talk; only Claude agents read and write files. Their prices are not
published in a form Agora can read, so set them yourself on the prices card.

Diagrams on Visuals are drawn with Mermaid, loaded from the web; without the
web they show as text.

## Where things are kept

Everything is under `~/.agora` (change it with `AGORA_HOME`):

- `agora.sqlite`: projects, steps, tasks, agents, messages, councils, deleted items.
- `projects/<number>-<name>/`: one git folder per project.
- `trash/`: the files of deleted items, until removed for good.
- `imports/`: a repo or folder being imported, until New project takes it.

## Run the tests

```
uv run pytest
```

The tests use the stand-in. The call on a Claude plan is not tested by them.
`tests/test_1_all_projects.py` to `tests/test_9_across.py` hold one test for
each requirement, from the outer page in; each test's description is the
requirement's words and its stories (`tests/requirements.json`). The last test
fails if a requirement has no test.

## What each file does

| File | What it does |
| --- | --- |
| `agora/web.py` | Receives every click and hands back a page |
| `agora/templates/` | The pages |
| `agora/static/` | Styling, fonts, HTMX, and a few lines that listen for changes |
| `agora/runner.py` | Runs agents' turns in the background and tells open pages |
| `agora/providers.py` | Asks a model and brings back its answer; swappable |
| `agora/say_back.py` | What the first agent is told, and how its answer is read |
| `agora/prompts.py` | What every other kind of agent is told, and how its answer is read |
| `agora/steps.py` | A step's plan, finishing a step, and the next step's options |
| `agora/work.py` | Subtasks, workers, checks, joining the parts, checking the whole |
| `agora/councils.py` | A council's setup, discussion and outcome |
| `agora/herald.py` | The Herald's handovers: asked for, written onto an item, approved, given to whoever takes it |
| `agora/foundation.py` | The project foundation: its four parts, its draft, its files, and changes agents propose |
| `agora/records.py` | The result file and the discussion file of a subtask, a task and a council |
| `agora/repo.py` | Files and git: who changed what, branches, push, reset, import |
| `agora/past.py` | Delete and restore, copy and paste, going back, forks and paths |
| `agora/visuals.py` | The diagrams for each level |
| `agora/devices.py`, `agora/keys.py` | The code for a new device; provider keys, encrypted |
| `agora/web_*.py` | The screens for each part above |
| `agora/store.py` | Reads and writes what Agora remembers; writes the project folder |
| `agora/db.py` | The SQLite file and its tables |
| `agora/config.py` | Where data is kept, which provider is used, the starting effort |
| `pyproject.toml` | What Agora needs, and the `agora` command |

HTMX is under the Zero-Clause BSD licence. The fonts Instrument Serif and
Bricolage Grotesque are under the SIL Open Font Licence.
