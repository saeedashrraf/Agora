# Agora: screen map

Status: drawn by the agent from the user stories and the person's decisions of 2026-12-08. The person asked for it to be updated to five levels; the person has not yet confirmed this drawing. The stories are in [user-stories.md](user-stories.md).

There are five levels, and each is opened from the one above.

```mermaid
flowchart TD
  AP["All projects<br/>one row per project: owner, state,<br/>waiting count, spend"] --> PR["Project<br/>its steps, on one path or several"]
  PR --> ST["Step<br/>tasks, councils, plan with success checks,<br/>then the next-step options"]
  ST --> TA["Task<br/>subtasks, each with its checks,<br/>requirements and evidence"]
  ST --> CO["Council<br/>setup with ID cards, discussion as a chat,<br/>outcome as points"]
  TA --> CO
  TA --> AG["Agent<br/>opens on its conversation; ID card,<br/>setup, what it made"]
  CO --> AG
  EV["On every level from project down, behind the three-dot button:<br/>files, visuals, past, settings"]
```

| Level | What it is | Stories |
|---|---|---|
| All projects | The list of projects, one row each: owner, state, current step, waiting count, spend against its limit. New project and Import a project. A menu on each row. A three-dot button for Deleted and Settings (providers and prices). New project is its own page | D1, D2, D6, D7, D27 to D30, D32, D33, D39, U1, U2 |
| Project | A line of steps that can fork into parallel paths. Card: Steps. Behind the three dots: Repo, Visuals, Past, Settings (people, spend limit, model) | D3, D5 to D10, D23, D34, D36, D38, D46, D49, D50, D52 |
| Step | One stage of the work. Step 1 is always Understanding. Cards: Tasks, Councils, Plan. When finished, the next-step options replace Tasks and Councils. Behind the three dots: Files, Visuals, Past, Settings | D14, D47, D48, D53, D54, D55, U14 to U19, C1, C21, C22, P6, P7 |
| Task | A piece of work, split into subtasks that open out in place. A subtask is worked on by an agent or a council. Card: Subtasks. Behind the three dots: Files, Visuals (the map), Past, Settings | D15 to D18, D44, D45, D57, P1 to P5 |
| Council | Cards: Setup (a canvas of ID cards), Discussion (a chat of conversations), Outcome (points to decide). Behind the three dots: Files, Visuals (timeline, spend per member, setup), Past, Settings | C2 to C20, C23 to C27, D11 to D13, D42, D43 |
| Agent | Opens on its conversation, with its ID card, Setup, and What it made. Behind the three dots: Visuals (its conversation as a tree), Past | U3, U4, U6 to U13, D19 to D22, D24, D35, D40, D41 |
| Every level | Past, with History and Deleted; Source on a file; Visuals; the small windows for delete, restore, fork, and paste | D25, D26, D31, D51 |
| Not drawn yet | What a viewer and an editor see | D4, D37 |

## The frame every level shares

Decided by the person on 2026-12-08.

- A tree on the left: all projects, the project, and its steps that exist, always; a step's tasks, councils, and agents when it is opened. Each item shows an icon for its kind, its state, a count of what waits on me, and a failure mark.
- A top bar: a button to go one level up, where I am, spend against the limit, and Pause, Stop, and Delete for that level.
- A three-dot button in the top bar leads to the level's other views: files (Repo on a project), visuals, past (history and deleted), and settings.
- The screen opens on the level's overview, which holds only the cards that are the work itself. The main card leads down a level and carries the count of what waits on me.
- Each item has a three-dot menu on its row in the level above, grouped: Run, History (Restore, Fork), Reuse (Copy), Remove (Delete). A plus button and a Paste button sit on the card that receives a new item.
- Warnings and short forms open as one kind of small window.
- A level shows its own things and everything below it. All projects is only the list: it has no tree, and the list fills the screen.
