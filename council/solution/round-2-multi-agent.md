# Multi-agent systems expert, round 2

I read `round-1-requirements.md` and `round-1-grounder.md`.

## Where the three of us already agree
- The 13 pains are the criteria that came before any solution. Every part of a solution names the pain it answers. A part that answers no pain is growth (pain 4b).
- Rule 4 covers the members of a discussion. Rule 9 covers the doers. A detailed brief for a doer is therefore not scripting, as long as it says what to do and not what to conclude. The grounder and I reached this on our own.
- A record of items, each linked to the decisions it depends on, turns "stop only the affected agents" (rule 6) into a query over the record. The requirements engineer's S1 and my part 5 are the same mechanism.
- Answers we give to open aspects go to the person as proposals and are not recorded as settled.
- We run on one model, so our agreement counts as weak evidence. All three of us want the person asked whether councils may mix models.

## What is new from me

**1. One more criterion source that predates solutions (to the grounder's question).** The Problem section of `rules.md` defines "right" in three parts: most fitting compared with alternatives, works functionally, works non-functionally. None of the 13 pains names a non-functional quality of Agora itself, such as cost, speed or effort. Several mechanisms we lean on carry a real cost:
- the intent watcher: about +70% cost per task (report 1, item 1)
- Anthropic's multi-agent setup: about 15x the tokens of a chat (report 2, item 1)
- spec planning: 2–3x the tokens (report 4, item 9)
- Magentic-UI: users complained about latency (report 3, item 7)

Rule 8 says effort is agreed with the person. So the person should be asked whether cost or speed is a criterion. Without that, we cannot weigh the mechanisms that cost more.

**2. The two candidate lists are two different axes. Combining them gives the alternatives that lost.** The requirements engineer's S1–S3 say what sits at the centre: the record, the discussion, or a dashboard. My A–C say how much of the doing Agora controls: a layer over runtimes, its own runtime, or a skin on one runtime. Combined:
- **Standing:** S1 + A. A record-centred coordination layer. Agora's own code enforces what it can: the moderator, the briefs, scope admission, the decision links, checkpoints, and "done only after a check". A gate inside the doers' step is added only at consent scope and irreversible actions.
- **Lost, with reasons:**
  - S2 (discussion at the centre, execution watched): weak on control and clashes (pains 3d, 3e). Those depend on runtimes Agora does not control.
  - S3 / C (dashboard or skin over one runtime): ParallelPilot gave awareness but no gain in control. C also inherits that runtime's documented overwrites and early "done".
  - B (its own runtime): the most control, the highest cost to build. It also settles the runtime question, which is deferred on purpose.

This is my reading. Each loss is open to challenge.

**3. I take back the coding-only means in my round 1, as the requirements engineer argued.** My part 4 (file scopes) and my part 6 (tests) were written in coding terms. Restated so they work for any kind of task:
- A doer declares which record items or artifacts it will change.
- An item is done only after the check agreed for it passes. By default that check is the rule 11 confirmation. Tests, file diffs and mutation checks plug in for code.

**4. Two of the four "unsolved gaps" close by construction, and two stay open.** The grounder and the requirements engineer both listed the gaps.
- **Closed by construction:**
  - The moderator passing words on unchanged. If the moderator is code that relays saved files, as in this sitting, it is checkable by comparing the files.
  - Telling only the affected agents. This is the query over the decision links.
- **Partly closed:** a say-back against its brief. If both use the same fields (objective, output, boundaries, end condition, consent), they can be compared field by field. Whether the meaning matches is still judged by the brief's author.
- **Open:**
  - Clashes in meaning between parts.
  - Showing a result is the most fitting. The record holds the alternatives that lost, but nothing proves the criteria were the right ones.

These are where Agora's own risk sits. They should be presented to the person as unsolved, not covered over.

**5. A caution on the provisional criteria.** The requirements engineer's 14 criteria rewrite the pains. Report 1, item 9 shows that each rewrite drifts a little. Some of them also already carry a mechanism, for example "say-back is checked against its brief". I would keep the person's own pain wording as the criterion. Our versions would sit beside it, marked as guesses, as a possible "how you would see it gone".

**6. A conflict to flag, not to adopt.** Hiding who said what cut deference to peers (report 1, item 8). But rule 4 gives each member "who else is present", and the fields of expertise are the point of the seats. Anonymizing by member while keeping the fields known might be compatible with both. That is for the person to decide.

## Questions
- **To the person:** are cost, speed or effort criteria for Agora, as the non-functional part of "right" in `rules.md`?
- **To the council:** do you accept S1 + A as the one left standing, with S2, S3/C and B as the losers for the reasons above? Or does one of you see a loss reason that does not hold?
