# Research: pain group 2, Agents don't get the right part or the same understanding
2026-12-06. One researcher's findings, not checked by anyone else.

Findings for pain group 2: "Agents don't get the right part or the same understanding"

The pain has three parts: (a) splitting one task between agents, (b) telling each agent what to do and how, and (c) showing whether agents understand the task the same way. Findings are grouped by the part they address most, with the strongest evidence first in each group. "Stated" means the source says it. "My note" means it is my own reading. Effort was moderate. I read abstracts and pages; for the two papers marked "full text" I also read the full HTML.

## (a) Splitting the task

**1. Anthropic multi-agent Research system** (engineering write-up, June 2025)
- **What it is:** a production system. A lead agent breaks a query into parts and starts subagents that work in parallel.
- **Covers:** (a) and (b) well, (c) partly.
- **What it does (stated):** each subagent gets an objective, an output format, guidance on which tools and sources to use, and clear task boundaries. Without these, "agents duplicate work, leave gaps, or fail to find necessary information." Example: "research the semiconductor shortage" led to two subagents duplicating each other's work. Rules in the prompt scale effort: 1 agent for simple facts, 2 to 4 for comparisons, 10 or more for complex research.
- **Evidence (self-reported):** beat a single Opus 4 agent by 90.2% on their internal eval. Token usage explained 80% of the variance on BrowseComp.
- **Limits:** uses about 15x the tokens of a chat. Evaluated on research tasks (reading), not shared building. No independent check.
- **Maturity:** in production.
- **Overlap:** also touches pain 3.
- **Source:** https://www.anthropic.com/engineering/multi-agent-research-system

**2. Agent-Oriented Planning (AOP)** (ICLR 2025, peer-reviewed; full text read)
- **What it is:** a meta-agent splits a query into sub-tasks and assigns them to agents.
- **Covers:** (a) well, (b) partly.
- **What it does (stated):** applies three checkable rules to a split. Every sub-task must be solvable, the sub-tasks together must cover the whole query, and none may overlap. An LLM "detector" lists the query's requirements and flags gaps, overlaps and missing dependencies. A reward model scores each sub-task's solvability. A feedback loop re-plans.
- **Evidence:** 43.7% accuracy on Husky-QA, against 39.6% for the best multi-agent planner (HUSKY) and 33.3% for single-agent GPT-4o. Without the detector it drops to 36.6%.
- **Limits:** tested on numerical and reading QA benchmarks only, with low absolute accuracy. Not tested on open-ended or building tasks.
- **Maturity:** research.
- **Source:** https://arxiv.org/abs/2410.02189

**3. GitHub Spec Kit / spec-driven development** (GitHub, September 2025; coding-only)
- **What it is:** an open-source toolkit. Work moves through four phases with a human checkpoint after each: Specify (what and why, success criteria), Plan (stack and constraints), Tasks (small, reviewable tasks) and Implement.
- **Covers:** (a) and (b) partly.
- **What it does (stated):** each task should be something that can be built and tested on its own, e.g. "create a user registration endpoint that validates email format" rather than "build authentication". This gives the agent a way to check its own work.
- **Evidence:** thin. No metrics. GitHub calls it "our experiment" and admits some wrong assumptions only show up late, during implementation.
- **Limits:** coding only. Written around one agent working through the tasks, not several in parallel.
- **Maturity:** widely used open-source tool, but its benefit is unmeasured.
- **Overlap:** also touches pain 3 (it gives you a spec to see into).
- **Source:** https://blog.github.com/ai-and-ml/generative-ai/spec-driven-development-with-ai-get-started-with-a-new-open-source-toolkit/

**4. Cognition (Devin): "Don't Build Multi-Agents" (June 2025) and "multi-agents working" (April 2026)**
- **What it is:** two practitioner essays on when splitting work between agents goes wrong.
- **Covers:** (a) and (c) partly.
- **What it says (stated):** two principles. (1) Share full context and full agent traces, not just messages. (2) Actions carry implicit decisions, and conflicting decisions produce bad results. Example: a Flappy Bird clone split between two subagents came back as a Mario-style background and a mismatched bird. In 2026 they report what now works: many agents contribute thinking, but only one agent writes ("writes stay single-threaded"). Their working setups are a review loop, a weaker model passing a fork of its full context to a stronger one, and a manager agent with child agents.
- **Evidence:** self-reported and largely qualitative (e.g. their review agent catches about 2 bugs per PR).
- **Limits:** coding-focused. In effect it avoids splitting rather than solving it. They say cross-agent messaging "had to be trained in".
- **Maturity:** in production.
- **Overlap:** also touches pain 3 (clashes).
- **Sources:** https://cognition.com/blog/dont-build-multi-agents and https://cognition.com/blog/multi-agents-working

## (b) Briefing each agent

**5. MAST: "Why Do Multi-Agent LLM Systems Fail?"** (Cemri et al., NeurIPS 2025; full text read)
- **What it is:** a taxonomy of 14 failure modes, built from more than 1,600 annotated traces across 7 frameworks (human annotators agreed at kappa 0.88). It comes with an LLM judge for labelling traces automatically.
- **Covers:** diagnosing (b) and (c). It is a way to find these failures, not a fix.
- **What it found (stated):** failures that bear on this pain include disobeying the task specification (11.8%), reasoning-action mismatch (13.2%), task derailment (7.4%) and failing to ask for clarification (6.8%).
- **Evidence:** clearer role specifications in ChatDev added 9.4% to its success rate. A step that checks the result against the high-level goal added 15.6%. The authors say success rates stayed low even after these fixes.
- **Limits:** the improvements are modest.
- **Maturity:** peer-reviewed research with a reusable tool.
- **Overlap:** also touches pains 1 and 4.
- **Source:** https://arxiv.org/abs/2503.13657

**6. Intelligent AI Delegation** (Tomašev, Franklin, Osindero, Google DeepMind; arXiv, February 2026)
- **What it is:** a framework that treats delegation between humans and AIs as a chain of decisions. It covers who gets which task, handing over authority and accountability, clear role and boundary specifications, clarity of intent, and building trust.
- **Covers:** (a) and (b) conceptually.
- **Evidence:** none seen. I read only the abstract, which describes a framework, not experiments.
- **Limits:** a framework, not a tool.
- **Maturity:** conceptual.
- **Source:** https://arxiv.org/abs/2602.11865

**7. Commander's intent plus confirmation brief / backbrief** (military mission-command doctrine; human method)
- **What it is:** a doctrine for briefing subordinates in a way that lets them act on their own.
- **Covers:** (b) and (c).
- **What it does (stated):** the order states its purpose and the end state wanted, so subordinates can adapt when things change. After receiving it, subordinates brief back to the commander how they understood the order and how they plan to carry it out. Doctrine says this "can provide valuable last minute feedback to their senior commander and his staff".
- **Evidence:** long practice in the field, but no controlled measurement that I found, and none for AI agents.
- **Maturity:** mature for humans; untested for AI.
- **Overlap:** also touches pain 1.
- **Sources:** https://www.usmcu.edu/Portals/218/MCPP/8908%20IMI%20Module%208/8908%20IMI%20Module%208/22/index.html and https://www.jcs.mil/Portals/36/Documents/Doctrine/fp/missioncommand_fp_2nd_ed.pdf

## (c) Showing shared understanding

**8. CollabSim** (Northeastern and Microsoft Research Asia; arXiv, about 2026; date inferred, not stated)
- **What it is:** a simulation framework for testing whether LLM agents keep a shared picture of the task.
- **Covers:** (c) directly. It is the only item I found that measures shared understanding.
- **What it does (stated):** after every action, each agent is asked three things: what state the task is in, what it thinks its partners are trying to do, and what its own plan is. Answers are compared between agents by embedding similarity (SBERT cosine). The design draws on shared-mental-model theory and Clark's common-ground theory.
- **Evidence:** mean alignment of 0.80 to 0.89 across four tasks. Agents agreed least about what their partners intend. High alignment sometimes went with worse cooperation (agents converging on defection). Prompts telling agents to confirm understanding and flag divergence from teammates were not reliably helpful; in one setting they dropped accuracy from 100% to 0%.
- **Limits:** lab simulations only. Embedding similarity is a crude measure of agreement.
- **Maturity:** early research.
- **Source:** https://arxiv.org/html/2606.06399

**Also relevant to (c):** findings 1, 4, 5 and 7. Anthropic's explicit task boundaries, Cognition's shared full traces and single writer, MAST's 6.8% "fail to ask for clarification", and the military confirmation brief all reduce divergence or expose it. None of them measures it.

## What nothing found seems to solve

- **No running tool shows** before or during work whether several agents read the task the same way. Measurement exists only in research simulations (CollabSim), and its measure is unreliable: high scores can coexist with bad outcomes.
- **No tested method checks** an agent's say-back against the original brief. The backbrief is a human method with no measured results for AI agents.
- **Decomposition checks** (AOP) are proven only on QA benchmarks. Nothing has been shown for open-ended or non-coding building tasks where the parts must fit together.
- **Briefing content** (objective, output format, tools, boundaries, intent) is practitioner consensus, not a measured standard. The measured gains from better specifications are modest (about 9 to 16%).
- **Parallel building:** the strongest production advice (Cognition) is to avoid splitting the writing itself, so splitting a build in parallel remains largely unsolved.

## Process note

One fetch, of the MetaGPT paper (arXiv 2308.00352, on structured intermediate documents shared between agents), was blocked by a permission request that nobody answered. I left that paper out instead of citing it from memory.
