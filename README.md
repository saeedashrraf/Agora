# Agora

A web app for working with several AI agents on one task, built around a simple idea: agree on the right thing before anyone builds it.

Agents can build almost anything. Agora is about making sure they build the right thing, that each agent knows what to do and how, and that the result can be shown to be right.

## Structure

Each folder holds a result and, beside it, the record of the discussion that produced it.

| Folder | What it holds |
| --- | --- |
| `rules/` | `rules.md`: the rules agents work from. `examples.md`: illustrations for human readers, given to agents only when there is a problem or the person asks. |
| `problem/` | `problem.md`: the definition of the problem Agora solves. `problem-discussion.md`: how that definition was reached. |
| `research/` | Findings on existing solutions and research, one file per group of pains. |

## Status

Early. The rules are agreed and the problem definition is in progress. Nothing is built yet.
