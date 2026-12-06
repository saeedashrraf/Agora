# Agora: epics

Status: the eight epics, and the features of Understanding, Councils, and the dashboard, are agreed by the person (2026-12-06). Features of the other five epics (The work, Proof, The record, Models and limits, Projects and access), and all user stories, are not written yet. How this was reached is in [epics-discussion.md](epics-discussion.md).

## The problem

One person wants a piece of work done by several AI agents. Today that goes wrong in four ways:

- Agents act on their own reading: they assume, run ahead, and script each other.
- Agents don't get the right part or the same understanding.
- The person loses sight and control of the work.
- The person can't verify or understand what comes out.

Agora is a web app that answers this by running the agents itself, on the LLMs the person chooses, and by enforcing a way of working: understand first, one agreed step at a time, discuss before deciding, and show why a result is right. The person brings a rough idea and leaves with a result they can see is right, having been able to see into the work and step in at any point.

## What the words mean here

- **Epic:** a big user goal that is also a major part of the system.
- **Feature:** a group of related user stories inside an epic.
- **User story:** one thing a particular user does with the product, and why, written from their side and small enough to build and test. It is not a pain said again as a wish, not a rule, not a quality, and not something an agent should do.

"I" below is the project owner: whoever runs a project.

## The epics

The goal of each epic is agreed. The "how it solves the problem" lines are the agent's drafting from the rules.

### 1. Understanding

**Goal:** get my rough idea understood before anything is built on it.

**How it solves the problem:** nothing starts until an agent has said the idea back and I have confirmed it. What I said is kept apart from what it guessed, and it asks when something is missing.

**Removes:** the agent assumes instead of asking.

#### Features of Understanding

Agreed by the person on 2026-12-06. Understanding happens inside a project in the dashboard. It runs at the start of a project, and again whenever the owner asks for it. The stories are not written yet. In brackets: where each feature shows up on the dashboard.

Before the loop:

- **1.1 Bringing the idea.** Type a rough idea to start. Attach files or links, or point to an imported project. [Started from 4.1; files appear under 4.3.]

The loop, repeating until the owner says it is right:

- **1.2 The say-back.** Read what the agent understood, in its own words. See what I said kept apart from what it guessed, what it looked up and where, and what is new since the last say-back. [Inside the project, 4.2, as its current step, and under 4.7.]
- **1.3 Responding.** Comment on a single part, reply to the whole, edit its text directly, or add more material. [Where the say-back waits, 4.7.]
- **1.4 Asking for more.** Ask it to expand any part. Ask for a diagram: it suggests kinds that fit, and I pick one or name my own. [Diagrams appear in the visuals tab, 4.10.]
- **1.5 Its questions to me.** When something is missing it asks me instead of guessing. Each question comes with options and room for my own answer. [Queued under 4.7.]
- **1.6 Bringing in other agents,** only if needed. An agent can ask for another, with its job and reason, and I approve; I also have a button to add agents myself; it is not limited to one. Each agent that joins says the understanding back before taking part. Several agents working out the understanding are a council (epic 2). I see where they differ as well as what they share. [Requests wait under 4.7; each agent appears under 4.6.]

After the loop:

- **1.7 Confirming.** Say the understanding is right. It is saved as a document of the project, along with the discussion log that shows how it was reached. [4.3; the finished step goes to 4.8.]
- **1.8 Reopening.** Reopen a confirmed understanding later. It goes through the same loop, the earlier version is kept, and agents working from it are told.

Decided against by the person: a status on each part of the say-back; marking generated answers as generated. Not answered, so left as two features: merging 1.3 and 1.4.

### 2. Councils

**Goal:** have each decision argued out by agents who challenge each other, and get their questions and what they agree on.

**How it solves the problem:** decisions are argued by several agents, on different models if I choose, and each one's words reach the others and me unchanged.

**Removes:** an agent scripting other agents; decisions made on one agent's reading.

#### Features of Councils

Agreed by the person on 2026-12-06. Councils happen inside a project in the dashboard. The stories are not written yet.

Set up:

- **2.1 Calling a council.** Start a council on a question or decision, inside a project. Give it the question and the files that matter. An agent can also ask for one, and I approve.
- **2.2 Seats.** Agora recommends who sits, with each seat's background and the reason for it. I add, remove, or change any seat, including each member's system prompt and setup, its model type, and its thinking effort. Each seat shows exactly what its member is given (background, the rules and files, who else is present, what it can and cannot do), and I can add more at the start. The one who runs the discussion is shown too, as a seat without a vote, with its prompt and what it may do.
- **2.3 Way of discussing.** Agora recommends how they discuss, with a reason. I pick it, change it, or combine ways.

Discuss:

- **2.4 The discussion.** Each member speaks once alone before seeing the others. Then the turn goes round, and every member's words reach the others and me unchanged. Members end it when nobody has anything new; I can also end it, or ask for another round.
- **2.5 Stepping in.** See each agent and what it is currently working on, and view its history, its prompt, and its previous outputs. Speak in the discussion, steer a member, or edit any of those. Editing a member's earlier output replaces the original, stops the current round, and starts a new one with the new input. Members can put questions to me, which wait under Waiting on me (4.7).

Outcome:

- **2.6 What they bring me.** What they agree on, where they differ, and their open questions. Each point shows which member raised it and links to that member's own words. Shown short first, as choices I can decide on, each editable.
- **2.7 My decisions.** I decide each point: accept, reject, or put it my own way. If they are split, they vote, and I see each vote and its reason.

Afterwards:

- **2.8 When it is over.** The council is disbanded and moves to History (4.8). Its members do not carry out the work it decided. The discussion is saved in the discussion log, and the step's file is created when the step ends. It can be called again by me, or by an agent doing the work that hits a problem with the decision; each time I choose the same members or fresh ones, and whether the earlier outcome is supplied.

Not adopted by the person: a notice when every seat runs on the same model, because members are given different backgrounds and initial prompts. Proof is about the whole project and is not part of a council's outcome.

### 3. The work

**Goal:** agree each next step from at least two options, each with its reason and a known end. Have the work done by agents that each know their own part, working from a plan I agreed. Approve any agent that is added, with its job and reason.

**How it solves the problem:** each step is chosen from options with reasons. The work is split under a plan, each agent gets its own part and says it back, and nobody joins without my approval.

**Removes:** agents run ahead; splitting is hard; briefs are unclear; no shared understanding.

### 4. The dashboard

**Goal:** the main control center, where I see, answer, steer, or stop everything.

- It starts with all my projects.
- I step into a project to see its current step, the councils running, the tasks under way, and the documents and files of the project and of each step.
- I step into a council to see its agents, or into a task to see its progress.
- For any agent I see its setup, its prompts, and its state.
- I can step into completed tasks and disbanded councils to see what they did and the context they had.
- Everything agents are waiting on me for is answered here, and I can see what is blocked until I do.
- This includes seeing active discussions, stopping them, editing the inputs used for a discussion, and editing the roles.

**How it solves the problem:** one place to see everything by stepping in, to answer what is waiting, and to steer or stop any part, short first and expandable.

**Removes:** can't tell what agents are doing; can't stop or redirect; hard to track the project; walls of text.

#### Features of the dashboard

Agreed by the person on 2026-12-06. A feature is a group of related user stories; the stories are not written yet.

What can be done to each thing:

| | See | Pause, resume | Stop | Edit | Delete, copy |
| --- | --- | --- | --- | --- | --- |
| Project | yes | yes | yes | | yes |
| Council | yes | resume only | yes | yes | yes |
| Task | yes | yes | yes | | yes |
| Agent | yes | yes | yes | yes | yes |
| Files | yes | | | yes | yes |

- **4.1 All projects.** See every project, running or completed, and step into one.
- **4.2 Inside a project.** See its current step, the councils running, the tasks under way, and what is done and left. See what has been spent against its limits. Pause, stop, or resume the project; stopping it stops every agent running in it.
- **4.3 Documents and files.** See, open, edit, and add the documents and files of a project and of each step. Create new files in a project.
- **4.4 Councils: watch and control.** See a council's agents and roles, and the discussion as it happens. See the full conversation between its members. Stop it, and resume it after stopping; there is no pause. Edit its inputs. Edit its roles. Restore the conversation to an earlier step, either overwriting what came after or forking into a new conversation; restoring a council restores all of its agents.
- **4.5 Tasks: watch and control.** See a task's progress and the agents doing it. Pause, stop, or resume it; each applies to every agent in the task. See what it has spent against its limits.
- **4.6 Agents: inspect and control.** See any agent's setup, prompts, and state. See the full conversation with it up to this point, and send it a message. Pause, redirect, stop, or resume it. Restore its conversation to an earlier step, either overwriting what came after or forking into a new conversation; restoring an agent restores only that agent. Choose its model provider, model, and reasoning effort, and change the model mid-conversation, by sending a new message or through those edits. See what it has spent against its limits. The project owner may steer any agent or tell it what to say, council members included; agents may not do that to each other.
- **4.7 Waiting on me.** See everything agents are waiting for me to answer, and answer it. See what is blocked until I do. Generate a suggested answer, a clarification, or a drawing or diagram of what an agent is waiting on, to see quickly what it needs from me. Shown when I look at the dashboard; there are no notifications.
- **4.8 History.** Its own place for completed tasks and disbanded councils, laid out in the same levels as the living ones, showing what they did and the context they had.
- **4.9 Delete or copy.** Delete or copy projects, councils and agents, tasks, and documents and files. Deleting warns first, and deleting a higher level deletes everything inside it. Deleted items go to a Deleted folder that has the same structure inside as the living view. From there each can be restored or, as a second step, removed completely, conversations included.
- **4.10 Visuals.** A visuals tab in every part of the dashboard.

Left out for now by the person: showing what a change affects before making it. Kept for the non-functional requirements: everything shown short first and expandable.

### 5. Proof

**Goal:** know a result is right, and be able to show why. Confirm each finished part before parts are joined.

**How it solves the problem:** each result is checked against what was agreed, with the alternatives that lost on file, and each part is confirmed before it is joined to the rest.

**Removes:** nothing shows the right thing was built; agents clash; the project grows beyond need.

### 6. The record

**Goal:** find out later why anything was decided or built.

**How it solves the problem:** every decision is kept with its reasons and the discussion behind it, so anything can be traced back.

**Removes:** the project becomes a black box.

### 7. Models and limits

**Goal:** use the LLMs I choose, within the cost, speed, and time I set.

**How it solves the problem:** I choose the model for each agent and set the limits for each task, and Agora runs the models itself.

**From:** the person's decisions, not a pain.

### 8. Projects and access

**Goal:** start a project or import one from a repo or a folder, come back to it, browse completed projects, get results out as files or to a repo, and decide who else can see it.

**How it solves the problem:** projects can be started, imported, revisited, exported, and shared on my terms.

**From:** the person's additions, not a pain.

## Left open

- Where a council's roles and inputs are set up: the dashboard holds editing them, as the person wrote; whether setting them up first belongs to Councils was asked and not answered.
- Completed projects appear both in Projects and access (browsing) and at the dashboard's top level. Both were left in.
- The record keeps the history of finished tasks and disbanded councils; the dashboard is where it is looked at. This reading is the agent's.
