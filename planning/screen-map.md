# Agora: screen map

Status: drawn by the agent from the user stories and the person's decisions of 2026-12-08. The person asked for it to be updated to five levels; the person has not yet confirmed this drawing. The stories are in [user-stories.md](user-stories.md).

There are five levels, and each is opened from the one above.

```mermaid
flowchart TD
  AP["All projects<br/>waiting count and spend per project"] --> PR["Project<br/>its steps, on one path or several"]
  PR --> ST["Step<br/>plan, success, next step, check of the whole"]
  ST --> TA["Task<br/>checks, evidence, checklist"]
  ST --> CO["Council<br/>canvas, discussion, outcome"]
  TA --> AG["Agent<br/>conversation, setup, what it made"]
  CO --> AG
  PR -.-> FI["Files"]
  PR -.-> WA["Waiting on me"]
  PR -.-> SE["Settings"]
  EV["Reachable from every level:<br/>History, Deleted, Visuals"]
```

| Level | What it is | Stories |
|---|---|---|
| All projects | The list of projects, each with its waiting count | D1, D2, D39, D43, U1 |
| Project | A line of steps that can fork into parallel paths; also its files, Waiting on me, and settings | D5 to D10, D23, D32 to D34, D51, D52 |
| Step | One stage of the work. Step 1 is always Understanding | D50, D49, U18, C21, C22, D14, P6, P7 |
| Task | A piece of work, with its checks and evidence | D15 to D18, D44, D45, P1 to P5 |
| Council | A discussion, set up on a canvas | C1 to C27, D11 to D13, D42 |
| Agent | The lowest thing that is opened | D19 to D22, D35, D40, D41 |

History, Deleted, and Visuals are reachable from every level (D25 to D31). Each level has its own visuals, and Deleted is laid out like the living levels.
