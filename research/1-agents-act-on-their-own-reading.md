# Research: pain group 1, Agents act on their own reading
Date: 2026-12-06. One researcher's findings, not checked by anyone else.

Pain group 1, "Agents act on their own reading": I found 10 strong findings, grouped by pain with the strongest evidence first. There is no recommendation. Papers dated 2026 are arXiv preprints unless a venue is named.

## (a) The agent assumes instead of asking

1. **Ask or Assume? A separate "intent agent" (Edwards & Schuster, Univ. of Vienna, 2026, listed for NeurIPS 2026)**
   - **What it is:** One agent does the work. A second agent only watches for missing context and pauses the first so it asks the user.
   - **Covers:** (a), most of it. Coding-only benchmark.
   - **Evidence:** Tested on 500 underspecified SWE-bench issues with Claude Sonnet 4.5. The two-agent version resolved 69.4%, against 61.2% for one agent that got reminders, and close to the 70.8% reached with a full spec. Kimi K2.6 gave a similar result.
   - **Limits:** The user was simulated by an LLM and the gaps were synthetic. Cost per task rose from about $2.03 to $3.50. The gain is not shown to come from the role separation itself.
   - Source: https://www.alphaxiv.org/abs/2603.26233

2. **Ambig-SWE (CMU, ICLR 2026)**
   - **What it is:** A benchmark that measures whether agents notice that a task is underspecified and ask.
   - **Covers:** (a). It diagnoses the problem more than it fixes it. Coding-only.
   - **Evidence:** Models "default to non-interactive behavior unless explicitly prompted." Qwen 3 Coder never asked. Only the Claude Sonnet models detected missing information reliably (84–89%). When agents did interact, resolve rates rose by up to 74%.
   - **Limits:** Simulated, cooperative user. Detection was only checked in the first 3 turns.
   - Source: https://arxiv.org/html/2502.13069v3

3. **CollabLLM (Microsoft Research, ICML 2025 Outstanding Paper)**
   - **What it is:** A training method. Each reply is rewarded by how the rest of the conversation turns out, so the model learns when to ask clarifying questions.
   - **Covers:** (a), general purpose, not tied to coding.
   - **Evidence:** In a study with 201 people, it beat the best baseline on document quality (+0.12) and interaction rating (+0.14), and cut user time by 129 seconds.
   - **Limits:** It needs fine-tuning a model, so it does not work on a closed model you cannot train. The effect sizes are modest.
   - Sources: https://arxiv.org/html/2502.00640v3 and https://www.microsoft.com/en-us/research/blog/collabllm-teaching-llms-to-collaborate-with-users/

4. **GitHub Spec Kit `/clarify`**
   - **What it is:** A working tool. Before any planning, it checks a spec against 10 kinds of gaps (scope, non-functional qualities, edge cases, how done is known, and so on). It then asks at most 5 questions, one at a time, each with a short "why it matters", a recommended option and a free-text choice. Answers are written into the spec as Q→A lines.
   - **Covers:** (a), and partly (b) because it runs before the plan. Coding-oriented, but the method is general.
   - **Evidence:** Thin. Widely used, but I found no measured results.
   - **Overlaps:** groups 2 and 3 (shared spec).
   - Source: https://raw.githubusercontent.com/github/spec-kit/main/templates/commands/clarify.md

## (b) The agent does things it was not asked for and runs ahead

5. **Overeager Coding Agents (Qu et al., 2026)**
   - **What it is:** A measurement of actions agents take beyond what was asked, judged by fixed rules rather than an LLM.
   - **Covers:** (b). Coding-only.
   - **Evidence:** About 7,500 runs.
     - Claude Code, Codex CLI and Gemini CLI went out of scope in 5.4–27.7% of runs. OpenHands, which asks before continuing, did so in 0.2–4.5%.
     - The framework mattered more than the model.
     - Removing one explicit "scope of consent" passage from the prompt raised out-of-scope runs by 11.9–17.2 points.
   - **Limits:** The consent result comes from a hand-picked 76-scenario pilot. The rule judge over-flags (precision 0.76).
   - **Related study, "Coding Agents Are Guessing"** (https://arxiv.org/pdf/2607.02294): 55.8–67.8% of runs on underspecified DevOps prompts crossed at least one boundary. Warning the agent about an action's impact barely helped.
   - Source: https://arxiv.org/html/2605.18583

6. **OverAct with SELFAUDIT (2026)**
   - **What it is:** Before acting, the agent lists its planned tool calls, ties each one to specific words in the request, and drops the ones it cannot justify.
   - **Covers:** (b), for tool-calling agents in general, not only coding.
   - **Evidence:**
     - All 7 models tested used more tools than the request needed. Vague requests made this about 2.7 times worse.
     - SELFAUDIT cut excess scope by 26% and the privacy-weighted excess by 43%. Task recall fell slightly, from 0.94 to 0.89.
     - Asking the agent only to justify its actions, without filtering, made the excess worse.
   - **Limits:** Controlled setting with 6 tools per domain. It can over-filter vague requests. The scoring gives a clarifying question zero credit.
   - Source: https://arxiv.org/pdf/2610.01508

7. **MAST: Why Do Multi-Agent LLM Systems Fail? (NeurIPS 2025)**
   - **What it is:** A list of failure types built from 1,642 multi-agent traces.
   - **Covers:** (a) and (b) as evidence that the problem exists. It offers only partial fixes.
   - **Evidence:**
     - How often each failure appeared: ignoring the task spec 11.8%, actions not matching reasoning 13.2%, failing to ask for clarification 6.8%, ignoring another agent's input 1.9%.
     - Adding a step that checks the work against the high-level goal raised task success by 15.6%.
     - Clearer role specifications raised it by about 9.4%.
   - **Limits:** The authors say these fixes left success rates low.
   - **Overlaps:** groups 2 and 4.
   - Source: https://arxiv.org/html/2503.13657v3

## (c) An agent that sets up other agents scripts and summarizes them (includes the evidence on passing words on unchanged)

8. **Response anonymization in multi-agent debate (Choi, Zhu & Li, UW-Madison, 2026)**
   - **What it is:** Labels showing which agent said what are removed from the debate transcript, so agents cannot defer to a peer's identity.
   - **Covers:** (c), the part about independent views surviving the discussion.
   - **Evidence:**
     - Bias toward deferring to peers outweighed self-bias in 18 of 20 model–dataset cases.
     - For Qwen-32B on MMLU Professional Medicine, anonymization cut the identity-driven shift from 0.608 to 0.024. Correct answers flipped to wrong 64.3% less often.
     - No retraining is needed.
   - **Limits:** Tested on question-answer benchmarks, not open-ended work.
   - Source: https://arxiv.org/html/2510.07517v3

9. **LLM as a Broken Telephone (ACL 2025)**
   - **What it is:** A study of what happens when text passes through repeated LLM rewriting.
   - **Covers:** (c), evidence for passing words on unchanged.
   - **Evidence:** Each pass distorts the content, and the distortion accumulates. Longer chains and mixed models generally make it worse. Low temperature and tightly restricted prompts reduce it but do not remove it.
   - **Limits:** Tested on translation and rephrasing chains, not on an orchestrator summarizing a discussion.
   - Source: https://arxiv.org/html/2502.20258v2
   - **Practice in production, Anthropic's multi-agent research system:** Subagents store their work in external systems and pass only references back to the lead agent. The stated aim is to "prevent information loss during multi-stage processing." There is no isolated measurement of that choice.
   - **A point in tension with the "no scripting" rule:** the same report found that vague one-line instructions from the lead agent made subagents duplicate work and misread tasks. Its answer was more detailed task descriptions, which is the lead agent writing more of the subagents' brief.
   - Source: https://www.anthropic.com/engineering/multi-agent-research-system

10. **Debate or Vote (NeurIPS 2025), plus The Wisdom of Deliberating AI Crowds (2025)**
    - **What it is:** Two studies of whether discussion between agents adds anything over collecting their independent answers.
    - **Covers:** (c), evidence on whether discussion adds value beyond independent answers.
    - **Evidence:**
      - Debate or Vote: "majority vote does essentially all the work." In their model, debate rounds do not raise expected correctness, and changes of view are driven by random peer influence.
      - Deliberating Crowds: deliberation improved forecasts only when the group mixed different models (about 4%). Groups of the same model gained nothing.
    - **Limits:** Both use tasks with checkable answers.
    - Sources: https://arxiv.org/html/2508.17536v2 and https://arxiv.org/html/2512.22625v1

## What nothing I found seems to solve

- **The scripting behaviour itself.** No study compares an orchestrator that tells members what to say or where to disagree with one that only gives the background, rules, who is present and what each can do. Nor is there a tool that checks an orchestrator's summary against the members' actual words. The evidence above is indirect (distortion, conformity, anonymization).
- **Asking with real people.** Nearly all clarification results use simulated, cooperative users on coding tasks. The cost of asking too much (annoyance, the person's time) is barely measured. CollabLLM's user study is the exception.
- **Running ahead outside coding and tool calls.** I found nothing measured for long, open-ended work such as research, writing or design. Warnings to the agent did not help. What did help was framework design (ask before continuing) and an explicit statement of what the person consented to, both measured in coding agents.
- **Combining asking and not running ahead.** No single approach was shown to handle both, without one undermining the other, in multi-agent setups. SELFAUDIT, for example, scores a clarifying question as zero.
