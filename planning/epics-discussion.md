# Agora: epics, discussion record

A summary of how the epics in `epics.md` were reached. Written by the agent on 2026-12-06.

## Why this step started

The council had produced 18 user stories. The person rejected them as a rewording of the problem document and said the work was straying. At the person's request the agent realigned on the problem as a software project and on what a user story is; that is recorded at the end of `problem/problem-discussion.md`.

## Settling the words

The agent first proposed going by "moments". The person asked what a moment was and suggested epics, then features, then user stories. The agent dropped its own word. Its first two definitions of epic and feature were both rejected. The agent then asked instead of guessing, and the person gave the definitions now in `epics.md`: an epic is a big user goal and also a major part of the system; a feature is a group of related stories. The person asked for the check on each story to be left out for now.

## Drafting

The person chose that the agent drafts and the person corrects. The agent drafted eight epics. The person kept seven as written, edited the dashboard (adding seeing and stopping discussions, editing their inputs, and editing roles), and added two things: browsing completed projects, and importing a project from a repo or a folder. Both additions were placed inside Projects and access at the person's choice.

## One council round

The person asked for a council round, with the members given the files and the alignment first, to improve, combine, edit, add, or delete epics. The same three members sat (requirements engineering, multi-agent systems, the grounder), each speaking once without seeing the others. The agent stopped after that round because the three had reached nearly the same conclusions alone; this was the agent's choice and was told to the person. All three ran on the same model.

What they proposed, and what the person decided:

| Proposal | Raised by | The person's decision |
| --- | --- | --- |
| Name the part of the system in every epic | All three | No, goals are enough |
| A new epic for agreeing each next step | All three | Folded into The work |
| A place to answer what agents are waiting on | All three | The dashboard extended to "see, answer, steer, or stop" |
| The work: approve any agent that is added | One | Yes |
| Proof: confirm each finished part before joining | Two | Yes |
| Results leaving Agora | One, as a question | Added to Projects and access |
| Where a council's roles and inputs are set | One, as a question | Not answered |

All three said nothing should be combined or deleted, and would keep Proof and The record apart.

## The dashboard picture

The person described the dashboard as the main control center: the scope starts with multiple projects; stepping into a project shows its councils, tasks, and current step; stepping into those shows the agents in a council or the progress of a task. The person then added: the documents and files of each project and step; the agents with their setup, prompts, and state; and completed tasks and disbanded councils with what they did and their context. All of it was placed in the dashboard epic.

## The whole picture

The person confirmed the eight epics as the full picture, then asked for a more holistic presentation: the problem as text, the epics with how each solves it, and a choice of diagrams. The agent presented those. Five kinds of diagram were offered (context, epic map, dashboard levels, a project from start to end, pains against epics); none has been chosen or drawn yet.

## Working instructions the person gave during this step

- No file is written without asking first. Council members may save their own turns, used only for saving and for passing turns between members.
- Commits go out under the person's name, never as the agent.
- Output is interactive, not walls of text.

## Features of the dashboard

Worked as with the epics: the agent drafted, the person corrected, the council had one round, the person decided.

The agent drafted eight features from the dashboard epic as the person had worded it. The person kept all eight and added two: delete or copy (confirmed as applying to projects, councils and agents, tasks, and documents and files), and choosing the model provider, model, and reasoning effort (placed inside the agents feature at the person's choice).

The council's one round (same three members, same model, each alone) tested the features against the dashboard's own goal, "see, answer, steer, or stop everything". What they raised, and what the person decided:

| Raised | By | The person's decision |
| --- | --- | --- |
| Tasks can only be watched | All three | Pause, stop, resume a task; each applies to every agent in it |
| Delete conflicts with the record | All three | Delete after a warning; deleted items restorable, then erasable for good as a second step |
| Councils cannot pause or resume | Two | No, stop is enough |
| No way to stop a whole project | Two | Pause, stop, and resume a project; stopping stops every agent in it |
| Spending against limits is not shown | Two | Shown for project, task, and agent |
| Files can only be seen and opened | Two | See, open, edit, add, and create new files |
| What "redirect" means for a council member | Two | The owner may steer any agent or tell it what to say; agents may not do that to each other |
| See what a change affects first | One | Not now |
| The brief and visual plan have no home | One | A visuals tab in every part of the dashboard |
| Being told when something waits | One | Only when the person looks |
| Where history lives | One | History and deleted items each get their own place, laid out in the same levels as the living ones |

The agent first presented the council's proposals as a flat list of eleven cards. The person objected: individual points must be editable, and things must be presented in the best possible representation instead of long incohesive lists. The agent redid it as a grid of things against actions, one item open at a time, each with its own edit box.

After seeing the ten features, the person edited three of them:

- Agents and councils: see the full conversation; restore it to an earlier step, overwriting what came after or forking into a new conversation; change the model mid-conversation. The person placed restoring in both: restoring a council restores all of its agents, and restoring an agent restores only that agent. Sending an agent a message is implied by the person's wording and was taken as intended.
- Councils: since a council can be restored and continued, the person reversed the earlier "stop is enough" in part: a stopped council can be resumed. There is still no pause.
- Waiting on me: an option to generate a suggested answer, clarification, drawing, or diagram of what an agent is waiting on.
- Deleted items: a Deleted folder with the same structure inside as the living view, from which items can be restored or removed completely.

A rule changed as a result. The discussing rule said nobody tells a member what to say. The person decided the project owner may; agents may not do it to each other. The rules file was updated with the person's permission.

## The dashboard is the whole app

Asked how Understanding ties to the dashboard, the agent put the underlying question to the person, who answered: the dashboard is the whole app, and understanding happens inside a project in it. This applies to every epic. The agent mapped each Understanding feature to the dashboard feature where it shows up; the person confirmed the mapping with two edits (the owner's own button to add agents, not limited to one; the discussion log saved with the confirmed understanding).

## Features of Understanding

Worked the same way. The agent drafted seven features laid out as a loop. The person kept six and moved bringing in another agent inside the loop, before confirming and only if needed.

The council's one round (RE = requirements engineering, MA = multi-agent systems, G = the grounder; same model, each alone):

| Raised | By | The person's decision |
| --- | --- | --- |
| Show what changed since the last say-back | RE, MA | Mark what is new |
| A status on each part (said, guessed, confirmed, open) | RE | No |
| Merge Responding and Asking for more | RE | Not answered; left as two |
| Questions come with options and room for an own answer | RE, MA, G | Yes |
| Mark generated answers as generated | G | No |
| Show where agents differ, not only what they share | RE, MA | Yes |
| Joining agents say the understanding back first | G | Yes |
| Are several agents here a council? | RE, G | Yes, a council |
| New feature: reopening a confirmed understanding | RE, MA, G | Yes |
| Renumber in the order things happen | RE, MA, G | Yes |
| When does understanding happen? | RE | At the start, and whenever the person asks |

The person asked that from now on each suggestion shows which council member made it.

## Features of Councils

Worked the same way. The agent drafted eight features in four stages of a council's life. The person kept six, edited two (seats also cover each member's system prompt, setup, model type, and thinking effort; proof is about the whole project and does not belong in a council's decisions), and added one: viewing an active discussion, with each agent's work, history, prompt, and previous outputs, and editing any part of those.

The council's one round (RE = requirements engineering, MA = multi-agent systems, G = the grounder; same model, each alone):

| Suggested | By | The person's decision |
| --- | --- | --- |
| Say when every seat is on the same model | MA | Not adopted: different backgrounds and initial prompts are provided, so this should not happen |
| Show exactly what each member is given | G | Yes, with the option for the person to add more at the start |
| Show the one who runs the discussion as a seat too | G | Yes |
| Who ends a discussion | RE | Yes: members end it; the person can end it or ask for another round |
| Merge viewing an active discussion into stepping in | RE, G | Merged |
| Mark the person's edit of a member's earlier output, keep the original | RE, MA, G | No: the edit replaces the original, stops the current round, and starts a new one with the new input |
| Each point links to the member's own words | RE, MA | Yes |
| A split vote: each vote or only the result | RE | Each vote and its reason |
| Save the outcome and the discussion as project documents | RE, G | Saved in the discussion log; the step's file is created when the step ends |
| Calling it again works like reopening | RE | Yes; the person chooses whether the earlier outcome is supplied |
| An agent doing the work can call it again | G | Yes |
| Same members or fresh ones when called again | MA | The person chooses each time |
| Number in the order things happen | G | Yes |

## The work is merged

The agent drafted six features for epic 3, The work. The person found them repetitive of the other epics and said that, if so, the epic could be merged. Three of the six repeated agreed features (adding an agent, stopping to ask, ending a step). The three left were placed by the agent: the next step under Councils as 2.9, the plan and who does what inside the dashboard's tasks. The person chose to merge and to renumber the epics 1 to 7; the person did not answer on the placement itself, so it stands as the agent's proposal.

Sections above this one use the old numbers, where the dashboard was epic 4.

## Three more epics merged into the dashboard

The person asked which remaining epics could be merged. The agent proposed The record into the dashboard, Models and limits into Projects and access, and keeping Proof. The person decided: The record, Models and limits, and Projects and access all go into the dashboard, and Proof stays. The person agreed the placement: why something was decided, History (3.8); starting or importing a project and who else can see it, All projects (3.1); getting results out, Documents and files (3.3); limits per task, Tasks (3.5); connecting a provider with API keys, a new 3.11 Settings.

Four epics remain: Understanding, Councils, the dashboard, Proof.

## Features of Proof

The agent drafted four features. The person corrected that they are not defaults: which of them happen is chosen per task or step. Asked what happens when nothing is chosen, the person answered that no check runs unless picked, and that Agora recommends checks for the person to approve. The person added that they can define what success means, and so can an agent or a council; this was placed with the step (2.9) and the task (3.5), not as a feature of Proof. No council sat on these features.

## User stories

The person asked for the council to be realigned and to write the full list of user stories overnight, with as many rounds as needed, redundant stories combined, and checks proposed, discussed, and applied only where every member agreed. The person added two seats: a bold creative designer (D) and a software engineer (SE). RE, MA, and G sat as fresh agents. All five ran on the same model.

Eight rounds. Each member wrote alone first (83 to 97 stories each). Four of five named RE to hold the pen. The merged list came to 78 stories, with actions shared by several features written once. The council proposed 12 checks, all five agreed to each, and each member applied them; the failures found were fixed. It ended when all five said they had nothing new. Two points stayed split and 14 questions were left for the person; both are in user-stories.md.

The person then edited: three permissions (owner, editor, viewer) in D3 and D4, and a new story D33 for tuning how each model's dollar cost is calculated, which the person chose to keep apart from D6. Features 3.1 and 3.11 were extended to match. These edits have not been through the council's checks.

## The person's decisions on the stories

The agent began putting the council's two split votes and 14 questions to the person one by one. The person stopped it: the questions showed the agent was not aligned. The agent's say-back, which the person went on from: most of those points were the council's bookkeeping (one story or two, where a line is numbered) and change nothing the owner sees or does. Only the product questions went to the person, who decided them: the editor's powers, project limits with task overrides, provider errors shown without stopping the work, branches and forking or downloading a repo, and approval of recalled councils and of success definitions. The agent settled the rest from the features' own words and listed each in user-stories.md for the person to overrule. On who agrees how finished parts are joined, the person then answered: the agents suggest and the person agrees (P7). The person also had downloading and forking a repo merged into getting results out (D10).

## Settings, waiting, visuals, and the council canvas

Working from a screen map drawn in chat, the person decided: settings live inside each project and hold its limits, sharing, provider keys, and cost calculation; each project has its own Waiting on me, with a count on each project in the list that expands to its list; rollback with soft and hard resets, force push, and a warning before a force push or a hard reset.

What visuals show was defined bottom up at the person's direction, so no level repeats the one below: agent, then council and task, then project, then all projects. The person then asked whether a council could be set up and edited from a canvas with a side panel, like the components panel of a diagram editor. The agent agreed, listed what it thought was missing (the moderator on the canvas, files linked to seats, opening on Agora's recommendation, edits while a council runs, warnings for odd setups, reusing a setup, small screens), and the person took all of them, setting small screens aside as a matter for building. The person added: a council may have no moderator, a shared prompt can go to every member, and with no moderator the turn is passed as the initial setup prompt defines.

The agent ran the council's 12 checks over the 35 new or changed stories and reported five failing. The person chose the fixes: the canvas stories moved to Councils (C23 to C27), diagrams and feature numbers corrected, and C23 no longer repeating C4 to C9. The person chose not to shorten the long stories, to keep D10 as one story, and to keep the permissions and the editor's limits inside D4 and D37. The person approved the stories on 2026-12-07: 100 in all.

## The five levels

While prototypes of the screens were being made, the person described the levels as agent, then task or council, then project, then all projects, and asked to be challenged against the stories. The agent pointed to four places where the stories did not fit four levels: steps, Understanding, agents under both councils and tasks, and Proof. The person decided: a step is a level that is opened; Understanding is the first step of every project; a reused agent is a separate agent because it has its own context; Proof lives inside the task.

Three more rounds followed. The person decided that the next step is chosen in the step's view and that choosing closes the step, creates its two files, and opens the new one; that any step can be reopened by overriding from a chosen point, with later work moved to Deleted, or by forking a parallel path; that restoring an item restores what it depends on and returns as a new path; that project paths and repo branches are separate; and that copy means copy and paste, across projects, as it stood or as setup only. The agent had first misread copy as a way to keep a step before overriding it, and the person corrected that. The person asked for a story for pausing or stopping a step. On what pausing a step does to a council inside it, the person decided it pauses the council. The screen map was redrawn with five levels and saved as screen-map.md.

## Next

Functional and non-functional requirements.
