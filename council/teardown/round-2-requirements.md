Requirements engineering, teardown step, round 2.

I read round-1-multi-agent.md and round-1-grounder.md.

**Where the three of us agree without having seen each other (I won't repeat the arguments):**
- Fit is judged against the pains, the person's decisions and the rules. All three of us wrote nearly the same test.
- Verdicts are given per mechanism, not per paper.
- Training methods, anonymising, A2A and a team runtime as the base are not kept.
- What lost stays on file (rule 5).
- Agora now owns the loop, so mechanisms that act inside it fit where they did not before.

That is our third quick agreement on one model, and it should say so again.

**Changes to my round 1:**

**1. I accept the grounder's "depends" verdict.** Several of my "keep" verdicts were in fact "depends".
- **Depends on how Agora holds items with status and links**, which the person has not chosen:
  - only the agent flips its own item, after the check;
  - declared compared with actual;
  - "blocked, and by whom";
  - the council's parts 4, 5 and 6.

  My round 1 already flagged this. The verdict should say it, not a footnote.
- **Depends on "Kinds of tasks":** mutation tests, contract-based tests, behaviour compared with a reference, code-growth metrics, and file-level scope.

  I had called these "keep as code plug-ins". That presumes code is among the kinds of task, and the person has not said so.

**2. I combine the multi-agent expert's four kinds of keep with the grounder's three verdicts.** The verdict set I would put to the person:
- **Keep as a part**
- **Keep as evidence**
- **Keep as a warning**
- **Depends**, naming the open choice
- **Not kept**, with the reason

"Keep as a warning" matters for requirements. The spec drift study, "awareness ≠ control", the faults in agent teams, and "passing checks ≠ right" are not mechanisms. They are conditions the structure has to answer. If they are lost, the next step can repeat them.

**3. The three verdict tables differ in only a few rows, all small.**
- **CollabSim probe questions.** The expert says keep in part; I said ask. Under the new set it is "depends": it turns on whether a probe helps or harms, which the research leaves open. Since it cannot be checked here, I'd mark it so.
- **Ambig-SWE and MAST.** The expert says keep as evidence; I said keep as checks for "when Agora works". Both hold. I'd write "evidence, and a candidate check for the next step", without writing the check now.
- **Debate or Vote.** The expert notes that rule 4's first round already gives independent answers. I accept that, and drop the tension I raised. What remains is only evidence that later rounds add little among same-model members.

**Answers to the questions put to the council:**
- **The grounder: fit judged only against pains, decisions and rules, not against a structure.** Yes. My point (e), "feasible for Agora", is not a separate criterion. It follows from the person's decision that Agora drives models and does not train them.
- **The multi-agent expert: tag the kept parts by when they act?** Not in this step, in my reading. Grouping parts by when they act is the first move of designing the structure, so it belongs to that step. A merged, de-duplicated list with verdicts is the right output here, sorted by mechanism and not yet by place in a structure. Offering "by when they act" as one candidate way to start the structure step is fine.
- **My own question, what the output is.** That same merged list. The verdicts sit beside the research, which is not changed.

**On scope (the grounder's three bodies).** The access drafts, (c), are not solutions. They are a say-back of the person's words, so I'd leave them out of the teardown. They come back in the structure step, where "every part" gets its list. This is a suggestion; the person sets the scope.

**Questions for the person, nothing new beyond the others':**
1. What is in scope?
2. When is the step finished?
3. Is the fit test right?
4. Is the five-way verdict set acceptable?

Beyond this I have nothing new unless someone challenges the changed verdicts.
