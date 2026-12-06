# Teardown: merged verdicts

Date: 2026-12-06. The council's table, not one member's. It was written by the requirements engineer from the nine saved turns in this folder. Where members differed and the discussion settled it, the settled verdict is used. Where it was not settled, the row says so and gives both views. The other two members checked this file against what was agreed; their checks are in `check-multi-agent.md` and `check-grounder.md`, and the rows they named have been corrected. The short brief for the person is a separate `result.md`; this table is its expansion.

Nothing here is decided until the person confirms it. Every research finding was read by one researcher and checked by nobody else.

All three members ran on the same model and converged quickly, for the third time. There was no split and no vote.

## Counts

| Verdict | Research mechanisms | Council's own parts (if in scope) | Total |
| --- | --- | --- | --- |
| Part, kept | 27 | 5 | 32 |
| Part: need kept, form depends on the structure step | 5 | 3 | 8 |
| Depends on a named open choice or open question | 9 | 0 | 9 |
| Evidence | 4 | 0 | 4 |
| Warning | 7 | 0 | 7 |
| Not kept (stays on file as an alternative that lost) | 8 | 4 | 12 |
| Ask the person | 1 | 0 | 1 |
| **Total** | **61** | **12** | **73** |

## How to read the table

- **Fit test (agreed).** A mechanism fits if it meets all of these:
  - It answers a confirmed pain.
  - It works in the person's chosen shape: Agora drives different LLMs directly, the person steers from a dashboard, whoever runs a project has access, councils may mix models, and limits are set per task.
  - It breaks no rule.
  - Two tests follow from those and are labelled as derived: "tasks" (it is not tied to coding at its core) and "feasible" (Agora drives models and does not train them).
- **Unit.** One row is one mechanism, not one paper or product.
- **Verdicts.** Each row has one of these:
  - **Part:** a mechanism Agora would do itself.
  - **Evidence:** a finding that supports or weighs against a choice.
  - **Warning:** a known failure the structure has to answer.
  - **Depends on:** keeping it turns on an open choice, which the row names.
  - **Not kept:** the reason is given, and the row stays on file.
- **Need kept, form depends.** The need comes from the person's own rules 6, 10 and 11. How it is held is for the structure step. The person did not take up the itemised record (S1); whether a record sits underneath the dashboard is not decided. The person did not reject plan items, and rule 10 already requires plan items with a status.
- **Trace.** The confirmed pain the row answers, numbered by group and letter in the order of `problem/problem.md`; or else a rule, or a decision of the person. Group 1: a assumes, b runs ahead, c scripts others. Group 2: a splitting, b briefing, c same understanding. Group 3: a what each agent does, b what the project holds, c black box, d stop or redirect, e clashes. Group 4: a too much output, b growth, c nothing shows it is right.
- **Evidence label.** Taken from the report.
- **Not tagged.** Grouping mechanisms by where or when they act is left to the structure step.

## Research mechanisms

### Report 1: agents act on their own reading

| # | Mechanism (report.item) | Verdict | Condition | Trace | Evidence label |
| --- | --- | --- | --- | --- | --- |
| R1 | A separate agent watches for missing intent and pauses the worker so it asks (1.1) | Part | Optional per task, with the person's approval (rule 8); about +70% cost | 1a | Preprint; coding only; simulated user |
| R2 | Ambig-SWE: models differ in whether they notice missing information (1.2) | Evidence | Also a candidate check for "when Agora works", not written now | 1a | Peer-reviewed (ICLR); coding only; simulated user |
| R3 | Training a model to ask (CollabLLM) (1.3) | Not kept | Fails "feasible": needs training | 1a | Peer-reviewed; 201-person study |
| R4 | Gap checklist, then at most 5 questions one at a time, each with why it matters, a recommended option and free text; answers written back (1.4) | Part | | 1a; rules 1, 2 | Working tool; no measured results |
| R5 | A statement of what the person consented to, in every brief (1.5) | Part | It is Agora's own text, so it must be visible to the person (1c) | 1b | Preprint; coding only; hand-picked 76-scenario pilot |
| R6 | Ask before continuing, enforced in Agora's loop (1.5) | Part | | 1b | Preprint; about 7,500 runs; coding only |
| R7 | Tie each planned action to the words of the request and drop what can't be justified (1.6) | Part | Must be paired with asking, because it gives a clarifying question no credit and can over-filter | 1b | Preprint; controlled setting |
| R8 | MAST failure list (1.7) | Evidence | Also a candidate check for "when Agora works", not written now | 1a, 1b, 2b, 4c | Peer-reviewed (NeurIPS); 1,642 traces |
| R8b | A step that checks the work against the high-level goal (1.7) | Part | | 4c | As R8; +15.6% task success in one case |
| R9 | Hide who said what in a discussion (1.8) | Not kept | Offered to the person and not chosen; in tension with rule 4 | 1c | Preprint; question-answer benchmarks |
| R10 | Pass references or saved files, never rewrites (1.9) | Evidence | Supports council part C1 | 1c | Peer-reviewed (ACL); rephrasing chains; vendor practice |
| R11 | Independent first answers; mixed models (1.10) | Evidence | Supports the person's choice to mix models. Also goes to the person as information: our own councils' rounds changed content (the grounder's point, accepted by all), all on one model. The multi-agent expert added, after which the discussion closed and nobody answered: every change moved toward agreement, so the cause is unknown, because correction and deference look the same from inside | 1c; rule 4 | Peer-reviewed (NeurIPS) and preprint; tasks with checkable answers |

### Report 2: right part and same understanding

| # | Mechanism (report.item) | Verdict | Condition | Trace | Evidence label |
| --- | --- | --- | --- | --- | --- |
| R12 | Full brief for doers: objective, output, tools, boundaries, end condition (2.1) | Part | Doers only, not discussion members (see C2) | 2b | Vendor, self-reported; research tasks |
| R13 | Effort scaled to the task (2.1) | Part | Within per-task limits (rule 8); about 15x the tokens of a chat | 2b | Vendor, self-reported |
| R14 | A lead agent with subagents among the doers (2.1) | Depends on | The structure step. A lead that summarises others is not kept (1c, R10). Changed on the multi-agent expert's check: rule 4 covers discussion members, not doers. Not argued in the rounds | 1c, 2b | Vendor, self-reported |
| R15 | Three checks on a split: each piece solvable, together they cover the whole, no overlap; plus a gap detector (2.2) | Part | | 2a | Peer-reviewed (ICLR); QA only |
| R16 | AOP's trained reward model (2.2) | Not kept | Fails "feasible" | 2a | As R15 |
| R17 | A checkpoint with the person after each phase (2.3, 3.5) | Part | | 1b, 3d | Widely used tool; unmeasured |
| R18 | A fixed order of phases (2.3) | **Ask the person** | All three members would not keep a fixed order, under rule 3 ("no sequence is fixed in advance"). The grounder notes the person's own order of work (problem, solutions tried, when Agora works, implementation, building) could be read as a fixed sequence too. So the person is asked first: is that order fixed, or the default with each step still agreed? | Rule 3 | Widely used tool; unmeasured |
| R19 | Small tasks, each built and checkable on its own (2.3, 4.8) | Part | | 2a, 4a | Thin; mostly coding |
| R20 | One writer per part, with full context shared (2.4) | Part | | 3e | Practitioner, self-reported; coding |
| R21 | Advice against splitting writes at all (2.4) | Warning | Whether parallel building can work is not settled | 2a, 3e | Practitioner, self-reported |
| R22 | Delegation framework (2.6) | Not kept | Conceptual; no mechanism the others don't already give | 2a, 2b | Abstract only; no evidence |
| R23 | Say-back checked against the brief, by the brief's author or by code (2.7) | Part | Only the fields can be compared; whether the meaning matches stays open | 2c; rule 1 | Human doctrine; untested for AI |
| R24 | Probe questions to each agent: the task's state, the partner's intent, my own plan (2.8) | Depends on | An open question of evidence, not a choice: the research is mixed on whether a probe helps or harms (the same source found "confirm understanding" prompts sometimes did harm). Goes to the person | 2c | Early research; lab simulations |
| R25 | Agreement between agents scored by embedding similarity (2.8) | Warning | Not used as a measure: high scores went with bad outcomes. Requirements engineer: not kept. Not argued; the two barely differ | 2c | As R24 |

### Report 3: sight and control

| # | Mechanism (report.item) | Verdict | Condition | Trace | Evidence label |
| --- | --- | --- | --- | --- | --- |
| R26 | Plan view with dependencies, a log per agent, flags for what needs attention (3.1) | Part | | 3a, 3b | Controlled study, 16 developers; coding only |
| R27 | Seeing the work did not give control (3.1) | Warning | Records the earlier objection to a dashboard. The structure step must answer it: control as cheap as seeing | 3a, 3d | As R26 |
| R28 | A2A remote-agent protocol (3.2) | Not kept | Agora drives models directly and does not call outside runtimes | 3a | Specification |
| R29 | A standard trace format (OpenTelemetry) (3.2) | Depends on | The implementation step | 3a | Specification, not yet stable |
| R30 | Items start as not done; an agent marks only its own item, and only after its check (3.3) | Part: need kept, form depends | Need from rule 10 | 3a, 3b | Vendor, qualitative |
| R31 | A team runtime as Agora's base (3.4) | Not kept | Lost as option C; the person chose to drive models directly | 3a, 3d | Vendor docs |
| R32 | "Blocked, and by whom" as a state (3.4) | Part: need kept, form depends | Need from rule 6 | 3a, 3d | Vendor docs |
| R33 | Open any agent's transcript and message it directly (3.4) | Part | | 3a, 3d | Vendor docs |
| R34 | Interrupt or stop one agent without stopping others (3.4) | Part | | 3d; rule 6 | Vendor docs |
| R35 | A veto on an item being marked done (3.4) | Part | | 3a | Vendor docs |
| R36 | Agent-team faults: status lags, overwrites, the lead declares done early (3.4) | Warning | | 3a, 3e | Vendor docs |
| R37 | Specs drift during building, go stale, carry implementation detail, and are skimmed (3.5, 4.9) | Warning | Any spec or record Agora keeps has to answer this | 3c, 4a | Empirical study (associations only) |
| R37b | Specs kept free of implementation detail and checked for drift and decay (3.5) | Depends on | Whether Agora keeps specs (structure step). The research says such checks exist only after the fact, built by hand, and costly. Requirements engineer: keep as a part. Not argued. Added on the multi-agent expert's check | 3c | As R37 |
| R38 | The person's approval at each gate (3.6) | Part | | 1b | Authors' own projects; no control group; 5 of 9 cases not software |
| R39 | A reviewer checks each artefact against a defect list (3.6) | Part | | 4c | As R38 |
| R40 | A doer touches only what it declared; declared is compared with actual (3.6, 4.10) | Part: need kept, form depends | Need from rule 11 and "total control" | 1b, 3e, 4b | As R38 |
| R41 | Interrupted work resumes from the item checkboxes (3.6) | Part: need kept, form depends | Need from rule 10 | 3b | As R38 |
| R42 | The person and agents plan together; the person edits the plan before it runs (3.7) | Part | | 1b, 3d | Peer-reviewed benchmark; 12-person study |
| R43 | Pause at any time, edit the upcoming steps, resume (3.7) | Part | | 3d | As R42 |
| R44 | Guards that ask before irreversible actions (3.7) | Part | | 1b, 3d | As R42 |
| R45 | A checkpoint at each step; interrupt; branch from an earlier point (3.8) | Part | The mechanism, not the library | 3d | Mature framework docs; no outcome study |
| R46 | Branching does not roll back effects outside Agora; replay runs later steps again (3.8) | Warning | Already in the access limits | 3d | As R45 |
| R47 | Declared scopes: non-overlapping work runs together, overlapping work runs in turn (3.9) | Part: need kept, form depends | Declared as items or artefacts, not files. Need from rule 11. Claim Plane's gain came almost entirely from running things in turn | 3e | Preprints; small samples; scopes written by hand |
| R48 | Scopes declared at file level (3.9) | Depends on | Kinds of tasks | 3e | As R47; coding only |
| R49 | A shared, automatically merged workspace (CRDT merge layer) (3.10) | Not kept | Coding only, text level; the gain came from claims and status, kept in R50 | 3e | Preprint; workshop poster |
| R50 | Visible claims and status of who is working on what (3.10) | Part | Overlaps R30 and R32 | 3a, 3e | As R49 |

### Report 4: verify and understand results

| # | Mechanism (report.item) | Verdict | Condition | Trace | Evidence label |
| --- | --- | --- | --- | --- | --- |
| R51 | A verdict per requirement, from an agent that can open and run things (4.1) | Part | Only as good as the requirements list | 4c | Peer-reviewed (ICML); AI development tasks |
| R52 | Mutation testing (4.2) | Depends on | Kinds of tasks | 4c | Industry track; one company; coding only |
| R53 | Tests built from a written contract (4.3) | Depends on | Kinds of tasks | 4c | One company; LLM-judged quality; coding only |
| R54 | Comparing behaviour with a reference (4.4) | Depends on | Kinds of tasks | 4b, 4c | Peer-reviewed (ICSE); coding only |
| R55 | Passing checks is not the same as right (4.4, METR) | Warning | Applies to all kinds of task | 4c | Peer-reviewed and independent study; coding |
| R56 | The person judges one focused disagreement, not the whole output (4.5) | Part | Mixed models can be the debaters | 4a, 4c | Peer-reviewed (ICML); fixed-answer tasks |
| R57 | Prover–verifier legibility training (4.6) | Not kept | Fails "feasible": needs training | 4a, 4c | Grade-school maths only |
| R58 | Split text into single claims and check each one (4.7) | Part | Factual text | 4a, 4c | Peer-reviewed (EMNLP) |
| R59 | Code-growth metrics (GitClear) | Depends on | Kinds of tasks | 4b | Vendor report; code only |

(R8b and R37b are counted in their own verdicts. The research rows number 61 in all.)

## The council's own parts (in scope only if the person says so)

| # | Part (solution result) | Verdict | Condition | Trace |
| --- | --- | --- | --- | --- |
| C1 | Software relays words unchanged | Part | Stronger now that Agora writes every prompt | 1c; rule 4 |
| C2 | Deciders and doers briefed differently | Part | Rests on the council's reading of rule 4, which the person has not confirmed | 2b; rules 4, 9 |
| C3 | Optional intent watcher | Part | Same as R1 | 1a; rule 8 |
| C4 | One writer per part, declared scope | Part: need kept, form depends | Need from rule 11 | 3e |
| C5 | Each plan item records the decisions it depends on | Part: need kept, form depends | Need from rule 6 | 3d |
| C6 | Done only after its agreed check | Part: need kept, form depends | Need from rule 10; the person set the review balance per step | 3a, 3b |
| C7 | Step boundaries saved; pause and branch | Part | | 3d |
| C8 | Requirement-by-requirement checks; the person judges disagreements | Part | | 4a, 4c |
| C9 | S1: the itemised record at the centre | Not kept as the centre | The person chose the dashboard as the face of Agora. Whether a record sits underneath is not decided (structure step) | Person's decision (dashboard) |
| C10 | A: a coordination layer over existing runtimes | Not kept | The person chose to drive the models directly | Person's decision |
| C11 | S2: the discussion at the centre, execution only watched | Not kept | Does not fit the person's decision that Agora drives the models itself. The council's earlier reasons stay on file | Person's decision |
| C12 | C: a layer on one team runtime | Not kept | Does not fit the person's decision that Agora drives the models itself; same as R31. The council's earlier reasons stay on file | Person's decision |

S3 (a dashboard) and B (Agora drives the models itself) are now the person's own choices. They are measured against, not torn down. The objection to S3 is kept as warning R27.

## What nothing kept solves

- Clashes in meaning between parts.
- Showing that a result is the most fitting among alternatives.
- Checking a say-back's meaning, not only its fields, against the brief.
- Work outside coding. Almost all evidence is from coding. For non-coding work, the kept parts rest mainly on the gated-workflow study (weak) and on the single-claim check (facts only).
