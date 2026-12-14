# Agora: user stories

Status: written by a council of five members (RE requirements engineering, MA multi-agent systems, G the grounder, D a bold creative designer, SE a software engineer) over eight rounds on 2026-12-07, with RE holding the pen, then edited by the person (D3, D4, D33). The person then decided the product questions, and the agent settled the remaining points from the features' own words; both are listed below. No question is open. The features are in [epics.md](epics.md).

 Every story is from all five round-1 lists, except that D32's replace and remove part comes from four (RE, MA, SE, D).
The user is **O**, the project owner, unless **V** (a viewer) or **E** (an editor) is marked; O gives both their permission. Each story reads *I [do], so that [why]*. An action shared by several features is written once and carries all their numbers.

The screens and their levels are drawn in [screen-map.md](screen-map.md).

## The owner's path

```mermaid
flowchart LR
  D1[D1-D2 projects] --> U1[U1-U2 idea] --> U3[U3-U4 say-back]
  D1 --> S[D3, D32-D34 settings]
  U3 --> U6[U6-U16 respond, ask, answer, agents] --> U3
  U3 --> U17[U17 confirm] --> C21[C21-C22 next step]
  C21 -->|needs a decision| C1[C1-C20, C23-C27 council] --> C21
  C21 --> D14[D14-D18 plan, tasks] --> P1[P1-P6 proof] --> D14
  W[D23-D24 waiting on me] -.-> U3 & C1 & D14
  U17 -.->|U18 reopen a step| U3
  C1 & D14 --> A[D19-D22 agents]
  V[D31, D40-D46, D52 visuals] -.-> C1 & D14 & A
```

## 1. Understanding

```mermaid
flowchart LR
  U1[U1-U2 idea] --> U3[U3-U4 say-back]
  U3 --> R{right?}
  R -- no --> U6[U6-U9 respond] --> U3
  R -- no --> U10[U10-U11 ask more] --> U3
  R -- no --> U12[U12 answer] --> U3
  R -- no --> U13[U13-U16 more agents] --> U3
  R -- yes --> U17[U17 confirm] -.later.-> U18[U18 reopen] --> U3
```

| id | feature(s) | story |
|---|---|---|
| U1 | 1.1, 3.1 | Start a new project on one page by typing a rough idea, choosing a starting model and its effort from the list Agora fetches from the provider, then a spend limit in money or in tokens, with that model's prices shown as a hint, and an optional name, all changeable later in Settings, so I need no finished goal first. |
| U2 | 1.1 | Attach files, links, or an imported project to the idea, so the agent works from my material. |
| U3 | 1.2 | Read the say-back in the agent's conversation, or in the council's discussion, with every assumption and flag still open pointed out, and none I already settled, so I catch its assumptions without rereading old ones. It can put questions to me there, each with options to pick (U12). |
| U4 | 1.2 | See what it looked up and open each source, so I can check its reading. |
| U6 | 1.3 | Comment on one or more parts of the say-back, each with its own comment, sent together with my general comments in one message, so each correction lands only where it belongs. |
| U7 | 1.3 | Reply to the say-back as a whole, so I can redirect it at once. |
| U8 | 1.3 | Edit the say-back text directly, in its message or in the agent's full prompt, so fixing it is faster than explaining. |
| U9 | 1.3 | Add material during the loop, shown in the message that brought it and read by the agent before it answers, so the next say-back uses what I forgot. |
| U10 | 1.4 | Ask it to expand one or more parts at once, so I get detail only where I want it. |
| U11 | 1.4 | Ask for a diagram, picking a suggested kind or naming my own, or write one myself, in the conversation, where the agent and I both see it, drawn and zoomable, so I see the idea my way. |
| U12 | 1.5, 2.5, 3.7 | Answer an agent's question where it waits, by an option or my own words, so gaps are filled by me, not guessed. |
| U13 | 1.6, 3.5, 3.7 | Approve or decline a request to add an agent, seeing its job, its reason, and how the agent asking would set it up (name, role, provider, model, and effort), which I can edit before approving. On approval a council of the two is created in the current task; on decline the agent goes on alone. So agents join only when needed. |
| U14 | 1.6 | Add one or more agents myself, so I bring in a view I know is missing. |
| U15 | 1.6 | Read each joining agent's say-back before it takes part, so I know it understood the same thing. |
| U16 | 1.6 | When more agents join Understanding, see a council created in the task where they join, showing where their understandings differ and what they share, so I settle differences before confirming. |
| U17 | 1.7, 3.3 | Confirm the understanding and the project foundation (references to follow, language, style and blocks, drafted by the agent and edited by me) with a button on the Understanding step's screen, or say it is not right and guide the agent to think again, and find them saved with the discussion log, so work starts from what I confirmed. |
| U18 | 1.8, 3.2 | Reopen any step, Understanding included, from a point I choose, after a warning that what came after it moves to Deleted, so I can change course. |
| U19 | 1.1, 3.2 | See Understanding begin with two fixed tasks, Read the material and Say the idea back, with further tasks added only when needed, so every project starts the same way. |

## 2. Councils

```mermaid
flowchart LR
  C1[C1-C2 call] --> C3[C3-C9, C23-C27 seats, way, canvas] --> C10[C10-C12 discuss]
  C10 <--> C13[C13-C14 step in]
  C10 --> C15[C15-C17 result] --> C18[C18-C19 decide]
  C18 --> C20[C20 call again] -.-> C1
  C18 --> C21[C21-C22 next step]
```

| id | feature(s) | story |
|---|---|---|
| C1 | 2.1 | Call a council on a question inside a project, with the files that matter, so a decision is argued before it is made. |
| C2 | 2.1, 2.8, 3.7 | Approve or decline an agent's request to call a council or to call one again, so councils sit only when I agree. |
| C3 | 2.2 | See the recommended seats, each with its background and reason, so I know why each member sits. |
| C4 | 2.2, 3.4 | Add, remove, or change a seat, before or during the council, so it has the views I want. |
| C5 | 2.2, 2.5, 3.4, 3.6 | See and edit everything any agent is given (its instructions, permissions and messages) and its setup, with a change used from its next message, so it works as I intend. |
| C6 | 2.2, 3.6 | Choose an agent's provider, model, and reasoning effort, and change them mid-conversation, so each runs on what fits. |
| C7 | 2.2 | See exactly what each member is given and add more at the start, on the member's page in the council, where I also change its profile, its instructions, its permissions, model, effort and limit, or have Agora write the profile and instructions from a few sentences of mine, so nothing reaches a member unseen. |
| C8 | 2.2 | See a summarizer in every council by default, as a non-voting seat that speaks once in each round of the conversations where I leave its dot, after the member I pick: it sums up the round, and the whole conversation once no member has more to add. I can remove it, and see and change its instructions, model, effort and limit like any member's, so I can give it a use of my own. Members read it; it wakes no one. Agora passes the turn, not the summarizer. |
| C9 | 2.3 | See the recommended way of discussion with its reason, pick another from a library, change its rounds in a table, have Agora fill the table from my description, and save my own ways, so the format fits the question. |
| C10 | 2.4 | Read each member's turn of a round, written without seeing the other turns of that round, so I see their views before they influence each other. |
| C11 | 2.4, 3.4 | Follow the discussion live as a chat app: a list of conversations, each with its own members, and all messages in time order as the first entry, the chosen one shown with every member's words unchanged, rounds marked, votes where they were cast, and Agora's own lines (questions collected, who has nothing to add, why it ended) as short lines, so nothing is summarized away. |
| C12 | 2.4 | In each conversation, have the rounds follow one another by themselves until every member in it says it has nothing to add; then choose to go on, by writing in it or asking for a new round, or to end that conversation. I can also end it early. So it neither stops short nor runs on. |
| C13 | 2.5 | Speak in any conversation to all or some of its members, which starts a new round in that conversation only, start a new conversation, which runs on its own and does not disturb the others, and add or remove its members, with a warning under a message that no one receives, so my view reaches whom I intend. |
| C14 | 2.5 | Edit any message in the discussion, a member's or my own, and send it, which continues the discussion from the edited message; or restore to just before a message, where the removed message fills the send box as its sender; or fork from there, so a wrong premise does not carry on. |
| C15 | 2.6 | See short what they agree on, where they differ, and what they left undecided, each with who raised it, so I decide quickly. |
| C16 | 2.6 | Go from any point to the member's own words, so I can check it was not reworded. |
| C17 | 2.6 | Edit a point before deciding it, so it says what I mean. |
| C18 | 2.7 | See each conversation's own result when it ends, and decide the council's result, suggested from all of them once all have ended, as a list of points that Agora suggests, each opening out in place with its votes and reasons, and accept or reject each, edit it first (C17), add points of my own, and confirm the whole as the result, so every decision is mine. |
| C19 | 2.7 | See each vote and its reason when members are split, so I decide knowing both sides. |
| C20 | 2.8 | Call a council again with same or fresh members, with or without the earlier result, so the old answer weighs only as I choose. |
| C21 | 2.9 | After a step is marked finished, pick, change, or send to a council one of at least two next-step options, each with reason and known end, or finish the project, so I choose, not drift. |
| C22 | 2.9, 3.5 | Define what success means for a step, task, or subtask, or approve one an agent or council defined, so its end can be checked. |
| C23 | 2.2, 2.3 | Open a council and see three tabs, Setup, Discussion, and Result, each opening its own view, with Setup showing one part at a time (Members, Way of discussion, Files, Shared prompt, Saved setups). The Members part is a canvas of seats, files, and links, opening on Agora's recommended setup; each seat is the member's ID card, showing its name, role and background, model and effort, state, spend, count of what waits on me, and whether it votes, so I shape it by seeing it. |
| C24 | 2.3 | Choose which members hear which, by clicking a member's dot for a conversation on the canvas or by adding or removing a conversation's members, the two always kept the same, and add, rename or delete a conversation, with everyone hearing everyone unless I change it, so the discussion flows as I intend. |
| C25 | 2.2 | See a warning when a setup leaves a member unheard or hearing nobody, so I don't run a council that cannot work. |
| C26 | 2.2, 2.8 | Save a council's setup and use it again, in this project or another, so I don't rebuild it. |
| C27 | 2.2 | Give a council a shared prompt that every member receives on top of its own, so they all start from the same brief, with or without a summarizer. |
| C28 | 2.5 | Answer the members' questions one by one, each shown with who asked it, at most two per member per round, and mark each as necessary or unnecessary with my reason, so members learn when to ask. |
| C29 | 2.2 | Change the order in which the members' turns are posted, separately for each conversation, so each discussion reads in the order I want. |

## 3. The dashboard

```mermaid
flowchart TD
  D1[D1-D4, D37 all projects] --> D5[D5-D7, D36, D38, D47-D50 project and steps]
  D5 --> D8[D8-D10 files]
  D5 --> D11[D11-D13 council]
  D5 --> D14[D14-D18 task]
  D11 --> D19[D19-D22, D35 agent]
  D14 --> D19
  D5 --> D23[D23-D24 waiting on me]
  D1 -.-> D39[D39 waiting count]
  D5 -.-> D25[D25-D26 history]
  D5 -.-> D27[D27-D30 delete, copy]
  D5 -.-> D31[D31, D40-D46, D52 visuals]
  D5 --> D32[D3, D32-D34 settings]
```

| id | feature(s) | story |
|---|---|---|
| D1 | 3.1 | See all my projects in one list, running or completed, the most recently worked on first, each with its owner, state, current step, and spend against its limit, and step into one, so I start from the whole picture. |
| D2 | 3.1 | Import a project from a repo or a folder, so agents start from what I already have. |
| D3 | 3.1, 3.11 | Choose who else can open a project and with which permission, editor or viewer, so others can follow it without me sending files. |
| D4 | 3.1 | **V:** open a project shared with me, so I can follow the work. Permissions are owner, editor, or viewer. |
| D5 | 3.2 | See a project's steps, on one path or several, with the current step and what is done, so I know where it stands. Only steps that exist are shown. |
| D6 | 3.2, 3.5, 3.6 | See what a project, step, task, or agent has spent against its limits, so nothing overruns unseen. |
| D7 | 3.2 | Pause, resume, or stop a project, acting on every agent in it, so nothing keeps running or spending. |
| D8 | 3.3 | See and open the documents and files of a project and of each step, so I can check what agents produced. |
| D9 | 3.3 | Edit, add, or create files in a project, so agents work from my version. |
| D10 | 3.1, 3.3 | Download a project's files or repo, push results to a repo (force push when I choose, after a warning), or fork the repo, so I can use the work outside Agora. |
| D11 | 3.4 | Pause, stop, or resume a council, so a council going wrong costs nothing more while I look. Pausing its step or task pauses it too. |
| D12 | 3.4 | Edit a council's inputs, so it works from the right material. |
| D13 | 3.4 | Restore a council and all its agents to an earlier point, overwriting or forking, so I can retry from before it went wrong. |
| D14 | 3.5 | Agree the plan before work starts: the step split into tasks and subtasks, each with its measurable end, what it comes after and the agent or council that works on it, with joining the parts and checking the whole among them only when the step has parts to join, and the step's success checks, so nothing runs ahead. |
| D15 | 3.5 | Accept or change which agent or council works on which subtask, or give the subtask to a new agent or a new council, so each has its own part. |
| D16 | 3.5 | Set a task's own spend limit, and the provider, model, and effort its new agents start with, overriding the step's and the project's, so it stays within what I allow. |
| D17 | 3.5 | See a task's progress as its subtasks and their ticked requirements, so I know how far it is. |
| D18 | 3.5 | Pause, resume, or stop a task, acting on every agent in it, so one piece of work halts without stopping the project. |
| D19 | 2.5, 3.6 | Open any agent straight onto its full conversation, with its ID card beside it, a Full prompt tab beside the conversation, its thinking under each answer, closed until I expand it, cards for its model, its material and what it made, and its visuals and its past in the three-dot menu, so nothing about it is a black box. A council's member or summarizer opens on its page in the council instead. |
| D20 | 2.5, 3.6 | Message, redirect, or tell any agent what to say, council members included, by choosing in the send box whom I write as, so I steer it directly. |
| D21 | 3.6 | Pause, stop, or resume one agent, so I correct it without stopping the rest. Pausing lets the call it is making finish; stopping throws that call away and puts the message it was answering back in the send box, for me to edit and send again. |
| D22 | 3.6 | On any message in an agent's conversation, restore to just before it or fork from there; on restore the removed message fills the send box as its sender, for me to edit, or to delete and write something new, so I undo its wrong turn and keep the others' work. |
| D23 | 3.7 | See how many items wait on me on a project, a step, a task, and each subtask, and read and answer each one in the agent's conversation or the council's discussion, so I know where I am needed. (Items are answered by U12, U13, C2.) |
| D24 | 3.7 | Generate a suggested answer, clarification, or diagram of a waiting item, so I see quickly what it needs. |
| D25 | 2.8, 3.8 | Browse completed tasks and disbanded councils in the same levels as live ones, with their context, so past work is found the same way. |
| D26 | 3.8 | Go from anything decided or built to the discussion behind it, so I can see why. |
| D27 | 3.9 | Delete a project, step, council, agent, task, or file after a warning that everything inside goes too, so I clear what I don't need safely. |
| D28 | 3.9 | Copy a project, step, council, agent, task, or file and paste it where it fits, in this project or another, so I reuse it without touching the original. |
| D29 | 3.9 | Restore an item from Deleted to exactly where it was, which Agora keeps track of (its path and place), together with what it depends on, choosing to replace what was made in its place since, which moves to Deleted, or to fork a new path, so a delete costs nothing if I was wrong. |
| D30 | 3.9 | Remove an item from Deleted for good, conversations included, so nothing of it is kept or used again. |
| D31 | 3.10 | Open the visuals of the level I am in, a project, a step, a task, a council, or an agent, from its three-dot menu, so I see that part at a glance. |
| D32 | 3.11 | Connect a model provider once, for all projects, with its API key, and replace or remove the key, so agents run on providers I control. |
| D33 | 3.11 | See, for all projects, the price of each model as its provider publishes it, fetched at the start and again when I press Refresh, and change any price myself. Agora uses the prices, with the tokens each call spent, to show spend in money, so the spend I see is right. |
| D34 | 3.2, 3.11 | Set a project's spend limit, and the provider, model, and effort its new agents start with, so every task works within them unless I give it its own. |
| D35 | 3.6 | See a small failure mark on an agent that hit a provider error, while the rest of the work carries on, so I notice without being stopped. |
| D36 | 3.1, 3.4, 3.6 | Switch between branches, of a project's repo or of a forked council or agent, and create new ones, so I can work on variants side by side. |
| D37 | 3.1 | **E:** edit a shared project's files and documents and talk to single agents, so I can help without being able to delete the project or start a council. |
| D38 | 3.3 | Roll back changes in a project's repo, by a soft reset that keeps the changes or a hard reset that discards them after a warning, so I can undo work that went wrong. |
| D39 | 3.1, 3.7 | See on each project in the list how many items wait on me, so I know where I am needed without stepping in. |
| D40 | 3.10 | See an agent's conversation drawn as a tree, with restore points and forks as branches, so I see where it diverged. |
| D41 | 2.5, 3.10 | See what an agent produced, its outputs and the files it changed, in one view, so I judge its work without reading the conversation. |
| D42 | 3.10 | In a council's visuals, see a picture of its setup, and one horizontal timeline of its events only: each round's start and end, each vote, and the conclusion, with a fork shown as another path leaving the main one and steps discarded by a restart shown grayed out, and go from a vote to its reasons (C19), so I follow how the discussion moved. |
| D43 | 3.10 | See spend split by member in a council, so I see where the money goes. |
| D44 | 3.5, 3.10 | See a task as a list of subtasks, each with the agent or council that works on it, its state, and a count of what waits on me, and choose the agent or council to go to its view, so I know whom to ask about what. |
| D45 | 3.10 | Open a subtask out in place to see what success means for it, its success checks, and its requirements ticked as they are met, and go from it to its agent or council (D19, D20), so I know what is left. |
| D46 | 3.10 | Find the diagrams made while the understanding was worked out, so I can return to them. |
| D47 | 3.2 | Pause, resume, or stop a step, acting on every task, council, and agent in it, so one stage of the work halts without stopping the project. |
| D48 | 3.2 | Open a step and see its tasks and its councils as two lists, its plan with what success means and the success checks, and its files, so I work on one stage at a time. |
| D49 | 3.2 | Fork a new path from a point in any step, leaving the original path untouched, so two versions of the project run side by side. |
| D50 | 3.2 | Switch between a project's paths, so I can work on either version. |
| D51 | 3.9 | Choose, when pasting, whether an item comes as it stood or as its setup only, so it arrives finished or ready to run. |
| D52 | 3.10 | Generate a diagram of a project, a step, or a council from Agora's suggestion, my edit of it, or my own request, so I see it my way. |
| D53 | 3.2 | Confirm a step finished when Agora asks, once every task in it is done, so no step closes without me. |
| D54 | 3.2 | Set a step's spend limit and the models its agents use, so one stage stays within what I allow. |
| D55 | 3.2, 3.5 | Add a task to a step myself; the step can be marked finished only when all its tasks are done, so work I think of later still belongs to the step. |
| D57 | 3.10 | In a task's visuals, see a map of the task: its subtasks, linked to the agents or councils that work on them, to each other, and to the task before it, with progress shown, so I see where the task stands at a glance. |
| D58 | 3.11 | See, in Settings for all projects, how much of my Claude plan is used: the 5-hour window, the weekly windows, and each model's own window such as Fable's, each as a percentage with when it resets, so I know how much room is left before agents stop. |
| D60 | 3.4, 3.6 | Read an agent's reply with all its formatting drawn as such (titles, bold, italics, lists, tables, code, quotes and links) and its main point first, so I take it in at a glance. |
| D61 | 3.6, 3.10 | Ask for a diagram in a conversation and see it drawn there, beside what was said, with its source a click away, so a picture never sends me elsewhere or shows as code. |
| D62 | 3.5, 3.6 | See a Herald in every project: one agent that keeps its memory for the whole project, and opens on a list of its handovers, one per item, so one agent holds the overview. |
| D63 | 3.5, 3.6 | Before a step, task or subtask that follows others starts, answer the Herald's question on which earlier work to use, then edit and approve its handover: a short brief and the result files it names. So each agent or council starts from what came before. |
| D64 | 3.3, 3.8 | Find a result file and a discussion file for every accepted subtask, confirmed task and confirmed council result, as for a step, so earlier work can be handed on and traced. |
| D65 | 3.6 | Open an Assistant from a button on any page and ask it, in my words, to change the open project or Agora itself, and see it done at once with an Undo, so I fix things without leaving the page. |

## 4. Proof

```mermaid
flowchart LR
  P1[P1 choose checks] --> P2[P2 evidence] --> P3[P3 second eyes] --> K{confirm?}
  K -- yes P4 --> P7[P7 agree the join] --> J[join] --> P6[P6 whole checked]
  K -- no --> P5[P5 back with reason] --> P2
```

| id | feature(s) | story |
|---|---|---|
| P1 | 4 | Approve, change, or decline the checks Agora recommends for a task or step, with reasons, so only checks I chose run. |
| P2 | 4.1 | Read a finished task's evidence, what was checked against success and what was run or looked at, so I see why it is right. |
| P3 | 4.2 | See what the checking agent found and where it disagrees with the agent that did the work, so I don't rely on one agent's word. When a finished subtask has not been checked by a second agent, Agora offers a check and I accept or decline. |
| P4 | 4.3 | Accept each finished subtask where it sits in the list, and confirm the whole task when Agora asks, so only parts I accepted are combined. |
| P5 | 4.3 | Reject a subtask with my reason, so it goes back knowing what to fix. |
| P7 | 4.4 | When a step has parts to join, agree how finished parts are joined, from what the agents suggest, before they are joined, so the whole is put together my way. |
| P6 | 4.4 | When a step has parts to join, see the joined whole checked against what success means for the step, so I know the parts work together. |

**Total: 108 stories** (U 18, C 27, D 56, P 7). On 2026-12-08 the person removed U5, seeing what is new since the last say-back, and merged D56, giving a subtask to a council, into D15; the other ids keep their numbers. The council agreed 78. U19, D33 to D57, C23 to C27, and P7 come from the person, who also set the three permissions in D3 and D4.



## Epic 3 action grid: each "yes" cell and its story (MA)

| | See | Pause, resume | Stop | Edit | Delete, copy |
|---|---|---|---|---|---|
| Project | D5 | D7 | D7 | – | D27, D28 |
| Council | C11 | D11 (resume only) | D11 | C4, D12 | D27, D28 |
| Task | D17 | D18 | D18 | – | D27, D28 |
| Agent | D19 | D21 | D21 | C5, C6 | D27, D28 |
| Files | D8 | – | – | D9 | D27, D28 |

## Decided by the person (2026-12-07)

| Decision | Stories |
|---|---|
| Permissions are owner, editor, viewer. An editor can edit but cannot delete a project or start councils, and talks to single agents only. | D3, D4, D37 |
| Each project has its limits; a task can override them with its own. | D34, D16 |
| Provider errors show as a small failure mark and do not stop the work. | D35 |
| I can switch branches and create new ones, of a repo that has branches as well as after a fork; I have a button to fork a repo or download it. | D36, D10 |
| A recalled council, and a success definition written by an agent or a council, both wait for my approval. | C2, C22 |
| How each model's dollar cost is calculated can be tuned, as a story of its own. | D33 |
| Settings live inside each project and hold its limits, sharing, API keys, and cost calculation. There is no app-wide settings. | D3, D32, D33, D34 |
| Each project has its own Waiting on me. From all projects, each project shows a count that expands to its list. | D23, D39 |
| What visuals show was defined bottom up, so no level repeats the one below: agent, then council and task, then project, then all projects. Spend per member is its own tab. | D31, D40 to D46 |
| A council is set up and edited on a canvas with a side panel, like the components panel of a diagram editor: seats, prompts, the summarizer, files linked to seats, and who hears whom. It opens with Agora's recommendation. An edit while the council runs stops and restarts that round. Odd setups warn. A setup can be saved and reused. How it works on small screens is a matter for building, not for now. | C23, C24, C25, C26 |
| A council may have no summarizer. Besides the summarizer's prompt there is a shared prompt every member receives. | C8, C27 |
| A task's requirements are those discussed and agreed when the task is defined. | D45 |
| Agora passes the turn in every council, with or without a summarizer. | C8 |
| How finished parts are joined: the agents suggest and I agree. | P7 |
| Downloading and forking a repo are one story with getting results out. Pushing includes a force push. | D10 |
| A force push and a hard reset each warn before they run. | D10, D38 |
| I can roll back changes, with soft and hard resets. The person asked for this in D10; the agent wrote it as its own story because it undoes work and D10 takes work out. | D38 |

## Decided by the person (2026-12-08)

The person and the agent went through the levels of the product against the stories. The stories did not say that a step is opened, and treated reopening, copying, and restoring more narrowly.

| Decision | Stories |
|---|---|
| There are five levels: all projects, project, step, task or council, agent. A step is opened like the others. | D5, D48 |
| Understanding is the default first step of a project. | Definitions |
| Choosing the next step happens in the step's view, after the step is marked finished (see the step table below). It creates the new step and moves to it. | C21 |
| Any step can be reopened from a point I choose. It warns, and what came after moves to Deleted. Or I fork a new path that runs in parallel. | U18, D49, D50 |
| Deleted items can be restored. Restoring step 4 restores step 3 as well; restoring step 3 restores only step 3. (Where a restored item lands was changed later: see the table on closing the partly shown stories.) | D29 |
| A project's paths and its repo's branches are separate. | D36, D50 |
| Copy means copy and paste. A step, council, task, agent, or file can be pasted into another project, as it stood or as setup only, chosen when pasting. A pasted step becomes that project's next step. It is pasted as is, and its agents say their part back first. | D28, D51 |
| A step can be paused, resumed, or stopped. Pausing a step pauses its councils too. (A council got its own pause on the council level, below.) | D47, D11 |
| A reused agent has its own context and is a separate agent. No set of ready agents is kept; copying is enough. | Definitions |
| Proof lives inside the task; the check of the whole lives in the step. | P1 to P6 |

## Decided by the person on the project level (2026-12-08)

The person chose to build top down, with a grilling before each level and a check of all stories at the end. These are the frame every level shares and the project level.

| Decision | Stories |
|---|---|
| Steps, tasks, councils, and agents each have their own files, waiting on me, settings, history, deleted, and visuals, as the project does. A level shows its own and everything below it. All projects is only the list. | Definitions |
| The left side is a tree of the project: its steps always, and a step's tasks, councils, and agents when it is opened. Each item shows its state, a count of what waits on me, and a failure mark. | D5, D35 |
| The top bar is the same on every level: where I am, spend against the limit, pause, resume, and stop for that level, and one Actions menu holding call a council, copy, paste, go back to a point, fork, and delete. | D6, D7, D27, D28, C1 |
| Opening a level lands on its overview. The overview is cards, and cards replace tabs. | Definitions |
| The project's cards are Steps, Repo, Visuals, Past, and Settings. Steps shows every step with the active one marked; choosing one opens it. Paths are switched on the project's screen only. | D5, D48, D50 |
| Repo holds the files: adding and creating, downloading, pushing and force pushing, changing branch, and rolling back with soft and hard resets. | D8 to D10, D36, D38 |
| Past shows two counts and opens onto History and Deleted, each with its own view. | D25, D29 |
| At the project level the count of what waits on me is enough; the list is inside the steps. | D23 |
| The project's visuals are the idea diagrams, where they exist, and diagrams I generate: Agora suggests some from the project and its context, and I can edit a suggestion or ask for my own. The map of the work, the spend split by council and task, and steps over time are dropped. | D46, D52, D43 |
| What a viewer or an editor sees on these screens is left until the full build. | D4, D37 |
| The wording on the prototype screens is placeholder and will be rewritten at the build. | none |

Not yet decided: whether the other levels' fixed visuals (a council's timeline, a task's checklist, an agent's conversation tree) also give way to suggested diagrams.

## Decided by the person on all projects (2026-12-08)

| Decision | Stories |
|---|---|
| All projects is one list of rows, the most recently worked on first. Completed projects stay in the same list. | D1 |
| Each row shows the project's name, its owner, its state, its current step, the count of what waits on me, and spend against its limit. | D1, D6, D39 |
| The count of what waits on me is a count only; the list is inside the project's steps. | D39, D23 |
| Each row has a small menu: pause or resume, stop, copy, and delete. | D7, D27, D28 |
| Two buttons start work: New project and Import a project. | U1, D2 |
| A Deleted card shows how many projects are deleted and opens them. There is no History on this screen. | D29, D30 |
| There is no total spend across projects, and no spend split across projects. | D43 |
| The left side is empty here; the tree appears once a project is opened. | Definitions |
| A stopped project is marked in red. | D1 |

## Decided by the person on the step (2026-12-08)

| Decision | Stories |
|---|---|
| A step's main cards are two: Tasks and Councils. Each item shows its state and a red count of what waits on me. | D48 |
| The list of what waits on me is inside each task and council. A step shows counts only. | D23 |
| The Plan card holds the tasks, what success means, and the success checks. "Success checks" is the name for the checks a step's tasks must pass. | D14, C22, P1 |
| Joining the parts and checking the whole are two ordinary tasks, listed in the plan. | P6, P7, D14 |
| When every task is done, Agora asks me to mark the step finished, above the cards. I confirm or say not yet. | D53 |
| Only after I confirm, the step closes, its two files are made, and the next-step options show on that step's screen in place of Tasks and Councils. One option is always to finish the project. | C21 |
| The tree and the project's Steps card show only steps that exist. Later steps show when I go back to an older step. | D5 |
| A step's Files card holds only that step's files. Pushing, branches, and rolling back stay on the project's Repo card. | D8 to D10 |
| A step's Visuals card is as the project's: diagrams I generate from Agora's suggestion, my edit, or my own request. | D52 |
| A step's Settings hold its spend limit and the models its agents use. | D54, D6 |
| The failure mark is a small red triangle beside the agent in the tree. | D35 |

## Decided by the person on Understanding (2026-12-08)

| Decision | Stories |
|---|---|
| New project is one page: the idea, material (files, links, an imported project), the starting model first, then the spend limit in money or tokens with that model's prices as a hint, and an optional name. | U1, U2 |
| The Understanding step has the same cards as any step, a Plan card included. Its plan is the same for every project. | U19, D48 |
| It begins with two fixed tasks, Read the material and Say the idea back. A third, for what is missing, is added only when needed. | U19 |
| The say-back is read and answered in the agent's conversation, or in the council's discussion. From a task that is one more click. | U3 to U10 |
| When more agents join, the first agent's task stays and a council is added beside it. | U16 |
| Confirm the understanding is a button on the step's screen. If it is not right, I guide the agent and it thinks again. | U17 |
| Confirming the understanding and marking the step finished are two acts. I can add more tasks to the step; it can be marked finished when all are done. | D53, D55 |

## Decided by the person on the task (2026-12-08)

| Decision | Stories |
|---|---|
| A task's main card is Subtasks. Each subtask shows the agent or council that works on it, its state, and a red count; choosing the agent or council opens its view. | D44 |
| A subtask has no screen of its own. It opens out in place. The levels stay five. | D45 |
| What success means, the success checks, and the requirements sit on each subtask. A task has no Plan card. | D45, C22, P1 |
| Progress is the subtasks and their ticked requirements. | D17 |
| A task has no list of what waits on me. Counts show on the subtasks; items are read and answered in the agent's conversation or the council's discussion. | D23 |
| A council can work inside a task, on one subtask. Councils appear in the step and inside tasks. | D15 |
| A finished subtask shows its evidence, and I accept it or reject it with a reason there. When all are accepted, Agora asks me to confirm the whole task. | P2, P4, P5 |
| A second agent's check depends on the subtask. Where none was made, Agora offers one and I accept or decline. | P3, P1 |
| A task's Visuals card holds a map: subtasks, who works on them, how they connect, and the task before. | D57 |
| A task's other cards are Files, Past, and Settings (cost, speed, and time limits; models). | D16 |

## Decided by the person on the council (2026-12-08)

| Decision | Stories |
|---|---|
| A council's screen is three cards, Setup, Discussion, and Result, then Files, Visuals, Past, and Settings. | C23 |
| Setup is the canvas. Each member is an ID card: name, role and background, model and effort, state, spend, waiting count, and whether it votes. Beside it: things to add, the way of discussion, and saving the setup. | C23, C3 to C9, C24 to C27 |
| The discussion is a chat app: conversations listed on the left, the chosen one in the middle, its members on the right. Rounds are marked, first turns are marked as written alone, votes sit where they were cast, and the summarizer's turns are short lines. | C10, C11, C19 |
| I can mention a member, start a conversation, and add or remove its members. A message that no one receives carries a warning. Who hears whom is the same on the canvas and in the conversations, always. | C13, C24, C25, D20 |
| Any message can be edited; then the discussion restarts from there or forks. | C14, D13 |
| Ending the discussion or asking for another round is done inside the discussion. | C12 |
| The result is a list of points that open out in place: votes, reasons, a way to the members' own words, and accept, reject, or edit. | C15 to C19 |
| A council can be paused on its own. This reverses the earlier decision. | D11 |
| A council's visuals are a picture of its setup, the timeline, the spend per member, and diagrams I generate. The timeline is one horizontal line of events only: round starts and ends, votes, and the conclusion. A fork is another path leaving the main one; steps discarded by a restart are grayed out. | D42, D43, D52 |
| The conversation list starts with all messages in time order, each marked with its conversation. | C11 |
| What waits on me shows as counts on the council, its Discussion card, and its members. | D23 |

## Decided by the agent on the Agent level, for the person to review (2026-12-08)

The person asked for this level to be done without a grilling. Each line follows an earlier decision or a story.

| Decision | Why | Stories |
|---|---|---|
| An agent's screen opens straight on its conversation, not on cards. | Every count of what waits on me leads here, so one more click each time would cost the most on this level. | D19, D23 |
| The agent's ID card sits beside the conversation, the same card as on a council's canvas. An agent outside a council is marked "Task agent" where a member is marked with its vote. | The person asked for ID cards; this is the second place an agent shows in full. | D19, C23 |
| An agent that starts work says its task back first, with each assumption and anything worth flagging marked, and what it looked up linked. | Follows the say-back as approved for Understanding. | U3, U4, D19 |
| Questions and requests to add an agent are answered in the conversation, by options or my own words. | As decided on the task. | U12, U13, D23 |
| Every message carries "Go back to here", which overwrites or forks. | As the council's chat does for its messages. | D22 |
| The cards are Setup (prompt, model, effort), What it made, Visuals (its conversation as a tree), and Past. There is no Files and no Settings card: files are in What it made, and its settings are its setup. | Avoids two cards holding the same thing. | C5, C6, D40, D41 |
| The top bar has pause and stop for the agent; Actions holds change its model, tell it what to say, copy, paste, go back, fork, and delete. | The same bar as every level. | D20, D21, C6 |

## Decided by the person on menus and the screens behind the cards (2026-12-08)

| Decision | Stories |
|---|---|
| The top bar holds where I am, spend against the limit, and three buttons: Pause, Stop, Delete. There is no Actions menu. | D7, D11, D18, D21, D27, D47 |
| A three-dot button in the top bar leads to the level's other views: Files (Repo on a project), Visuals, Past, and Settings. These are no longer cards on the overview. This changes "cards replace tabs" for these four. | D8, D25, D31 |
| The overview keeps the cards that are the work itself: Steps; Tasks, Councils, and Plan; Subtasks; Setup, Discussion, and Result; and for an agent its conversation, ID card, Setup, and What it made. | D48, D44, C23, D19 |
| Each item has a three-dot menu on its row in the level above, grouped: Run (Pause, Stop), History (Restore, Fork), Reuse (Copy), Remove (Delete). A file's row has Reuse and Remove. | D27, D28, U18, D49, D13, D22 |
| Restore and Fork are the names. In a conversation each message has Edit and a small menu with Restore and Fork. Restore goes to just before the message and puts it in the send box as its sender; Edit and Fork do not fill the box. The send box lets me choose whom I write as, at any time. | D22, C14, D20 |
| An item is copied from where it appears and pasted where it goes: a Paste button on the card that receives it. | D28, D51 |
| An item is added with a plus button on its card in the level above. | C1, D55 |
| All projects has a three-dot button holding Deleted and Settings. Its Deleted card is gone and the list fills the width. | D29, D30 |
| Providers and prices are set once for all projects, in Settings on All projects. A project's Settings keep people, name, spend limit, and model for new agents. | D32, D33, D3, D34 |
| Past opens on two cards, History and Deleted, with the chosen one's list beside them. | D25, D29, D30 |
| An agent's Setup holds its prompt, its provider, model, and effort, its spend limit, and what it is given. | C5, C6, C7 |

## Decided by the person after the check of all stories (2026-12-08)

The check found 75 stories shown, 25 partly shown, and 10 not shown on the 36 screens.

| Decision | Stories |
|---|---|
| U5, what is new since the last say-back, is removed for now. | U5 |
| Joining the parts and checking the whole are in a step's plan only when the step has parts to join. | D14, P6, P7 |
| Warnings and short forms open as one kind of small window: delete, remove for good, restore, fork, force push, call a council, call it again, import, paste, and use a saved setup. | D27, D30, U18, D49, D10, C1, C20, D2, D51, C26 |
| In an agent's conversation each part of a say-back has Comment and Expand, a question has Suggest an answer, and the send box has Attach and Ask for a diagram. | U6, U10, D24, U9, U11 |
| An agent can ask to call a council in its conversation, with the question and its reason, and I approve or decline. | C2 |
| A plan that Agora changed waits for me to agree it. What success means, when an agent or council wrote it, waits for my approval on the Plan. | D14, C22 |
| When every subtask is accepted, Agora asks me to confirm the task. | P4 |
| Join the parts shows the agents' suggestions to agree or change, and the accepted parts. Check the whole shows each line of what success means with its result and what was run, and where the checker disagrees. | P7, P6, P3 |

## Decided by the person on closing the partly shown stories (2026-12-08)

Each was merged into a screen that already exists; no screen was added.

| Decision | Stories |
|---|---|
| When more agents join Understanding, its Councils card holds one council, where each said the idea back and it says how many points they share and differ on. | U15, U16 |
| The understanding's discussion log is a file beside the understanding in the Repo. | U17 |
| A file's menu has Source, which opens the discussion the file came from. The file menu is grouped: History (Source), Reuse (Copy), Remove (Delete). | D26 |
| The Repo's toolbar keeps Add files, New file, and Download. Everything else is in one grouped menu: Branch (switch, new), Repo (push, force push, fork), Roll back (soft, hard). | D10, D36, D38 |
| Each ID card on the canvas says why the member sits, and has a menu with Run, Reuse, and Remove. It has no Restore or Fork. | C3, C4 |
| The summarizer's ID card says what it may do and leads to its prompt. | C8 |
| A seat that is not linked shows a warning beside the canvas. | C25 |
| A conversation only I am in shows "No one received this" under each message. | C13 |
| A council's discussion and an agent's conversation have a Path menu to switch between forks. | D36 |
| In the plan, the Who of a task is a menu: another agent, a new agent, or a new council. | D15 |
| Settings show provider, model, and effort, with the levels the chosen model offers. Claude, OpenAI, and Gemini models come first. Speed and time limits are gone, on the project and on the task. | D34, D16, D54 |
| Restoring a row to an earlier point asks which point: its start, or the end of a task in it. | U18 |
| A deleted item goes back exactly where it was; Agora keeps its path and place. I choose to replace what was made in its place since, which moves to Deleted, or to fork a new path. This changes the earlier line that a restored item always returns as a new path. | D29 |

## Decided by the person on who works on a subtask (2026-12-08)

| Decision | Stories |
|---|---|
| Who works on something is set on the subtask, not on the task. Beside the name on a subtask's row a Change link opens a small window: choose another agent or council, or a new agent, or a new council. | D15, D44 |
| D56 is merged into D15. | D15 |
| On the plan, each task shows how many agents and councils work on it. Choosing the number opens the task's subtasks with the number on each. It cannot be changed there. | D14 |

## Decided by the person before the build (2026-12-09)

| Decision | Stories |
|---|---|
| Agents keep working when the browser is closed. | D7, D47 |
| For now the data is kept on the person's own computer. | D8, D32 |
| Agora runs on the person's own computer and keeps working there. The person's phone is a window onto it, on the home network in the first version; reaching it from outside the home is wanted and comes after. A new device types a code, shown on the computer, once before it can open Agora. The page inside Claude that needs no key waits. | D1 |
| For now there is no sign-in. Agora has one default user, who owns every project. Sharing a project, and what an editor and a viewer see, wait until there is more than one user. | D3, D4, D37 |
| No model is fixed in Agora. The models and each model's effort levels are fetched from the provider: the first time by itself, then when Refresh models is pressed. A project keeps the exact version it started with. Effort starts on Medium where the model has it. | U1, D34 |
| Pause lets a call in flight finish and keeps its answer. Stop throws the call in flight away, leaves no trace of it, and puts the message it was answering back in the send box. A reply to a paused or stopped agent resumes it, and the levels above it. | D7, D18, D21, D47 |
| A level that reaches its spend limit is paused, marked 'limit reached'; no new call starts there until the owner raises the limit and resumes. A level with no limit of its own counts toward the one above. Money spent is each call's tokens at the price table's prices; the prices come from Claude Code and the owner can edit them. | D6, D16, D33, D34, D54 |
| In any step, agents may read the material, search and open web pages, edit files and run commands, inside the project folder only. An agent working on a subtask says it back first and starts when the owner presses Start the work. A checking agent only looks. A council member can read files and search the web, and edit files and run commands where the owner lets it. Each write and command is shown under its message and in What it made, and committed under its name; what an agent looked up is linked under its message. | U2, U4, D9, D10 |
| An agent's request to add an agent comes with how it would set the new agent up; the owner edits it and approves, and a council of the two is created in the current task, or declines, and the agent goes on alone. | U13, U16 |
| Settings for all projects shows the Claude plan's usage, read through a request Claude Code marks experimental. | D58 |
| Prices come from the page where the provider publishes them (for Claude, its pricing page), read the first time and on Refresh. Cache reads and writes are priced too. A price the owner changes is kept through later refreshes. | D33 |
| A new agent's suggested background is three to five sentences: experience, what it knows well, and how it looks at problems. | U13 |
| Forking a project makes a linked copy of it, a new path, which the Path menu switches to; forking a conversation or a discussion makes a path of it. A path is never a git branch. | C14, D13, D22, D36 |
| In a council, two members hear each other only when they share a conversation, so the canvas and the conversations always agree. A new seat joins the first conversation, so everyone hears everyone until the owner changes it. | C13, C24, C25 |
| A way of discussion is a table that Agora's code runs: for each round who writes, what they are told, whether they see this round's earlier turns and whether names are shown; whether the last round repeats; and what the result is. No model decides who speaks, what a member sees or when the rounds stop. The description members are given is written by code from the table. A member's own prompt never replaces its brief. | C9, C27 |
| Each member has one page with three tabs: Instructions (its own words, which the owner can change or have Agora write), Files (what it can read, given from the computer or the project, to one member or several), and Full prompt (everything it receives, part by part). | C5, C7, D12 |
| Speaking order, the summarizer's place and files belong to a conversation, not to the whole council. The canvas is a grid of members and conversations; one conversation is always selected, and order, files and state are shown for it. | C24, C29, D12 |
| The conversations of a council are separate discussions: each has its own members, speaking order, files, rounds and result, and a member that sits in two is two instances that each read only their own conversation. They share the members' instructions and the way of discussion. A change to one restarts only that one; adding one disturbs none. The council's result is suggested from all of them once all have ended. | C12, C13, C18, C24 |
| Every turn of a council's member has a kind: add, pass or ask. A turn of no kind is a pass. A member that passed is asked again only after a turn of kind add or a message from me. | C11, C12 |
| A council's member, the summarizer, a worker and the agent that says my idea back each keep a session with their provider, so only what is new is sent; Agora's record stays the truth and a fresh session starts when the record changed. Other agents start fresh each time. | Decision |
| On each message an agent wrote I can open what that turn cost: new input, cache written, cache read and output, for the turn and so far. | Decision |
| The setup Agora suggests for a council includes a short name, each member's instructions and a shared prompt. I can have Agora write the shared prompt from my ideas and earlier tasks, and edit it before saving. | C9, C23 |
| Agora keeps one glossary of naming rules with before-and-after examples (app/agora/glossary.md): short ordinary terms of one to three words, the word people already use, no sentences as labels. Its rules are given to every agent, council members included, as rules for names only. | Rules |
| Agora itself runs every council's rounds, the same way, and is shown as Agora: all members write at the same time, Agora collects their questions (at most two per member per round) and the owner answers, the turns are posted in the speaking order, and the next round starts. When no member has anything to add, the rounds stop and wait for the owner, who goes on or ends the discussion; only then does Agora suggest the result. The ways come from a library (C9); the summarizer is a seat the owner can remove (C8). | C8, C10, C12, C28, C29 |
| Every question a member asks is kept for good with its project, council and role, also when these are deleted. The owner's marks (necessary or unnecessary, with a reason) are shown to members of all projects as examples. | C28 |

## Settled by the agent from the features' own words

The person said these were bookkeeping, not product questions. The person can overrule any of them.

| Point | Settled as | From |
|---|---|---|
| U18: keep "seeing which agents were told"? (council 4 to 1 to drop) | Dropped. | 1.8 says agents are told; it does not say the owner sees it. |
| C7 and D12: join them? (council 3 to 2 to keep apart) | Kept as two. | 2.2 is one member's material at the start; 3.4 is the council's inputs at any time. |
| Where choosing checks is numbered | P1 stays under epic 4's opening words. | Epic 4's features section. |
| May I change which agent does a task? | Yes, D15 stays. | 3.5: Agora proposes; the owner may steer anything. |
| Reading each task agent's restatement before it starts | Not a story; readable in D19. | No feature states it; the council voted so. |
| Picking the kinds of visuals before they are drawn | D31 stays. | 3.10 and rule 7. |
| Replacing or removing an API key | D32 stays. | 3.11; four of five members kept it. |
| What other agents send an agent shows in its conversation | Yes, as an acceptance note on D19. | 3.6: the full conversation. |

## Not user stories

| Kind | Items |
|---|---|
| Agent and system acts | choosing the next step closes the current step, creates its result file and its discussion file, opens the new step, and shows it (C21); a pasted step becomes the next step of the project it lands in; a pasted item's agents say their part back against that project's understanding before it runs; an item restored from Deleted goes back exactly where it was, overriding what is there now or forking a new path, as I choose; agents told on reopen (U18); members speak alone first; members end the discussion; the council is disbanded; the discussion is saved in the log and the step's file is created when the step ends (2.8); an agent restates its task, readable in D19 (question 13) |
| Rules | agents may not steer each other; no check runs unless chosen; a council's members do not carry out the work it decided (2.8); an edit to a council's setup while it runs stops and restarts that round; going back to a step is done by overriding or by forking, and nothing else; a council can be paused on its own, and pausing its step or task pauses it too; restoring an item restores what it depends on, not what depends on it; a pasted item is at most in the state it had where it was copied; Agora passes the turn in every council, with or without a summarizer (C8) |
| Definitions | on every level the overview holds the cards that are the work itself, and the main card leads down a level and carries the count of what waits on me; the level's files, visuals, past (history and deleted), and settings are behind the three-dot button in the top bar; a level shows its own things and everything below it; all projects is only the list; the levels are all projects, project, step, task or council, agent; Understanding is the first step of every project; several agents working out the understanding are a council (1.6); an agent reused elsewhere is a separate agent with its own context; a project's paths are separate from its repo's branches; each thing lives at one level and the levels above show it rolled up (files in the project, success in the step and its part in each task, proof in the task and the whole-check in the step) |
| Qualities | short first, expandable; no notifications; words unchanged |
| Acceptance notes | pause and stop act between model calls, and a call in flight is finished or cancelled visibly; "words unchanged" means the stored text is what the model returned; the settings of C4 to C9 are made on the council's canvas (C23); D19's conversation includes what other agents sent it; D35: only the failing agent waits |

## The checks (agreed by all five, and applied to the council's 78)

| # | Check | Proposed by |
|---|---|---|
| K1 | Every clause of every feature 1.1 to 4.4 maps to a story or to "Not user stories", and every feature has at least one story. | RE, MA, G, SE |
| K2 | Each story has one user (O or V), one action or one set of controls on one object, and one why; no agent is the subject. | RE, MA, G, SE |
| K3 | No action on the same object appears twice; an action that several features share is written once and carries every feature number. | RE, MA, G, SE |
| K4 | The "so that" names a gain, not the action said again. | RE, D |
| K5 | Nothing goes beyond the features' words unless it is marked `*` and asked as a question for the person. | RE, MA, G |
| K6 | Each story can be shown done by tests written from it alone; the tests are not written into this list. | SE |
| K7 | One diagram per epic whose story ids match its table, plus one overall path. | RE, G, D |
| K8 | Every "yes" cell of epic 3's action grid maps to a story. | MA |
| K9 | Every `*` has a matching question for the person, and every such question names the story it would change. | G |
| K10 | Every id named in the diagrams and side tables exists in the list. | G |
| K11 | Each story is one line of about 25 words or fewer, starting with the user's verb. | D (reworded by G and SE, agreed by all five) |
| K12 | No story settles a question still open for the person; where one leans one way, it is marked `*` and points to the question. | RE |

The person's edits and decisions came after the council's checks. The agent ran the 12 checks over them on 2026-12-07 and applied the fixes the person chose. The stories changed or added on 2026-12-08 (U18, C21, D5, D13, D22, D23, D27 to D29, D43, D47 to D52) have not been through the checks. By the person's choice, D10 stays one story with four actions, D4 and D37 keep the permissions and the editor's limits inside the story, and the stories longer than about 25 words were not shortened (C24, C27, D31, D35, D36, D38, D39, D42, D43, D45).
