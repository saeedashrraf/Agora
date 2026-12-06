# Multi-agent systems expert, round 1 (teardown, spoken alone)

I read `rules/rules.md`, `problem/problem.md`, `problem/problem-discussion.md`, the four research reports, `council/solution/` and `council/access/` (results and turns).

## First: what "fits" is judged against (rule 5)
The person has not said what "fits" means. Before sorting anything, I propose this test. It is a guess for the council and the person to change. A solution fits when all three hold:
1. **It answers a confirmed pain.** The 13 pains, in the person's wording.
2. **It works in the shape the person chose:**
   - Agora connects directly to different LLMs and drives their prompting and running itself.
   - The person steers from a dashboard.
   - Whoever runs a project has access.
   - Councils may mix models.
   - Limits are set per task.
   - Agora is not limited to coding.
3. **It does not break a rule.**

The person's wish for "total control over every part" sits under point 2. It is not yet defined, so I use it only where it clearly applies.

## What the person's shape changes, from my field
- **Agora is now the framework.** Report 1 found that the framework mattered more than the model when it came to running ahead. Under the shape the council recommended, Agora sat outside the agents' loop. Now it owns that loop. So mechanisms that act on every model call (consent scope, asking before continuing, action guards, checks before "done") can be enforced by Agora. Before, they could only be hoped for.
- **Mixed models means Agora cannot rely on any one model's habits.** Report 1, item 2: only some models noticed missing information. One model never asked. Whatever Agora needs, such as asking, staying in scope, or reporting honestly, has to be enforced by Agora around every model, not expected from it.
- **Training methods drop out.** Agora drives models. It does not train them.
- **Products drop out as a base, but their mechanisms can stay.** Agora no longer sits on agent teams, LangGraph, Spec Kit or Magentic-UI. What those tools do can still be kept as a mechanism Agora does itself.

## Four ways to keep
- **Keep as a part:** a mechanism Agora does itself.
- **Keep as evidence:** a finding that supports or weighs against a choice.
- **Keep as a warning:** a known failure that Agora's design has to answer.
- **Not kept,** with the reason.

Each research finding is unchecked and was read by one researcher. "Coding-only" is noted where the report says so.

## Report 1: agents act on their own reading
| Finding | Verdict | Reason |
|---|---|---|
| 1. Separate intent agent (Ask or Assume) | Keep as part, optional per task | Works around any model. Rule 8 needs approval each time. Coding-only, simulated user, about +70% cost. |
| 2. Ambig-SWE | Keep as evidence | Asking varies by model, so with mixed models Agora must prompt for it every time. |
| 3. CollabLLM | Not kept | Needs training. |
| 4. Spec Kit `/clarify` | Keep as part | Gap categories, at most 5 questions asked one at a time, each with a reason, a recommended option and free text. It matches rules 1 and 2 closely. Evidence is thin. |
| 5. Overeager agents, scope of consent | Keep as part | A stated consent scope in every brief, and asking before continuing. The strongest fit: Agora is now the framework this study says matters. Coding-only. |
| 6. SELFAUDIT | Keep as part, with a correction | Tie each planned action to the request and drop what can't be justified. Agora sees every tool call, so it can enforce this. It scores a clarifying question as zero, so it must be paired with asking, not replace it. |
| 7. MAST | Keep as evidence and as a check | A failure list Agora can run against its own runs. A goal-level check added +15.6%. |
| 8. Anonymizing members | Not kept | The person offered it and did not choose it. |
| 9. Broken telephone; passing references instead of summaries | Keep as evidence | Supports software relaying the exact files. |
| 10. Debate or Vote; Deliberating Crowds | Keep as evidence | Same-model deliberation added nothing. Mixed models gained a little. Supports the person's choice to mix models. Independent first answers carry most of the value, and rule 4's first round already gives them. |

## Report 2: right part, same understanding
| Finding | Verdict | Reason |
|---|---|---|
| 1. Anthropic research system | Keep the brief fields and effort scaling as parts | Objective, output, tools, boundaries. Effort scaled to the task fits rule 8 and per-task limits. Its architecture is not kept. Research tasks only, vendor numbers. |
| 2. AOP | Keep its three checks on a split as a part | Every piece solvable, pieces cover the whole, no overlap. Its trained reward model is not kept. Tested on QA only. |
| 3. Spec Kit phases | Keep the checkpoint per phase. Don't keep the fixed sequence. | Rule 3 forbids a sequence fixed in advance. |
| 4. Cognition: single writer, shared full context | Keep single writer as a part. Keep their advice against splitting writes as a warning. | Whether parallel building can work at all is not settled by this. |
| 6. Intelligent delegation | Not kept as a part | A framework without evidence. |
| 7. Backbrief | Keep as a part | It is rule 1's say-back between agents. No measured results for AI. |
| 8. CollabSim | Keep the three probe questions in part. Keep the score as a warning. | The probe asks each agent the state, its partner's intent, and its own plan. The similarity score proved unreliable, and "confirm understanding" prompts sometimes did harm. |

## Report 3: sight and control
| Finding | Verdict | Reason |
|---|---|---|
| 1. ParallelPilot | Keep plan view and triage of what needs attention as parts. Keep "awareness ≠ control" as a warning. | Closest evidence for a dashboard, which the person chose. It also shows a dashboard alone does not give control. Coding-only, 16 people. |
| 2. OpenTelemetry, A2A | A2A not kept. OpenTelemetry set aside for implementation. | Agora no longer calls outside runtimes. A trace format is a "how" question, not for this step. |
| 3. Long-running harness | Keep as part | Items start as not done, one at a time, and an item is marked done only after its check passes. Fits rule 10. Vendor, qualitative. |
| 4. Claude agent teams | Not kept as a base. Keep the blocked state, per-agent interrupt and veto on "done" as parts. Keep its documented faults as warnings. | The faults: status lags, overwrites, the lead declaring done too early. |
| 5. Spec-driven practice study | Keep as warning | Specs drift and go stale, and people skim them. Any record Agora keeps faces this. |
| 6. Gated workflow | Keep as part | Approval at each gate, a reviewer working against a defect list, the doer touching only what it declared, a check of declared against actual, and resuming from checkboxes. It includes non-software cases. Weak evidence. |
| 7. Magentic-UI | Keep as part | Planning with the person, pause at any time, edit upcoming steps, guards before irreversible actions. The closest fit to "total control". |
| 8. LangGraph checkpoints | Keep the mechanism, not the library | Save each step, interrupt, fork. Keep as a warning that replaying re-runs side effects. |
| 9. Declared scope (NP-Bench, Claim Plane) | Keep as part | Non-overlapping scopes are admitted together; overlapping ones run in turn. Scopes were hand-written, so the person or the briefer confirms them. Claim Plane's gain came from running things in turn. |
| 10. CRDT shared workspace | Keep visible claims and status as a part. The merge layer is not kept. | Claims and status carried the gain. The merge layer is a coding-only implementation choice. |

## Report 4: verify and understand
| Finding | Verdict | Reason |
|---|---|---|
| 1. Agent-as-a-Judge | Keep as part | Verdicts per requirement from an agent that can open and run things. Its limit is that it is only as good as the requirements. |
| 2. Mutation testing; 3. spec-driven test generation | Keep as plug-ins for code tasks only | Not a core part, since Agora is not limited to coding. |
| 4. PatchDiff, METR | Keep as warning | Passing checks is not the same as right. |
| 5. Debate for judges | Keep in part | The person judges a disagreement, not the whole output. Mixed models can now be the debaters. Evidence is from fixed-answer tasks only. |
| 6. Prover–verifier | Not kept | Needs training. |
| 7. Atomic claims (FActScore) | Keep as part for factual text | A check that works outside code. |
| 8. Small, single-purpose units of review | Keep as part | Answers pain 4a. Evidence is thin. |
| GitClear | Keep as evidence for code growth only | |

## The council's own eight parts (`council/solution/result.md`)
| Part | Verdict | Reason |
|---|---|---|
| 1. Software relays words unchanged | Keep, stronger now | Agora writes and passes every prompt. |
| 2. Deciders and doers briefed differently | Keep | Still an interpretation of rule 4 that the person has not confirmed. |
| 3. Intent watcher, optional | Keep | Same as report 1, item 1. |
| 4. One writer, declared scope | Keep | |
| 5. Decisions linked to dependent work | Keep as an open question | Rule 6 needs it. The person did not take up the itemised record, so how it is held is the person's to decide. |
| 6. Done only after an agreed check | Keep | The person set the balance with review load per step. |
| 7. Saved step boundaries; pause and branch | Keep | |
| 8. Requirement-by-requirement checks; the person judges disagreements | Keep | |
| The S1 record, and option A | Not kept as decided | The person did not choose them. S1 stays offered, not assumed. |

## What nothing kept solves (unchanged by the teardown)
- Clashes in meaning between parts.
- Showing a result is the most fitting among alternatives.
- Checking a say-back's meaning, not just its fields, against the brief.
- Nearly all evidence is from coding. For non-coding work, the kept parts rest mostly on the gated-workflow study (weak) and on FActScore (facts only).

## Questions
- **To the person:** is the three-point test for "fits" (answers a pain, works in your shape, breaks no rule) what you mean? Or should "fits" be judged some other way?
- **To the person:** do "the old solutions" include the council's own eight parts, or only the research?
- **To the council:** the next step the person named is the overall structure and what total control means for every part. Should the kept parts be tagged now by when they act (before a model call, during it, after it, between agents), so the structure step can start from them? Or is tagging them already designing the structure, and so ahead of this step?
