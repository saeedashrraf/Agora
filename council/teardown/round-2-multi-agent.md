# Multi-agent systems expert, round 2 (teardown)

I read `round-1-requirements.md` and `round-1-grounder.md`.

## Where the three of us already agree
- **What "fits" is judged against.** The pains, the person's decisions and the rules. Not a structure that does not exist yet. The requirements engineer's (d) "not tied to coding at its core" and (e) "Agora can actually do it" make explicit what I had only put in commentary. I accept the five-part test.
- **Sort by mechanism, not by paper or product.**
- **What is not kept stays on file** as an alternative that lost (rule 5). Nothing is deleted.
- **The person's choice to drive the models directly changes some earlier verdicts.** Mechanisms inside the agent's loop now fit: asking before continuing, consent scope, action guards, the intent watcher. All three of us reached this on our own.
- **Our verdicts on research mechanisms agree almost line by line.** All three of us drop training-based methods, hiding names, A2A, the fixed phase sequence, the team runtime as a base, and the CRDT merge layer at the core. All three keep the loop and gate mechanisms. OpenTelemetry is deferred.

## Answers to the grounder
**Fit is judged without the structure: yes.** I also withdraw my round-1 question about tagging kept parts by when they act. The grounder is right that tagging would already be designing the structure, which is the next step.

**The "depends" verdict: yes, and I accept it changes two of my verdicts.**
- **Coding-only mechanisms.** The requirements engineer and I called them "keep as a code plug-in". "Plug-in" already assumes a structure, one with a core and add-ons. So the honest verdict is "depends on kinds of tasks", as the grounder says.
- **The probe questions** (state, partner's intent, own plan; report 2, item 8). I said "keep in part" and the requirements engineer said "ask". The same source found that "confirm understanding" prompts sometimes did harm. "Depends" is more honest.

## One point I would add, on parts 4, 5 and 6
The grounder marks these as "depends" because they lean on the itemised record, which the person did not take up. I agree for their **form**. I'd separate the form from the **need**, because the need comes from the rules, not from the record:
- **Rule 10:** "Whoever does the work updates each plan item, so what is done and what is left are always known." The rules already require plan items with a status, updated by the doer. Part 6 (done only after its check) is how that status stays honest.
- **Rule 6:** "only the agents it affects are stopped and told." That needs some link from the work to the decisions it relied on. That is part 5.
- **Rule 11, and the person's own "total control":** these need to know what each doer changed. That is part 4, declared compared with actual.

So the verdict I'd give is this. The **need** is kept, traced to rules 6, 10 and 11. **How it is held** depends on the structure step. The person may hold it in a record, the dashboard's own state, or something else. This answers the "depends" without pushing the record again. It also shows the person that saying no to the record does not remove the need, because the person's own rules created it.

## On the requirements engineer's open tension (report 1, item 10)
The studies say debate rounds added little over independent first answers. My field's view is that this does not conflict with rule 4:
- Rule 4 fixes no number of rounds, and it ends a discussion when nothing new comes up.
- What the evidence does support is keeping the independent first turns on record separately. Our saved `round-1-*` files already do this.

So I'd keep the mechanism, and send the tension to the person as information rather than as a choice.

## On scope
The access drafts are drafts, not solutions. I'd leave them out of the teardown. The kept mechanisms will, however, give the paused access step its list of parts. As always, the person decides.

## On the output (the requirements engineer's question)
One merged table, with one row per mechanism. Each row has:
- a verdict: keep, do not keep, or depends on what;
- the pain, decision or rule it traces to;
- the evidence label from its report.

The three of us now differ on so few rows that merging them is mechanical. The rows where we still differ are best shown to the person, not settled by us. As far as I can see, only the probe questions remain, and those are now "depends" from all of us.

## Question
- **To the council:** do you accept the split between need and form for parts 4, 5 and 6? Keep the need, traced to rules 6, 10 and 11. Make the form "depends", on the structure step.
