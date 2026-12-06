Requirements engineering, teardown step, round 1.

**What I read.** rules.md, problem.md, problem-discussion.md, the four research reports, and both council folders (the results and the turns).

**What the person asked, kept apart from my reading.**
- **The person's words:** "tear down the old solutions to see what fits and keep and what doesn't fit to not keep."
- **My reading:** "old solutions" most likely means the solutions already tried that are in the research. The person's own order is "the problem, then the solutions already tried". It may also include the council's earlier parts 1 to 8. I sort the research here and ask about the rest.

**1. Before sorting, the test for "fits" has to be written down (rule 5: criteria before the verdicts).** Here is my proposal, and every line comes from something already confirmed. A solution fits when it passes all of these:
- **(a) Pain.** It answers at least one of the 13 pains.
- **(b) Shape.** It works under the shape the person chose:
  - Agora drives the LLMs directly;
  - the person steers from a dashboard;
  - whoever runs a project has the access.
- **(c) Rules.** It does not break a rule. Rule 3 forbids a fixed sequence. Rule 4 says members are told who is present and are not scripted.
- **(d) Tasks.** It is not tied to coding at its core. A coding-only mechanism can still be kept, but only as a plug-in for code tasks.
- **(e) Feasible.** Agora can actually do it. Agora drives existing models; it does not train them.

Every verdict also carries the evidence strength the report gives, because all of the research is unchecked.

**2. Tear down to mechanisms, not products.** Each finding bundles several mechanisms. For example, ParallelPilot is a plan view, a per-agent log and flags for attention. Keeping or dropping a whole product would throw away parts that fit. So I sort mechanisms and merge the ones that repeat across reports.

This also serves the next step, the structure. The kept mechanisms become candidate parts, and "every part" in the paused access step then has a list.

**3. One thing the person's shape changes.** Under the council's earlier layer (A), Agora could not reach inside the agent's loop. Now Agora drives the models, so it owns the loop. Mechanisms that act inside the loop become feasible:
- asking before continuing;
- a statement of what the person consented to;
- a watcher for missing intent;
- action guards.

**4. My first-pass verdicts.** These are my guess, for the other members to challenge.

| Mechanism (report.item) | Verdict | Reason |
| --- | --- | --- |
| Ask before continuing, inside the loop (1.5) | Keep | Pain 1b. Agora now owns the loop. The framework mattered more than the model. Coding evidence. |
| A statement of what the person consented to, in each prompt (1.5) | Keep | Pain 1b; −12 to 17 points out of scope in a hand-picked pilot. It is Agora's own text, so it must be visible (pain 1c). |
| A separate watcher for missing intent (1.1) | Keep, as an option per task | Pain 1a. Rule 8 needs approval each time. About +70% cost. Coding, simulated users. |
| A gap checklist, then at most 5 questions one at a time, each with why it matters, a recommended option and free text, with answers written back (1.4) | Keep | Pain 1a. Matches rules 1 and 2. Evidence is thin. |
| Tie each planned action to the words of the request and drop the rest (1.6) | Keep, with caution | Pain 1b. It gives a clarifying question no credit and can over-filter, so it must be paired with asking. |
| Training models to ask (1.3), and prover–verifier legibility training (4.6) | Drop | Fails (e). Agora cannot train the models it drives. |
| Hiding who said what (1.8) | Drop | The person did not choose it, and it is in tension with rule 4. It stays on record as lost. |
| Pass references or saved files, never rewrites (1.9) | Keep | Pain 1c. This is what our councils already do. |
| Independent first turns plus mixed models (1.10) | Keep | Pain 1c. The person has already allowed mixed models. Open tension: the same studies question the value of debate rounds, which rule 4 relies on. For the person. |
| Brief fields for doers: objective, output, tools, boundaries, end condition (2.1) | Keep | Pain 2b. For doers only, not discussion members. |
| Effort scaled to the task (2.1) | Keep | Pain 2b. It fits per-task limits. About 15× the tokens. |
| Three checks on a split: each part solvable, together they cover the whole, no overlap; plus a gap detector (2.2) | Keep | Pain 2a. Evidence is from QA only. |
| A fixed four-phase pipeline (2.3, 3.5) | Drop | Breaks rule 3, which fixes no sequence. |
| Small tasks, each built and checkable on its own (2.3, 4.8) | Keep | Pains 2a and 4a. |
| One writer per part, full context shared (2.4) | Keep | Pain 3e. Production advice, self-reported. |
| Say-back checked against the brief (2.7) | Keep | Pain 2c. This is rule 1 between agents. Untested for AI. |
| Agents' alignment scored by embedding similarity (2.8) | Drop | High scores went with bad outcomes. |
| The three probe questions: the task's state, the partner's intent, my own plan (2.8) | Unsure, ask | Pain 2c. "Confirm understanding" prompts sometimes hurt. |
| A plan view with dependencies, a log per agent, flags for attention (3.1) | Keep | Pain 3a. It fits the dashboard the person chose. It gives awareness, not control, so it must come with the control mechanisms. |
| A2A remote-agent protocol (3.2) | Drop for now | Agora drives models directly; it does not call remote agents. |
| A standard trace format (OpenTelemetry) (3.2) | Defer | That is implementation. The person's order puts implementation later. |
| Items start as failing, an agent may flip only its own item, and only after the check (3.3) | Keep | Pains 3a and 3b. Flag: this is close to the itemised record the person did not take up. That is for the person, and I am not pushing it. |
| A team runtime as the base (3.4) | Drop | It lost as option C, and the person chose direct driving. |
| A task list with a blocked state, any agent's transcript, a direct message to an agent, interrupt and stop, a veto on "done" (3.4) | Keep the mechanisms | Pains 3a and 3d. Its stated faults (lag, overwrites, early "done") are warnings to keep. |
| Specs free of implementation detail, checked for drift and decay (3.5) | Keep, with the warnings | Pain 3c. Without checks, specs become a new wall of text. |
| Gates with the person's approval, a reviewer against a defect list, a doer touches only what it declared, declared compared with actual, resume from checkboxes (3.6, 4.10) | Keep | Pains 1b, 3b, 3e and 4b. Five of nine cases were not software. Weak evidence. |
| Co-planning, pause at any time, edit the coming steps, resume, guards before irreversible actions (3.7) | Keep | Pain 3d. The closest to "total control". |
| A checkpoint at each step, then interrupt and branch (3.8) | Keep | Pain 3d. It does not roll back effects outside Agora (an access limit already listed). |
| Declare scope, run overlaps one after another (3.9) | Keep, in general form | Pain 3e. Declare items or artefacts. File level is a code plug-in. |
| A shared live merged workspace (CRDT) (3.10) | Drop at the core | Coding-only and text-level. Its gain came from claims and status, which are already kept. |
| A verdict per requirement by an agent that can open and run things (4.1) | Keep | Pain 4c. It checks against the list, not whether the list is right. |
| Mutation testing, contract-based tests, comparing behaviour with a reference, code-growth metrics (4.2, 4.3, 4.4, GitClear) | Keep, as code plug-ins | Pains 4b and 4c, for code only. "Passing tests is not proof" is kept as a warning for all tasks. |
| The person judges one focused disagreement (4.5) | Keep | Pains 4a and 4c. Evidence from QA tasks. |
| Split text into single claims and check each one (4.7) | Keep, for factual text | Pains 4a and 4c. It is one of the few non-coding checks. |
| Failure lists: MAST, Ambig-SWE (1.2, 1.7) | Keep, as checks for "when Agora works" | They diagnose; they are not mechanisms. A check against the goal gave +15.6%. |
| The delegation framework (2.6) | Drop | Conceptual, with no mechanism the others don't already give. |

**5. What the teardown shows, as far as I can see:**
- **Most of what is kept is about control and checking, and it now lives inside Agora's loop.** That supports the person's choice to drive the models directly. It is a reading, not proof.
- **Very little is left for groups 2c and 4c outside code.** Shared understanding and "the most fitting" stay the open gaps.
- **Several kept mechanisms need some list of items with status and links:**
  - only the agent may flip its own item;
  - declared compared with actual;
  - checkpoints;
  - blocked by whom.
  
  The person has not chosen a form for that. It goes to the structure step as a question, not as a decision.

**A proposed end for this step.** Every mechanism has a verdict of keep, keep for code only, drop, or ask, each with its reason. Dropped ones stay on record as alternatives that lost. The person confirms.

**Questions:**
- To the person: do "old solutions" include the council's earlier parts 1 to 8, or only the solutions in the research?
- To the person: is the fit test in point 1 the right one, or what would you change?
- To the council: should the merged list of kept mechanisms be this step's output for the structure step, or only the verdicts?
