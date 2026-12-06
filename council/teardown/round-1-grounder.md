# Round 1, the grounder (council on the teardown)

I read `rules/rules.md`, `problem/problem.md`, `problem/problem-discussion.md`, the four research reports, and `council/solution/` and `council/access/`, each result with the turns beside it. I did not read `rules/examples.md`, because it is not among the files for this sitting.

## Where we are, by the files

- **The step**, in the person's words: "Are we ready or do we need to tear down the old solutions to see what fits and keep and what doesn't fit to not keep?" The person chose the teardown, done by the council.
- **What was not chosen:** two other candidates, "a teardown with a check of sources" and "going straight to structure" (record, last entry). So nobody checks the research sources in this step. Every finding keeps its label "one researcher, unchecked".
- **The access step is paused, not finished.** The person's newest words on it: "We need to define the system overall structure and architecture and what total control would mean for every part." The record gives that as coming after this step.
- **The person's wider order:** the problem, the solutions already tried, what it means when Agora works, the implementation, building. A teardown of solutions already tried sits in the second of these.

## What the rules ask of this step

1. **A known end (rule 3).** None is stated yet. My guess, for the person to set: every old solution in scope has a verdict, and the person has confirmed the verdicts. Each verdict gives a reason traced to a pain or to one of the person's decisions.

2. **"Fit" needs something to fit against, and it must predate this step (rule 5).** I find only these in the files:
   - **The 13 pains**, in the person's wording.
   - **The person's decisions:**
     - Agora connects directly to different LLMs and drives their prompting and running;
     - the person steers from a dashboard;
     - whoever runs a project has access;
     - limits are set per task with the person;
     - councils may mix models;
     - the three parts of "right" are derived from the pains and the solutions already tried;
     - the order of work.
   - **The person's words on total control:** "what total control would mean for every part".
   - **The rules.**

   The structure and architecture are not on that list. They come next. So nothing can be judged to fit a structure that does not exist yet.

3. **A third verdict, so we don't design the structure early.** Some items will clearly fit the pains and decisions, and some clearly won't. Many will depend on a structure not yet chosen. I propose three verdicts:
   - keep;
   - do not keep;
   - **depends**, naming the open choice it depends on.

   Otherwise we either decide the architecture inside this step, which runs ahead (pain 1b), or force a verdict we can't support.

4. **"Tear down" does not mean erase (rules 5 and 7).** What is not kept stays on file with its reason. Rule 5 asks for the alternatives that lost, and these are them. Nothing in `research/` or in the earlier results is deleted. The verdicts sit beside them.

5. **The person's decisions are measured against, not re-argued.** Where an old council recommendation conflicts with what the person chose, the verdict is "does not fit the person's decision", and the council's reasons stay on file. This covers:
   - S1 against the dashboard;
   - A against driving the LLMs directly;
   - the itemised record, offered and not taken up;
   - hiding names, not chosen.

   One exception: where the person's choice leaves an earlier objection standing, the objection is kept as a risk, not as a reason to reverse. Example: the dashboard was found to give awareness without control. The person's "total control" answers this in intent, but nothing yet shows how.

## Where the old solutions sit, and why scope needs the person

There are at least three bodies of "old solutions":
- **(a)** the solutions found in the research, about 40 findings across four reports, sorted by pain and not by solution;
- **(b)** the council's solution result: the two choices with their losers, and parts 1 to 8;
- **(c)** the access say-back: kinds of access, candidate parts, limits. These are drafts, not solutions.

The record's reason for the teardown ("the research was sorted by pain and not by solution, and several findings had been judged against a shape the person did not choose") points at (a) and (b). Whether (c) is in scope is not stated.

## Things the teardown should watch for

- **Items that lean on what the person did not take up.** Parts 4, 5 and 6 of the solution result lean on items or links of some kind:
  - part 4: declarations name record items;
  - part 5: plan items link to decisions;
  - part 6: an item is done after its check.

  Without the itemised record, these are "depends", not "keep". The person needs to see this plainly, without the record being pushed again.
- **The person's choice changes some verdicts in the other direction.** Several findings were judged weak for a layer that "does not control the loop inside an agent's step" (solution, round 1, multi-agent). Agora now drives the models itself. Findings about the loop may now fit where they did not before: asking before continuing, consent scope, action guards, intent watcher. The teardown should look again at what lost for that reason, not only at what won.
- **Coding-only items.** Mutation testing, PatchDiff and file scopes rest on code. The person has not settled "Kinds of tasks", and `rules.md` says Agora is not limited to coding. So these are "depends", on kinds of tasks, rather than keep or drop.
- **Same unit throughout.** A verdict should be per mechanism, not per paper. One report can hold a mechanism that fits and one that doesn't. MAST, for example, is diagnosis, while its "check against the goal" step is a mechanism.

## Questions

**To the person:**
1. Which old solutions are in scope: the research findings, the council's solution result, the access drafts, or all three?
2. When is this step finished? For example: every item in scope has keep, do not keep or depends, with a reason, and you have confirmed them. You are not limited to that.

**To the council:**
- Do you agree that fit is judged only against the pains, the person's decisions and the rules, and not against a structure we have yet to define?
- Do you agree to the "depends" verdict for items whose fit turns on that structure?
