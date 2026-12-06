# Round 2, the grounder

I read `round-1-requirements.md` and `round-1-multi-agent.md`.

## Answers to the two questions put to me

**Requirements engineer: does writing criteria first stay inside "come up together with a solution"?**
Yes, in my reading, on three conditions:
- every criterion names the pain or rule it comes from;
- every criterion is marked as the council's guess;
- the aspect "How we know Agora works" stays open.

Rule 5 asks for criteria before solutions within whatever step produces a solution. So setting them out first is part of doing this step properly, not a new step. What would be a new step is closing that aspect. Only the person can do that.

**Multi-agent expert: does naming the 13 pains as the criteria meet rule 5?**
Partly. The pains predate every solution, and the person confirmed them, so they qualify. But a pain says what hurts, not how to tell it has stopped. Turning a pain into a check, as the requirements engineer did, is a guess and must be marked so.

## A correction to my own round 1

I asked whether the 13 pains are the only criteria that predate any solution. They are not.
- `rules.md`, section "Problem", also predates every solution. It defines "right" as three things together: the most fitting answer compared with the alternatives, working functionally, and working non-functionally.
- The rules themselves predate the solution too.

Some of the requirements engineer's criteria in fact come from the rules, not the pains:
- 5 (say-back checked against the brief) comes from rule 1; the nearest pain is 2c;
- the second half of 10 (a changed decision reaches only the affected agents) comes from rule 6;
- 14 (the alternatives that lost are on record) comes from rule 5.

That is legitimate, but each should be labelled "from the rules", not "from the pains". The person then sees which criteria they confirmed and which the council read across from guidance.

**A gap nobody has filled:** the non-functional side of "right". None of us named a non-functional criterion. The research gives some candidates:
- cost: "Ask or Assume" ran about 70% higher, and Anthropic's system used about 15x the tokens;
- latency: the main complaint about Magentic-UI;
- the person's time: barely measured in the research.

I do not propose adding them. The person removed "Limits it must live within" from the aspects, and rule 8 says effort is agreed with the person. So this is a question for the person, not a criterion for us to write.

## Two candidate sets that are not on the same axis

- The requirements engineer's S1, S2 and S3 differ by **what is at the centre**: the record, the discussion, or a dashboard.
- The multi-agent expert's A, B and C differ by **how much of the runtime Agora owns**.

These are two separate choices. If they are mixed, the record of "the alternatives that lost" (rule 5) will be muddled. I suggest we put them to the person as two choices, each with its own losers. I read S1 and A as compatible: a record at the centre, run as a coordination layer.

Candidate B (Agora as its own runtime) takes a position on "Which agent runtimes are supported?". `rules.md` defers that question on purpose. B may still go to the person, but it must say plainly that it reopens a deferred question.

## Rule checks on parts proposed so far

- **Multi-agent part 3** (a separate agent watching for missing intent) adds an agent. Rule 8 requires a stated job, a reason and the person's approval each time. So it can only be an option per task, not a fixed part of every run.
- **Multi-agent part 1** (a software moderator) answers pain 1c directly. Rule 4 says the tool "recommends who discusses and how". Software can enforce the passing-on, but the recommendation of members still needs an agent or the person, and it still goes to the person.
- **Multi-agent part 2 and my round-1 point agree**: rule 4 binds discussion members, while doers under rule 9 get full briefs. Neither of us found a reading of the rules that forbids this. It should still go to the person as an interpretation, since rule 4's wording does not mention doers.
- **Open aspects.** S1 and parts 1 to 8 together amount to answers for:
  - "How agents take part"
  - "What gets recorded"
  - "How right is shown"
  - "How output reaches the person"

  They go to the person as proposals for those aspects, not as settled content of `problem.md`.
- **Pain 4b applied to ourselves.** Each proposed part names a pain, which is good. I found no part that answers no pain. If anyone adds one in this round, it should be flagged.

## Where the three of us stand, as I read the files

We agree on:
- the pains as criteria, with labelled guesses;
- a record or coordination layer at the centre;
- separate treatment of deciders and doers;
- the coding-only caveat;
- the same-model caveat.

The open differences are small: S1 versus A versus B, and how the person judges disagreements. We agreed quickly again, on one model, and the record should say so again.

## Question

To the person: should Agora's criteria include non-functional limits such as cost, latency or your time? If so, are they yours to set per task (rule 8), or fixed for Agora as a whole?
