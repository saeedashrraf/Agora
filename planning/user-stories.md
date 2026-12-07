# Agora: user stories

Status: written by a council of five members (RE requirements engineering, MA multi-agent systems, G the grounder, D a bold creative designer, SE a software engineer) over eight rounds on 2026-12-07, with RE holding the pen, then edited by the person (D3, D4, D33). The person then decided the product questions, and the agent settled the remaining points from the features' own words; both are listed below. No question is open. The features are in [epics.md](epics.md).

 Every story is from all five round-1 lists, except that D32's replace and remove part comes from four (RE, MA, SE, D).
The user is **O**, the project owner, unless **V** (a viewer) or **E** (an editor) is marked; O gives both their permission. Each story reads *I [do], so that [why]*. An action shared by several features is written once and carries all their numbers.

The screens and their levels are drawn in [screen-map.md](screen-map.md).

## The owner's path

```mermaid
flowchart LR
  D1[D1-D2 projects] --> U1[U1-U2 idea] --> U3[U3-U5 say-back]
  D1 --> S[D3, D32-D34 settings]
  U3 --> U6[U6-U16 respond, ask, answer, agents] --> U3
  U3 --> U17[U17 confirm] --> C21[C21-C22 next step]
  C21 -->|needs a decision| C1[C1-C20, C23-C27 council] --> C21
  C21 --> D14[D14-D18 plan, tasks] --> P1[P1-P6 proof] --> D14
  W[D23-D24 waiting on me] -.-> U3 & C1 & D14
  U17 -.->|U18 reopen a step| U3
  C1 & D14 --> A[D19-D22 agents]
  V[D31, D40-D48 visuals] -.-> C1 & D14 & A
```

## 1. Understanding

```mermaid
flowchart LR
  U1[U1-U2 idea] --> U3[U3-U5 say-back]
  U3 --> R{right?}
  R -- no --> U6[U6-U9 respond] --> U3
  R -- no --> U10[U10-U11 ask more] --> U3
  R -- no --> U12[U12 answer] --> U3
  R -- no --> U13[U13-U16 more agents] --> U3
  R -- yes --> U17[U17 confirm] -.later.-> U18[U18 reopen] --> U3
```

| id | feature(s) | story |
|---|---|---|
| U1 | 1.1, 3.1 | Start a new project by typing a rough idea, so I need no finished goal first. |
| U2 | 1.1 | Attach files, links, or an imported project to the idea, so the agent works from my material. |
| U3 | 1.2 | Read the say-back with what I said kept apart from what it guessed, so I catch its assumptions. |
| U4 | 1.2 | See what it looked up and open each source, so I can check its reading. |
| U5 | 1.2 | See what is new since the last say-back, so I reread only the changes. |
| U6 | 1.3 | Comment on one part of the say-back, so my correction lands only there. |
| U7 | 1.3 | Reply to the say-back as a whole, so I can redirect it at once. |
| U8 | 1.3 | Edit the say-back text directly, so fixing it is faster than explaining. |
| U9 | 1.3 | Add material during the loop, so the next say-back uses what I forgot. |
| U10 | 1.4 | Ask it to expand one part, so I get detail only where I want it. |
| U11 | 1.4 | Ask for a diagram, picking a suggested kind or naming my own, so I see the idea my way. |
| U12 | 1.5, 2.5, 3.7 | Answer an agent's question where it waits, by an option or my own words, so gaps are filled by me, not guessed. |
| U13 | 1.6, 3.5, 3.7 | Approve or decline a request to add an agent, seeing its job and reason, so agents join only when needed. |
| U14 | 1.6 | Add one or more agents myself, so I bring in a view I know is missing. |
| U15 | 1.6 | Read each joining agent's say-back before it takes part, so I know it understood the same thing. |
| U16 | 1.6 | See where the agents' understandings differ and what they share, so I settle differences before confirming. |
| U17 | 1.7, 3.3 | Confirm the understanding and find it saved with its discussion log, so work starts from what I confirmed. |
| U18 | 1.8, 3.2 | Reopen any step, Understanding included, from a point I choose, after a warning that what came after it moves to Deleted, so I can change course. |

## 2. Councils

```mermaid
flowchart LR
  C1[C1-C2 call] --> C3[C3-C9, C23-C27 seats, way, canvas] --> C10[C10-C12 discuss]
  C10 <--> C13[C13-C14 step in]
  C10 --> C15[C15-C17 outcome] --> C18[C18-C19 decide]
  C18 --> C20[C20 call again] -.-> C1
  C18 --> C21[C21-C22 next step]
```

| id | feature(s) | story |
|---|---|---|
| C1 | 2.1 | Call a council on a question inside a project, with the files that matter, so a decision is argued before it is made. |
| C2 | 2.1, 2.8, 3.7 | Approve or decline an agent's request to call a council or to call one again, so councils sit only when I agree. |
| C3 | 2.2 | See the recommended seats, each with its background and reason, so I know why each member sits. |
| C4 | 2.2, 3.4 | Add, remove, or change a seat, before or during the council, so it has the views I want. |
| C5 | 2.2, 2.5, 3.4, 3.6 | Set or edit any agent's system prompt and setup, so it works as I intend. |
| C6 | 2.2, 3.6 | Choose an agent's provider, model, and reasoning effort, and change them mid-conversation, so each runs on what fits. |
| C7 | 2.2 | See exactly what each member is given and add more at the start, so nothing reaches a member unseen. |
| C8 | 2.2 | See the moderator, where the council has one, as a non-voting seat, with its prompt and what it may do, so I can check it only passes the turn. |
| C9 | 2.3 | See the recommended way of discussing with its reason, and pick, change, or combine ways, so the format fits the question. |
| C10 | 2.4 | Read each member's first turn, written alone, so I see their views before they influence each other. |
| C11 | 2.4, 3.4 | Follow the full discussion live, every member's words unchanged, so nothing is summarized away. |
| C12 | 2.4 | End the discussion or ask for another round, so it neither stops short nor runs on. |
| C13 | 2.5 | Speak in the discussion, so my view reaches every member. |
| C14 | 2.5 | Edit a member's history or earlier output, so a wrong premise does not carry on; an edited output restarts the round. |
| C15 | 2.6 | See short what they agree on, where they differ, and their open questions, each with who raised it, so I decide quickly. |
| C16 | 2.6 | Go from any point to the member's own words, so I can check it was not reworded. |
| C17 | 2.6 | Edit a point before deciding it, so it says what I mean. |
| C18 | 2.7 | Accept, reject, or put each point my own way, so every decision is mine. |
| C19 | 2.7 | See each vote and its reason when members are split, so I decide knowing both sides. |
| C20 | 2.8 | Call a council again with same or fresh members, with or without the earlier outcome, so the old answer weighs only as I choose. |
| C21 | 2.9 | In a step's view, pick, change, or send to a council one of at least two next-step options, each with reason and known end, so I choose, not drift. |
| C22 | 2.9, 3.5 | Define what success means for a step or task, or approve one an agent or council defined, so its end can be checked. |
| C23 | 2.2, 2.3 | See a council as a canvas of seats, files, and links, opening on Agora's recommended setup, so I shape it by seeing it. |
| C24 | 2.3 | Choose which members hear which, by adding or cutting links on the canvas, with everyone hearing everyone unless I change it, so the discussion flows as I intend. |
| C25 | 2.2 | See a warning when a setup leaves a member unheard or hearing nobody, so I don't run a council that cannot work. |
| C26 | 2.2, 2.8 | Save a council's setup and use it again, in this project or another, so I don't rebuild it. |
| C27 | 2.2 | Give a council a shared prompt that every member receives on top of its own, so they all start from the same brief, with or without a moderator. |

## 3. The dashboard

```mermaid
flowchart TD
  D1[D1-D4, D37 all projects] --> D5[D5-D7, D36, D38, D49-D52 project and steps]
  D5 --> D8[D8-D10 files]
  D5 --> D11[D11-D13 council]
  D5 --> D14[D14-D18 task]
  D11 --> D19[D19-D22, D35 agent]
  D14 --> D19
  D5 --> D23[D23-D24 waiting on me]
  D1 -.-> D39[D39 waiting count]
  D5 -.-> D25[D25-D26 history]
  D5 -.-> D27[D27-D30 delete, copy]
  D5 -.-> D31[D31, D40-D48 visuals]
  D5 --> D32[D3, D32-D34 settings]
```

| id | feature(s) | story |
|---|---|---|
| D1 | 3.1 | See all my projects, running or completed, and step into one, so I start from the whole picture. |
| D2 | 3.1 | Import a project from a repo or a folder, so agents start from what I already have. |
| D3 | 3.1, 3.11 | Choose who else can open a project and with which permission, editor or viewer, so others can follow it without me sending files. |
| D4 | 3.1 | **V:** open a project shared with me, so I can follow the work. Permissions are owner, editor, or viewer. |
| D5 | 3.2 | See a project's steps, on one path or several, with the current step and what is done and left, so I know where it stands. |
| D6 | 3.2, 3.5, 3.6 | See what a project, task, or agent has spent against its limits, so nothing overruns unseen. |
| D7 | 3.2 | Pause, resume, or stop a project, acting on every agent in it, so nothing keeps running or spending. |
| D8 | 3.3 | See and open the documents and files of a project and of each step, so I can check what agents produced. |
| D9 | 3.3 | Edit, add, or create files in a project, so agents work from my version. |
| D10 | 3.1, 3.3 | Download a project's files or repo, push results to a repo (force push when I choose, after a warning), or fork the repo, so I can use the work outside Agora. |
| D11 | 3.4 | Stop a council and resume it later, so a council going wrong costs nothing more while I look. |
| D12 | 3.4 | Edit a council's inputs, so it works from the right material. |
| D13 | 3.4 | Restore a council and all its agents to an earlier point, overwriting or forking, so I can retry from before it went wrong. |
| D14 | 3.5 | Agree the plan, the step split into tasks with measurable ends, before work starts, so nothing runs ahead. |
| D15 | 3.5 | Accept or change which agent does which task, so each agent has its own part. |
| D16 | 3.5 | Set a task's own cost, speed, and time limits, overriding the project's, so it stays within what I allow. |
| D17 | 3.5 | See a task's progress, so I know how far it is. |
| D18 | 3.5 | Pause, resume, or stop a task, acting on every agent in it, so one piece of work halts without stopping the project. |
| D19 | 2.5, 3.6 | See any agent's setup, prompts, state, current work, and full conversation, so nothing about it is a black box. |
| D20 | 2.5, 3.6 | Message, redirect, or tell any agent what to say, council members included, so I steer it directly. |
| D21 | 3.6 | Pause, stop, or resume one agent, so I correct it without stopping the rest. |
| D22 | 3.6 | Restore one agent's conversation to an earlier point, overwriting or forking, so I undo its wrong turn and keep the others' work. |
| D23 | 3.7 | See everything waiting on me in a project and what each item blocks, so I answer the most blocking first. (Items are answered by U12, U13, C2.) |
| D24 | 3.7 | Generate a suggested answer, clarification, or diagram of a waiting item, so I see quickly what it needs. |
| D25 | 2.8, 3.8 | Browse completed tasks and disbanded councils in the same levels as live ones, with their context, so past work is found the same way. |
| D26 | 3.8 | Go from anything decided or built to the discussion behind it, so I can see why. |
| D27 | 3.9 | Delete a project, step, council, agent, task, or file after a warning that everything inside goes too, so I clear what I don't need safely. |
| D28 | 3.9 | Copy a project, step, council, agent, task, or file and paste it where it fits, in this project or another, so I reuse it without touching the original. |
| D29 | 3.9 | Restore an item from the Deleted folder, laid out like the living view, together with what it depends on, so a delete costs nothing if I was wrong. |
| D30 | 3.9 | Remove an item from Deleted for good, conversations included, so nothing of it is kept or used again. |
| D31 | 3.10 | Open the visuals of the level I am in, all projects, a project, a council, a task, or an agent, so I see that part at a glance. |
| D32 | 3.11 | Connect a model provider to a project with its API key, and replace or remove the key, so agents run on providers I control. |
| D33 | 3.11 | Tune, per project, how each model's dollar cost is calculated, from its provider's pricing and the tokens each call spent, so the spend I see is right. |
| D34 | 3.2, 3.11 | Set a project's cost, speed, and time limits, so every task works within them unless I give it its own. |
| D35 | 3.6 | See a small failure mark on an agent that hit a provider error, while the rest of the work carries on, so I notice without being stopped. |
| D36 | 3.1, 3.4, 3.6 | Switch between branches, of a project's repo or of a forked council or agent, and create new ones, so I can work on variants side by side. |
| D37 | 3.1 | **E:** edit a shared project's files and documents and talk to single agents, so I can help without being able to delete the project or start a council. |
| D38 | 3.3 | Roll back changes in a project's repo, by a soft reset that keeps the changes or a hard reset that discards them after a warning, so I can undo work that went wrong. |
| D39 | 3.1, 3.7 | See on each project in the list how many items wait on me, and expand the count to that project's list, so I know where I am needed without stepping in. |
| D40 | 3.10 | See an agent's conversation drawn as a tree, with restore points and forks as branches, so I see where it diverged. |
| D41 | 2.5, 3.10 | See what an agent produced, its outputs and the files it changed, in one view, so I judge its work without reading the conversation. |
| D42 | 3.10 | See a council's main ideas and votes on one timeline, and go from it to a vote (C19) or to the member's words (C16), so I follow how the discussion moved. |
| D43 | 3.10 | See spend split by project across all projects, by council and task in a project, and by member in a council, so I see where the money goes. |
| D44 | 3.5, 3.10 | See which agent holds which part of a task, so I know whom to ask about what. |
| D45 | 3.10 | See the requirements agreed when the task was defined (D14, C22) as a checklist ticked as they are met, and go from an item to its agent (D19, D20), so I know what is left. |
| D46 | 3.10 | See a project's steps, councils, and tasks drawn as one map and open any of them from it, so I find my way by the picture. |
| D47 | 3.10 | See a project's steps on a timeline, each with the decision that ended it, so I see how it got here. |
| D48 | 3.10 | Find the diagrams made while the understanding was worked out, so I can return to them. |
| D49 | 3.2 | Pause, resume, or stop a step, acting on every task, council, and agent in it, so one stage of the work halts without stopping the project. |
| D50 | 3.2 | Open a step and see its plan, what success means, its tasks, its councils, and its files, so I work on one stage at a time. |
| D51 | 3.2 | Fork a new path from a point in any step, leaving the original path untouched, so two versions of the project run side by side. |
| D52 | 3.2 | Switch between a project's paths, so I can work on either version. |
| D53 | 3.9 | Choose, when pasting, whether an item comes as it stood or as its setup only, so it arrives finished or ready to run. |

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
| P3 | 4.2 | See what the checking agent found and where it disagrees with the agent that did the work, so I don't rely on one agent's word. |
| P4 | 4.3 | Confirm a finished part before it is joined, so only parts I accepted are combined. |
| P5 | 4.3 | Reject a part with my reason, so it goes back knowing what to fix. |
| P7 | 4.4 | Agree how finished parts are joined, from what the agents suggest, before they are joined, so the whole is put together my way. |
| P6 | 4.4 | See the joined whole checked against what success means for the step, so I know the parts work together. |

**Total: 105 stories** (U 18, C 27, D 53, P 7). The council agreed 78. D33 to D53, C23 to C27, and P7 come from the person, who also set the three permissions in D3 and D4.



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
| What visuals show was defined bottom up, so no level repeats the one below: agent, then council and task, then project, then all projects. Spend per member is its own tab. | D31, D40 to D48 |
| A council is set up and edited on a canvas with a side panel, like the components panel of a diagram editor: seats, prompts, the moderator, files linked to seats, and who hears whom. It opens with Agora's recommendation. An edit while the council runs stops and restarts that round. Odd setups warn. A setup can be saved and reused. How it works on small screens is a matter for building, not for now. | C23, C24, C25, C26 |
| A council may have no moderator. Besides the moderator's prompt there is a shared prompt every member receives. | C8, C27 |
| A task's requirements are those discussed and agreed when the task is defined. | D45 |
| A project's main screen (D5) and its map (D47) are two views of the same thing; what each shows is decided with the wireframes. | D5, D46 |
| With no moderator, how the turn passes is defined in the initial setup prompt. | C27 |
| How finished parts are joined: the agents suggest and I agree. | P7 |
| Downloading and forking a repo are one story with getting results out. Pushing includes a force push. | D10 |
| A force push and a hard reset each warn before they run. | D10, D38 |
| I can roll back changes, with soft and hard resets. The person asked for this in D10; the agent wrote it as its own story because it undoes work and D10 takes work out. | D38 |

## Decided by the person (2026-12-08)

The person and the agent went through the levels of the product against the stories. The stories did not say that a step is opened, and treated reopening, copying, and restoring more narrowly.

| Decision | Stories |
|---|---|
| There are five levels: all projects, project, step, task or council, agent. A step is opened like the others. | D5, D50 |
| Understanding is the default first step of a project. | Definitions |
| Choosing the next step happens in the step's view. It closes the step, creates its two files, creates the new step, and moves to it. | C21 |
| Any step can be reopened from a point I choose. It warns, and what came after moves to Deleted. Or I fork a new path that runs in parallel. | U18, D51, D52 |
| Deleted items can be restored. Restoring step 4 restores step 3 as well; restoring step 3 restores only step 3. A restored item returns as a new path. | D29 |
| A project's paths and its repo's branches are separate. | D36, D52 |
| Copy means copy and paste. A step, council, task, agent, or file can be pasted into another project, as it stood or as setup only, chosen when pasting. A pasted step becomes that project's next step. It is pasted as is, and its agents say their part back first. | D28, D53 |
| A step can be paused, resumed, or stopped. Pausing a step pauses its councils too, although a council cannot be paused on its own. | D49, D11 |
| A reused agent has its own context and is a separate agent. No set of ready agents is kept; copying is enough. | Definitions |
| Proof lives inside the task; the check of the whole lives in the step. | P1 to P6 |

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
| Agent and system acts | choosing the next step closes the current step, creates its result file and its discussion file, opens the new step, and shows it (C21); a pasted step becomes the next step of the project it lands in; a pasted item's agents say their part back against that project's understanding before it runs; an item restored from Deleted returns as a new path, so it does not disturb what replaced it; agents told on reopen (U18); members speak alone first; members end the discussion; the council is disbanded; the discussion is saved in the log and the step's file is created when the step ends (2.8); an agent restates its task, readable in D19 (question 13) |
| Rules | agents may not steer each other; no check runs unless chosen; a council's members do not carry out the work it decided (2.8); an edit to a council's setup while it runs stops and restarts that round; going back to a step is done by overriding or by forking, and nothing else; a council is paused only with its step, never on its own; restoring an item restores what it depends on, not what depends on it; a pasted item is at most in the state it had where it was copied; with no moderator, how the turn passes is defined in the council's shared prompt (C27) |
| Definitions | the levels are all projects, project, step, task or council, agent; Understanding is the first step of every project; several agents working out the understanding are a council (1.6); an agent reused elsewhere is a separate agent with its own context; a project's paths are separate from its repo's branches; each thing lives at one level and the levels above show it rolled up (files in the project, success in the step and its part in each task, proof in the task and the whole-check in the step) |
| Qualities | short first, expandable; no notifications; words unchanged |
| Acceptance notes | pause and stop act between model calls, and a call in flight is finished or cancelled visibly; "words unchanged" means the stored text is what the model returned; the settings of C4 to C9 are made on the council's canvas (C23); U5: after a reopen, "new" is measured against the confirmed version; D19's conversation includes what other agents sent it; D35: only the failing agent waits |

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

The person's edits and decisions came after the council's checks. The agent ran the 12 checks over them on 2026-12-07 and applied the fixes the person chose. The stories changed or added on 2026-12-08 (U18, C21, D5, D13, D22, D27, D28, D29, D49 to D53) have not been through the checks. By the person's choice, D10 stays one story with four actions, D4 and D37 keep the permissions and the editor's limits inside the story, and the stories longer than about 25 words were not shortened (C24, C27, D31, D35, D36, D38, D39, D42, D43, D45).
