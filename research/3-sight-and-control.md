# Research: pain group 3, I lose sight and control of the work
2026-12-06. One researcher's findings, not checked by anyone else.

Report: pain group 3, "I lose sight and control of the work"

Pains: (a) what each agent is doing and how far along it is; (b) what the project contains and what it still needs; (c) black box, no spec or docs; (d) stop or redirect; (e) agents clash with or undo each other's work.
Findings are grouped by the pain each covers most. Within a group, the strongest evidence comes first. Nothing here is a recommendation. "Source says" is kept apart from "my note".

## (a) Seeing what each agent is doing

**1. ParallelPilot (Microsoft Research and Columbia, 2026). Coding-only.**
- What it is: a web app that runs beside coding CLIs. It has a planning view that tracks task dependencies, a log of each agent's activity, and an ambient dashboard that flags sessions needing attention. It comes with PILOT, five supervisory practices taken from 14 interviews: Planning, Isolating, Logging, Observing, Triaging.
- Covers: (a) strongly; (b) partly, through the plan view; (e) partly, as the "Isolating" practice.
- Evidence (controlled study, 16 developers, tool vs. Copilot baseline):
  - Throughput rose 63% (0.445 vs. 0.272 tickets per minute).
  - Tracking effort fell from 4.63 to 2.75, and awareness of when to intervene rose from 3.63 to 6.19.
  - Perceived control, intervention success and trust showed no significant change.
- Limits: 20-minute blocks, six fixed tasks, a mostly researcher sample, and the tool was tested only as a whole.
- Source: https://arxiv.org/pdf/2609.33113
- My note: this is the clearest evidence that seeing the work does not give control over it. That matters for (d).

**2. Standard vocabularies for agent status and traces: OpenTelemetry GenAI agent spans, plus the A2A task lifecycle.**
- What it is:
  - OpenTelemetry defines spans for invoke_agent, invoke_workflow, plan and execute_tool, with attributes gen_ai.agent.id and gen_ai.agent.name. Observability tools can then show every agent's steps in one trace view.
  - A2A gives remote agent tasks a state plus cancel, get and subscribe operations.
- Covers: (a) at the machine level; (d) partly, through A2A's cancel.
- Evidence: thin. Both are specifications, not outcome studies. The OpenTelemetry agent spans are still marked "Development" (not stable).
- Limits: they record what happened. They do not explain it to a person or show progress against a plan.
- Sources:
  - https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/gen-ai-agent-spans.md
  - https://docs.cloud.google.com/gemini/enterprise/docs/reference/rpc/a2a.v1

## (b) What the project contains and still needs

**3. Anthropic's harness for long-running agents. Coding-focused, but the method is general.**
- What it is: a first "initializer" agent expands the request into a JSON feature list, every item starting as failing (over 200 items in their example). It also creates a progress file and an initial git commit. Each later session reads the progress file, git log and feature list, works on one feature, tests it, and may only flip that item's "passes" field.
- Covers: (b) strongly; (a) partly, since the progress file shows how far along the work is; (c) partly.
- Evidence: qualitative only, from the vendor. Anthropic says the incremental approach was "critical" and that it fixed premature "done" claims and half-built work. No benchmark.
- Limits: built for one agent working across many sessions. Whether several agents beat one is left open. Not tried outside web apps.
- Source: https://anthropic.com/engineering/effective-harnesses-for-long-running-agents

**4. Claude Code agent teams (Anthropic, experimental). Built for coding; the docs also suggest it for research and review.**
- What it is:
  - A shared task list (pending, in progress, completed) with dependencies, where blocked tasks are shown as blocked.
  - Each agent has a mailbox, and an agent panel lets the person open any teammate's transcript and message it directly.
  - Esc interrupts a teammate's current turn and `x` stops it. Hooks can veto a task being marked complete.
- Covers: (a), (b) and (d) partly; (e) weakly.
- Evidence: vendor docs only, no study.
- Limits, as the docs state them:
  - Task status can lag: teammates sometimes fail to mark tasks complete, which blocks dependent tasks.
  - The lead can declare the work finished early.
  - File locking covers only claiming tasks. "Two teammates editing the same file leads to overwrites", and the advice is to split file ownership by hand.
  - Leaving the team unattended "increases the risk of wasted effort".
- Source: https://code.claude.com/docs/en/agent-teams

## (c) Black box, no spec

**5. Spec-driven development (GitHub Spec Kit, OpenSpec, Kiro), with an empirical study of how it is really used.**
- What it is: the agent writes a spec, then a plan, then tasks, before it implements. These files are what the person reads to see inside the work.
- Covers: (c) strongly; (b) partly.
- Evidence:
  - The CMU/Google study (21 interviews, 99 Reddit records, 266 repositories) found that 77.6% of spec files contain implementation detail, against the tools' own advice.
  - It found two ways specs and code diverge. "Implementation drift": the agent departs from the spec while building. "Spec decay": the spec goes stale as the code changes.
  - Checks that spec and code agree mostly happen after the work, are built by hand, and are costly.
  - A separate paper, Spec Kit Agents (128 runs, LLM judge), found only modest gains: +0.15 on a 5-point quality scale.
- Limits: associations only, not causes. Early adopters. Specs are mostly single-author and checked by tests the agents wrote themselves.
- Sources:
  - https://arxiv.org/pdf/2608.25202
  - https://arxiv.org/pdf/2604.05278

**6. Gated spec-driven workflow: an audit-trail study (Federal Institute of Brasília, 2026). Five of its nine cases were not software.**
- What it is: work passes through PDR, SPEC, PLAN, TASKS, EXECUTE and ARCHIVE, with the person's approval at each gate.
  - A reviewer subagent checks each artifact against a fixed list of defects.
  - The executor may only touch the files listed in its task.
  - After each block of tasks, a file-inventory "block check" with a stop rule flags changes nobody declared.
- Covers: (c), (b), (d) through the stop rule, and (e) through detection of undeclared changes.
- Evidence (9 features, 581 tasks planned):
  - 11 of 247 block checks flagged undeclared changes, and 4 of those rounds were stopped. Six of the 11 came from a cloud-sync client.
  - 75 of 508 reviewer findings were blocking.
  - Interrupted work resumed from the task checkboxes.
- Limits: weak evidence. The authors ran their own projects, there was no control condition, and the controls are mostly instructions followed by the same model they constrain.
- Source: https://arxiv.org/pdf/2611.05094

## (d) Stop or redirect

**7. Magentic-UI (Microsoft Research, 2025). Web and coding tasks.**
- What it is:
  - The person and agent write the plan together, and the person edits it before it runs.
  - The person can pause at any time, change the upcoming steps or act directly, then resume.
  - "Action guards" ask for approval before irreversible actions; an LLM judge decides the unclear cases.
- Covers: (d) strongly; (a) partly.
- Evidence:
  - On GAIA (162 tasks), accuracy rose from 30.3% to 51.9% when a simulated user with extra information could step in. That user was asked for help in only about 10% of tasks.
  - In a 12-person study the usability score was 74.6, and participants valued co-planning and interrupting.
- Limits: one agent team serving one user, not several agents in parallel. Small user study. Latency and verbosity were the main complaints.
- Sources:
  - https://arxiv.org/abs/2507.22358
  - https://arxiv.org/html/2507.22358v1

**8. Checkpoints with interrupt and "time travel" (LangGraph). Framework, any domain.**
- What it is: every step is saved as a checkpoint. interrupt() pauses the run for a person. The person can look through the history, edit the state at an earlier point and fork a new branch from it, while the original history stays intact.
- Covers: (d) strongly; (e) partly, since a bad change can be branched around.
- Evidence: mature, widely used framework docs. No outcome study.
- Limits: replaying runs the later steps again, so LLM calls and outside side effects happen again. Forking does not roll anything back.
- Source: https://docs.langchain.com/oss/python/langgraph/use-time-travel

## (e) Clashing with or undoing each other's work

**9. Declare scope before writing: scheduling or admission of parallel work. Coding-only so far.**
- What it is: each work item declares which files it will write and what it depends on before it starts.
  - The NP-Bench planner batches items whose scopes don't overlap and orders merges so producers land before consumers.
  - Claim Plane admits compatible change intents and serializes or rejects overlapping ones.
- Covers: (e) strongly; (b) partly.
- Evidence:
  - NP-Bench: zero merge conflicts by construction for 2 to 32 agents. On a live contract migration, 15/15 clean results with the planner vs. 0 without coordination.
  - Claim Plane (360 runs): pair pass rose from 23.3% to 50.0%. But that matched always running one at a time, because it serialized 96.7% of runs.
- Limits: NP-Bench's scopes were written by hand, and inferring them from a natural-language task is unsolved. Small samples. Claim Plane's gains came almost entirely from serializing.
- Sources:
  - https://arxiv.org/pdf/2610.07261
  - https://arxiv.org/pdf/2608.00947

**10. Shared live workspace with claims (CRDT-based: CodeCRDT, AgentRoom). Coding-only.**
- What it is: agents edit one shared, automatically merged workspace. They claim pieces of work (TODOs or files), post their status, and coordinate by watching that workspace rather than by messaging.
- Covers: (e) partly; (a) partly, since claims and status are visible.
- Evidence:
  - CodeCRDT (600 runs): no text-level merge failures, but an estimated 5 to 10% semantic conflicts, such as duplicate declarations.
  - AgentRoom (ICML 2026 workshop poster): the claim and status tools, not the merge layer, carry the gains. Removing them loses most of the benefit.
- Limits: small tasks, LLM judges, and only text-level clashes are prevented.
- Sources:
  - https://arxiv.org/html/2510.18893v1
  - https://icml.cc/virtual/2026/78012

## Supporting research (diagnosis, not solutions)

- **The supervision loop, adapted from Sheridan's supervisory control model** (KAIST/CMU, 19 developers plus 102 Reddit threads): Plan, Monitor/Wait, Review, Teach, Manual Fix, Update Assets. https://arxiv.org/pdf/2609.24234
- **How developers oversee agents** (Microsoft, 17 interviews): real-time monitoring was rare, agents' stated reasoning was unreliable, and redirecting a drifting agent mid-task was inefficient. https://arxiv.org/pdf/2606.05391
- **MAST failure taxonomy** (NeurIPS 2025, 1600+ traces): about 32% of failures are misalignment between agents. A verification step added +15.6% task success in one case. https://arxiv.org/abs/2503.13657

## What nothing I found seems to solve

- **Control, as opposed to awareness (d).** The one controlled study (ParallelPilot) improved awareness but not perceived control or intervention success. Redirecting mid-task is reported as inefficient. Pause and fork exist, but only for one agent or one graph.
- **Passing a changed decision to only the affected agents.** No tool I found works out which running agents a changed agreement touches, then stops and tells only those.
- **Clashes in meaning rather than in files (e).** Every working fix relies on file scopes declared by hand, or catches only text-level overlaps. One agent quietly undoing another's decision or contract is still largely unaddressed.
- **Keeping the spec in sync with the work (c).** Drift and decay are only caught after the fact, by hand-built and costly checks.
- **Trustworthy progress reports (a, b).** Status depends on the agents reporting it, and agents lag or declare "done" early. No source showed independent measurement of progress.
- **Non-coding work.** Almost all the evidence is from coding. Only the gated-workflow study (weak evidence) includes non-software deliverables.

## Overlaps with other groups

- Group 2: declared scopes and dependency planning also split the task.
- Group 4: spec gates, the reviewer agent and MAST's verification failures.
- Group 1: action guards and asking before acting.

One fetch of the ParallelPilot abstract page was refused because it needed approval nobody gave in time. I read the same paper through its PDF link instead, so nothing is missing.
