# Research: pain group 4, Can't verify or understand the results
Date: 2026-12-06. These are one researcher's findings and have not been checked by anyone else.

Report: pain group 4, "Can't verify or understand the results"

The 10 strongest findings below are grouped by pain, with the strongest evidence first in each group. Figures come from the sources as I read them on 2026-12-06. Where I judge rather than report, I say so. There is no recommendation.

Pains: (a) too much output, sent as walls of text. (b) the project grows beyond what is needed. (c) nothing shows objectively that the right thing was built.

---

## Pain (c): showing objectively that the right thing was built

**1. Agent-as-a-Judge, with the DevAI benchmark (Zhuge et al., ICML 2025)**
- What it is: an agent that can look at the files, run things and follow the work grades the result against a tree of stated user requirements. It does not just score the final text.
- Covers: (c) well, and (a) partly, because the verdicts are per requirement and can be checked. Not limited to code in principle; the tests were on AI development tasks.
- Evidence: DevAI has 55 tasks with 365 hierarchical requirements. The judge agreed with human expert consensus about 90% of the time (90.44% in the OpenHands case), against about 60–70% for an LLM-as-a-Judge. It cost about $30.58 and 118 minutes, against about $1,297 and 86.5 hours for three human evaluators.
- Limits: it is only as good as the requirements list. It checks that each stated requirement is met, not that the requirements were the right ones.
- Source: https://arxiv.org/abs/2410.10934

**2. Mutation-guided LLM test generation (Meta's ACH, FSE 2025 industry track). Coding only.**
- What it is: the tool plants realistic faults ("mutants") in the code, then generates tests that must catch them. A test counts only if it kills a real fault, so tests that pass but prove nothing are filtered out.
- Covers: (c) for code.
- Evidence: used on 10,795 Android Kotlin classes across 7 platforms, producing 9,095 mutants and 571 tests. Engineers accepted 73% of the tests and judged 36% relevant to privacy. Its detector for mutants that change nothing reached precision 0.95 and recall 0.96 after pre-processing.
- Limits: tested on privacy-hardening at one company.
- Sources: https://arxiv.org/abs/2501.12862 and https://engineering.fb.com/2025/09/30/security/llms-are-the-key-to-mutation-testing-and-better-compliance/

**3. Spec-driven test generation (Google Research, 2026). Coding only.**
- What it is: before writing tests, the agent writes down the code's preconditions, postconditions and undefined behaviours as a semi-formal contract. The tests are then built from that contract.
- Covers: (c). As a side effect the contract is a short, readable statement of intended behaviour, which touches (a).
- Evidence: on Google production bugs, compared with a baseline test agent:
  - bug detection rose 9.8 points (p=0.035) and branch coverage 2.5 points (p=0.003);
  - an LLM judge preferred the spec-driven test suites in 77.8% of cases against the baseline and 56.7% against human-written tests.
- Limits: the quality ratings come from an LLM judge, and it was tested in one company's codebase.
- Source: https://research.google/pubs/grounding-ai-agents-in-contracts-an-empirical-evaluation-of-spec-driven-test-generation/ (PDF: https://arxiv.org/pdf/2608.17177)

**4. "Passing tests" is not proof: differential patch testing (PatchDiff, ICSE 2026) and METR's maintainer-merge study. Coding only.**
- What it is: PatchDiff runs an agent's patch side by side with a reference patch and reports where their behaviour differs. METR had real maintainers judge patches that had already passed the tests.
- Covers: (c), as evidence that test-based checks overstate success, plus a method for finding where.
- Evidence:
  - PatchDiff: 29.6% of patches that pass behave differently from the human fix. 27.3% of those differences come from the patch changing more behaviour than the human fix did, which also touches (b). The weaknesses inflate reported solve rates by 6.2 points.
  - METR (March 2026): about half of the patches that pass SWE-bench Verified would not be merged by maintainers. On average, merge decisions run about 24 points below the automated grader. Reasons given: code quality, breaking other code, and not actually fixing the issue.
- Limits: PatchDiff needs a reference to compare against. In METR's study the agents got no chance to fix their patches after feedback.
- Sources: https://arxiv.org/abs/2503.15223 and https://metr.org/notes/2026-03-10-many-swe-bench-passing-prs-would-not-be-merged-into-main/

**5. AI debate for non-expert judges (Khan et al., ICML 2024 best paper)**
- What it is: two expert models each argue for a different answer, and a weaker judge, human or model, picks between them.
- Covers: (c) when the person cannot check the work directly; (a) partly, because the person judges a focused disagreement instead of the whole output. General purpose.
- Evidence: judge accuracy rose to 76% for non-expert models and 88% for humans, from 48% and 60% without debate. Training the debaters to be more persuasive made the judges more accurate, not less.
- Limits: tested on reading-comprehension questions with a fixed answer, not on open-ended builds.
- Overlap: group 1 (agents discussing).
- Source: https://arxiv.org/abs/2402.06782

**6. Prover-verifier games for legibility (OpenAI, 2024)**
- What it is: a training method. The strong model is rewarded for solutions that a small checker can verify, while a "sneaky" model tries to fool the checker. The outputs become easier to check.
- Covers: (a) and (c), by making output checkable rather than just correct.
- Evidence: humans under time pressure checked the trained model's outputs more accurately, and got worse at catching the sneaky model's outputs. So the gain carries over to people.
- Limits: tested only on grade-school maths, and it is a training method, not a product. The thin part is any claim that it works beyond maths.
- Sources: https://arxiv.org/abs/2407.13692 and https://openai.com/index/prover-verifier-games-improve-legibility/

---

## Pain (a): too much output, walls of text

**7. Splitting long text into atomic claims (FActScore, EMNLP 2023, and its successors)**
- What it is: a long output is broken into single claims, and each claim is checked against a source. The result is a list of supported and unsupported claims plus a percentage.
- Covers: (a) and (c) for factual text. Not tied to code.
- Evidence: the automated version's error rate was under 2% compared with human annotators. ChatGPT biographies scored 58%. It scored 6,500 outputs that would have cost about $26K to grade by hand.
- Limits: it checks facts against a source, not whether the reasoning or design is sound.
- Source: https://arxiv.org/abs/2305.14251

**8. Small, single-purpose changes as the unit of review (Google code review study, and the agentic-PR rejection study, 2026). Mostly coding.**
- What it is: review stays tractable when each change is small and does one thing.
- Covers: (a); also (b), since oversized changes get pushed back.
- Evidence:
  - Google: lightweight review of small changes is the norm across 9 million reviewed changes. The specific size and speed figures are in the full paper; I did not check them.
  - Nakashima et al. (654 rejected PRs): "too large to review" appeared only among agent PRs (1.5%, against 0% of human PRs), and earlier work found agent PRs larger in size and scope.
- Limits: the evidence is thin. 68% of rejections gave no reason.
- Sources: https://research.google/pubs/modern-code-review-a-case-study-at-google/ and https://arxiv.org/html/2602.04226v1

---

## Pain (b): the project grows beyond what is needed

**9. Spec-driven development (GitHub Spec Kit, OpenSpec, AWS Kiro), and the 2026 study of how it is actually used**
- What it is: the tools turn the request into requirements, then a plan, then tasks, with a human checkpoint before the code is written. Each piece of work then traces back to a spec.
- Covers: (b), and (c) as traceability. Overlaps with groups 2 and 3.
- Evidence: the study "Spec-Driven Development as Prescribed and as Practiced" (2026) drew on 21 interviews, 99 Reddit posts and 266 repositories. The results are mixed and show no cause and effect.
  - Users report less rework, but cannot separate that from better models. One team said: "We couldn't prove it improved the code."
  - Planning costs 2 to 3 times the tokens.
  - Agents drift from the spec while implementing it, and specs go stale as the code changes.
  - Most users read the specs only in part or hand the review to another AI. Checking relies on tests the agent wrote itself ("verification debt").
- Limits: by this evidence, spec-driven development moves the review burden onto the specs; it does not remove it.
- Sources: https://arxiv.org/pdf/2608.25202 and https://github.github.com/spec-kit/

**10. A gated workflow that checks declared changes against actual ones ("A Gated Spec-Driven Workflow: An Audit-Trail Study of Coding-Agent Work", 2026)**
- What it is: each block of work must declare what it will change. A script compares the declared changes with the actual ones, and independent reviewer agents must pass the work before it moves on.
- Covers: (b) through the undeclared-change check and (c) through reviewer gates. Not limited to code: five of the nine features produced a book, a dossier or a paper.
- Evidence:
  - 247 block checks flagged 11 undeclared changes, 6 of them from a cloud-sync client.
  - The executor agent itself left only one undeclared change, and the check caught it. Its own reports still record unrequested refactoring.
  - 111 reviewer reports produced 508 findings, 75 of them blocking. 15 of 20 artefacts had a blocking finding on first review.
  - About half the reviewer tokens went on re-reviews that were not needed.
- Limits: the evidence is thin. It is an observational study by the workflow's own authors, with no control group, and the data was coded by Claude alone. It cannot show what the gates prevented.
- Overlap: group 3.
- Source: https://arxiv.org/pdf/2611.05094

**Measuring growth itself (GitClear, 2026).** This is evidence of the problem and a set of metrics, not a fix. Over 623 million changes from 2023 to 2026:
- repeated code blocks rose 81%;
- refactoring moves fell from 21% to 3.8% of changed lines;
- copy-and-paste rose to 15.7% of changed lines;
- code that hides errors rose 47%.

It is a vendor report, and it measures code only. Source: https://gitclear.com/the_ai_code_quality_maintainability_gap

---

## What nothing I found seems to solve

- **Showing the result is the most fitting answer compared with the alternatives.** Everything above checks the work against stated requirements, tests or a reference. Nothing checks whether those requirements were the right ones, or compares the chosen solution with the ones that lost.
- **Scope growth outside code.** Measuring and controlling growth is only demonstrated for code: diff sizes, behaviour differences, duplication. For documents, research or plans there is only the self-reported gated workflow (finding 10).
- **Reviewing the checking material itself.** Specs, contracts and requirement trees become a new wall of text. The 2026 practice study finds people skim them or hand them to AI. No validated way to keep that layer small was found.
- **Showing large outputs to a human in a way proven to help understanding.** The legibility and debate results come from maths and reading-comprehension tasks. I found no tested method for summarising or presenting large multi-agent output so that a person verifies it faster and correctly.

Not checked: I could not open OpenAI's "LLM Critics Help Catch LLM Bugs" (CriticGPT, https://arxiv.org/abs/2407.00215), because the fetch needed approval no one was around to give. It may be relevant to (a) and (c), but I left it out because I could not confirm its figures.
