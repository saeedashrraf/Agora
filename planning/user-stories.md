# Agora: user stories

Status: written by a council of five members (RE requirements engineering, MA multi-agent systems, G the grounder, D a bold creative designer, SE a software engineer) over eight rounds on 2026-12-07, with RE holding the pen, then edited by the person (D3, D4, D33). The two split points and the questions below are not yet decided by the person. The features are in [epics.md](epics.md).

 Every story is from all five round-1 lists, except that D32's replace and remove part comes from four (RE, MA, SE, D).
The user is **O**, the project owner, unless **V** (someone O lets see a project) is marked. Each story reads *I [do], so that [why]*. An action shared by several features is written once and carries all their numbers.
`*` marks a reading the features do not state. Each one has a question for the person below.

## The owner's path

```mermaid
flowchart LR
  U1[U1-U2 idea] --> U3[U3-U5 say-back]
  U3 --> U6[U6-U16 respond, ask, answer, agents] --> U3
  U3 --> U17[U17 confirm] --> C21[C21-C22 next step]
  C21 -->|needs a decision| C1[C1-C20 council] --> C21
  C21 --> D14[D14-D18 plan, tasks] --> P1[P1-P6 proof] --> D14
  W[D23-D24 waiting on me] -.-> U3 & C1 & D14
  U17 -.->|U18 reopen| U3
  C1 & D14 --> A[D19-D22 agents]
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
| U18 | 1.8 | Reopen a confirmed understanding, keeping the earlier version and seeing which agents were told*, so nobody builds on the old one. |

## 2. Councils

```mermaid
flowchart LR
  C1[C1-C2 call] --> C3[C3-C9 seats, way] --> C10[C10-C12 discuss]
  C10 <--> C13[C13-C14 step in]
  C10 --> C15[C15-C17 outcome] --> C18[C18-C19 decide]
  C18 --> C20[C20 call again] -.-> C1
  C18 --> C21[C21-C22 next step]
```

| id | feature(s) | story |
|---|---|---|
| C1 | 2.1 | Call a council on a question inside a project, with the files that matter, so a decision is argued before it is made. |
| C2 | 2.1, 2.8, 3.7 | Approve or decline an agent's request to call a council or to call one again*, so councils sit only when I agree. |
| C3 | 2.2 | See the recommended seats, each with its background and reason, so I know why each member sits. |
| C4 | 2.2, 3.4 | Add, remove, or change a seat, before or during the council, so it has the views I want. |
| C5 | 2.2, 2.5, 3.4, 3.6 | Set or edit any agent's system prompt and setup, so it works as I intend. |
| C6 | 2.2, 3.6 | Choose an agent's provider, model, and reasoning effort, and change them mid-conversation, so each runs on what fits. |
| C7 | 2.2 | See exactly what each member is given and add more at the start, so nothing reaches a member unseen. |
| C8 | 2.2 | See the moderator as a non-voting seat, with its prompt and what it may do, so I can check it only passes the turn. |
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
| C21 | 2.9 | Pick, change, or send to a council one of at least two next-step options, each with reason and known end, so I choose, not drift. |
| C22 | 2.9, 3.5 | Define what success means for a step or task, or review one an agent or council defined*, so its end can be checked. |

## 3. The dashboard

```mermaid
flowchart TD
  D1[D1-D4 all projects] --> D5[D5-D7 project]
  D5 --> D8[D8-D10 files]
  D5 --> D11[D11-D13 council]
  D5 --> D14[D14-D18 task]
  D11 --> D19[D19-D22 agent]
  D14 --> D19
  D5 -.-> D23[D23-D24 waiting on me]
  D5 -.-> D25[D25-D26 history]
  D5 -.-> D27[D27-D30 delete, copy]
  D5 -.-> D31[D31 visuals]
  D1 -.-> D32[D32-D33 settings]
```

| id | feature(s) | story |
|---|---|---|
| D1 | 3.1 | See all my projects, running or completed, and step into one, so I start from the whole picture. |
| D2 | 3.1 | Import a project from a repo or a folder, so agents start from what I already have. |
| D3 | 3.1 | Choose who else can open a project and with which permission, editor or viewer, so others can follow it without me sending files. |
| D4 | 3.1 | **V:** open a project shared with me, so I can follow the work. Permissions are owner, editor, or viewer. |
| D5 | 3.2 | See a project's current step, councils, tasks, and what is done and left, so I know where it stands. |
| D6 | 3.2, 3.5, 3.6 | See what a project, task, or agent has spent against its limits, so nothing overruns unseen. |
| D7 | 3.2 | Pause, resume, or stop a project, acting on every agent in it, so nothing keeps running or spending. |
| D8 | 3.3 | See and open the documents and files of a project and of each step, so I can check what agents produced. |
| D9 | 3.3 | Edit, add, or create files in a project, so agents work from my version. |
| D10 | 3.3 | Get results out as files or to a repo, so I can use them outside Agora. |
| D11 | 3.4 | Stop a council and resume it later, so a council going wrong costs nothing more while I look. |
| D12 | 3.4 | Edit a council's inputs, so it works from the right material. |
| D13 | 3.4 | Restore a council and all its agents to an earlier step, overwriting or forking, so I can retry from before it went wrong. |
| D14 | 3.5 | Agree the plan, the step split into tasks with measurable ends, before work starts, so nothing runs ahead. |
| D15 | 3.5 | Accept or change* which agent does which task, so each agent has its own part. |
| D16 | 3.5 | Set a task's cost, speed, and time limits, so it stays within what I allow. |
| D17 | 3.5 | See a task's progress and the agents doing it, so I know how far it is. |
| D18 | 3.5 | Pause, resume, or stop a task, acting on every agent in it, so one piece of work halts without stopping the project. |
| D19 | 2.5, 3.6 | See any agent's setup, prompts, state, current work, full conversation, and outputs, so nothing about it is a black box. |
| D20 | 2.5, 3.6 | Message, redirect, or tell any agent what to say, council members included, so I steer it directly. |
| D21 | 3.6 | Pause, stop, or resume one agent, so I correct it without stopping the rest. |
| D22 | 3.6 | Restore one agent's conversation to an earlier step, overwriting or forking, so I undo its wrong turn and keep the others' work. |
| D23 | 3.7 | See everything waiting on me and what each item blocks, so I answer the most blocking first. (Items are answered by U12, U13, C2.) |
| D24 | 3.7 | Generate a suggested answer, clarification, or diagram of a waiting item, so I see quickly what it needs. |
| D25 | 2.8, 3.8 | Browse completed tasks and disbanded councils in the same levels as live ones, with their context, so past work is found the same way. |
| D26 | 3.8 | Go from anything decided or built to the discussion behind it, so I can see why. |
| D27 | 3.9 | Delete a project, council, agent, task, or file after a warning that everything inside goes too, so I clear what I don't need safely. |
| D28 | 3.9 | Copy a project, council, agent, task, or file, so I can try a variant without touching the original. |
| D29 | 3.9 | Restore an item from the Deleted folder, laid out like the living view, so a delete costs nothing if I was wrong. |
| D30 | 3.9 | Remove an item from Deleted for good, conversations included, so nothing of it is kept or used again. |
| D31 | 3.10 | Open the visuals tab in any part and pick which kinds are drawn*, so I see that part at a glance. |
| D32 | 3.11 | Connect a model provider with its API key, and replace or remove the key*, so agents run on providers I control. |
| D33 | 3.11 | Tune how each model's dollar cost is calculated, from its provider's pricing and the tokens each call spent, so the spend I see is right. |

## 4. Proof

```mermaid
flowchart LR
  P1[P1 choose checks] --> P2[P2 evidence] --> P3[P3 second eyes] --> K{confirm?}
  K -- yes P4 --> J[join] --> P6[P6 whole checked]
  K -- no --> P5[P5 back with reason] --> P2
```

| id | feature(s) | story |
|---|---|---|
| P1 | 4* | Approve, change, or decline the checks Agora recommends for a task or step, with reasons, so only checks I chose run. |
| P2 | 4.1 | Read a finished task's evidence, what was checked against success and what was run or looked at, so I see why it is right. |
| P3 | 4.2 | See what the checking agent found and where it disagrees with the agent that did the work, so I don't rely on one agent's word. |
| P4 | 4.3 | Confirm a finished part before it is joined, so only parts I accepted are combined. |
| P5 | 4.3 | Reject a part with my reason, so it goes back knowing what to fix. |
| P6 | 4.4 | See the joined whole checked against what success means for the step, so I know the parts work together. |

**Total: 79 stories** (U 18, C 22, D 33, P 6). The council agreed 78; D33 was added by the person, who also set the three permissions in D3 and D4.



## Epic 3 action grid: each "yes" cell and its story (MA)

| | See | Pause, resume | Stop | Edit | Delete, copy |
|---|---|---|---|---|---|
| Project | D5 | D7 | D7 | – | D27, D28 |
| Council | C11 | D11 (resume only) | D11 | C4, D12 | D27, D28 |
| Task | D17 | D18 | D18 | – | D27, D28 |
| Agent | D19 | D21 | D21 | C5, C6 | D27, D28 |
| Files | D8 | – | – | D9 | D27, D28 |

## For the person: two points the council split on

Both stories stay as they were in round 7 until you decide.

**1. U18 (reopen): take "seeing which agents were told" out of the story?** Four for, one against.

| Member | Vote | Reason, in their words |
|---|---|---|
| MA | Yes, RE's wording: "Reopen a confirmed understanding, keeping the earlier version, so I can change course without losing it". | "That passes K2 (one action) and K12 (nothing settled before the person answers), and drops the `*`." |
| G | Yes, RE's wording. | "1.8 says agents are told, not that I see it. Left out, the story is one action and settles nothing." |
| D | Yes, RE's wording. | "U18 holds two actions today, so it fails K2, and question 12 already holds the second one." |
| SE | Yes, RE's wording. | "It fixes K2 (two actions) and takes a `*` out of a story (K12). MA's split can follow if the person answers yes." |
| RE | No, leave U18 until question 12 is answered. | "Its second action is already marked `*` and tied to question 12, so splitting it now would decide for the person." |

**2. C7 and D12: join them?** Three keep them apart, two would join them.

| Member | Vote | Reason, in their words |
|---|---|---|
| MA | Join: C7 becomes "See exactly what each member is given…", D12 becomes "Add to or edit a council's inputs, at the start or while it runs…" (2.2, 3.4). | "It is one action at two times, so K3 favors one story." |
| SE | Join, as MA. | "Adding to one member's material is already C5 (setup), and adding to the council's is D12. Keeping 'add more' in C7 writes the same action twice (K3)." |
| G | Keep two. | "They come from two clauses: 2.2 is one member, at the start ('add more at the start'); 3.4 is the council's inputs, at any time ('edit its inputs')." |
| D | Keep two (withdrew the merge). | "C7 is one member's material at the start, D12 is the council's inputs while it runs." |
| RE | Keep two. | "They differ in object and time: C7 is what one member is given at the start, D12 is the council's question and files while it runs." |

## Questions for the person

| # | Question | Raised by | Story it would change |
|---|---|---|---|
| 1 | The person set three permissions: owner, editor, viewer. What may an editor do that a viewer may not? | all, then the person's edit | D3, D4 |
| 2 | Who sets a project's limits? Only task limits are set (3.5), yet project spend is shown (3.2). | RE, SE | D6 |
| 3 | Who agrees how finished parts are joined (rule 11), before P6? | RE, SE | P4-P6 |
| 4 | Choosing checks has no feature number: label it 4, put it under 4.1, or give it a number? | all | P1* |
| 5 | A success definition written by an agent or council: do I approve it, or only review it? | G | C22* |
| 6 | When a working agent calls a council again (2.8), do I approve it, as in 2.1? | G | C2* |
| 7 | Show provider errors (bad key, rate limit, outage) under Waiting on me, with retry or switch model? MA recommends yes. | SE, MA | D23 |
| 8 | After a fork, can I compare or switch between branches? MA says not now. | MA, SE | D13, D22 |
| 9 | Should what other agents send an agent show in its conversation? MA recommends yes. | MA, SE | D19 |
| 10 | API keys: replace, remove, and "see whether it works", beyond "connect"? | G (RE, MA, SE, D keep them) | D32* |
| 11 | May I change which agent Agora proposes for a task, or only agree the plan? | G | D15* |
| 12 | Do I see which agents were told when an understanding is reopened? | G | U18* |
| 13 | Do I read each task agent's restatement of its part before it starts, as I do a joining agent's say-back (U15)? | MA, G, RE | D15 |
| 14 | In the visuals tab, do I pick the kinds before they are drawn (rule 7)? | D, SE, MA, G | D31* |

## Not user stories

| Kind | Items |
|---|---|
| Agent and system acts | agents told on reopen (U18); members speak alone first; members end the discussion; the council is disbanded; the discussion is saved in the log and the step's file is created when the step ends (2.8); an agent restates its task, readable in D19 (question 13) |
| Rules | agents may not steer each other; no check runs unless chosen; a council's members do not carry out the work it decided (2.8) |
| Definitions | several agents working out the understanding are a council (1.6) |
| Qualities | short first, expandable; no notifications; words unchanged |
| Acceptance notes | pause and stop act between model calls, and a call in flight is finished or cancelled visibly; "words unchanged" means the stored text is what the model returned; U5: after a reopen, "new" is measured against the confirmed version |
| Waiting on question 9 | D19's conversation includes what other agents sent it |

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

Two checks are held up by the split points. U18 passes K2 only if you take split point 1 the four members' way. C7 and D12 pass K3 or not depending on how split point 2 is read.

The person's edits (D3, D4, D33) were made after the checks and have not been through them.
