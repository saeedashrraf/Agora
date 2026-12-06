Requirements engineering, round 1.

**What I read.** rules.md, problem.md, problem-discussion.md, and the four research reports. I did not read examples.md, because it is not among the files given for this sitting.

**A rules problem with this step, which I raise but do not settle.** Rule 5 asks for "criteria set before solutions existed". "How we know Agora works" and "How right is shown" are both still open. So any solution we put forward now would come before its criteria. I see two ways to deal with that:
- (i) Inside this step, write a short set of provisional criteria first. Each criterion comes straight from one of the 13 pains and is marked as the council's guess. Only then compare solutions against them.
- (ii) Tell the person that a solution step comes before its criteria, and let them choose.

I lean to (i). It keeps the person's step and still puts the criteria first. The grounder should judge whether (i) stays inside the current step.

**Provisional criteria (my guess, one per pain, for the person to confirm or change).** Agora is working when the person can see that:
1. Every gap an agent hits is either asked about or marked as a guess. No silent assumptions.
2. Nothing is done that does not trace back to something the person approved.
3. A member's words reach the others and the person unchanged, and nobody briefs a member on what to say.
4. A split of the work has no gaps and no overlaps that anyone could check for.
5. Each agent's say-back is checked against its brief before it starts.
6. Differences in how agents understand the task show up before work, not after.
7. Each agent's state and progress can be seen without asking the agent.
8. What the project contains and still needs can be seen at any time.
9. Every piece of work traces to a written requirement or decision.
10. The person can stop or redirect any one agent, and a changed decision reaches only the agents it affects.
11. Clashes are prevented or caught before parts are joined.
12. Each thing the person must review is short and can be expanded.
13. Growth beyond scope, meaning work that traces to nothing, is detected.
14. The result can be checked requirement by requirement against what was agreed, and the alternatives that lost are on record.

**Solution candidates (concept level: how Agora works as a whole, not screens or technology).**

**S1. The shared record is the centre.**
- Agora is built around one itemised record: problem, requirements, decisions, plan items. Every item carries:
  - where it came from (the person's words or an agent's guess)
  - its status
  - its owner
  - links to the discussion behind it and to the items it depends on
- Agents get their brief as a set of items. They say it back against those items and report progress by changing item status.
- The person steers by approving items at the gate of each step.
- Verification is done item by item, against the item tree. This is the Agent-as-a-Judge style in research 4, finding 1.
- How it meets the criteria:
  - Run-ahead (2) and growth (13) become checkable as "work with no item behind it". The gated workflow (research 3, finding 6 and research 4, finding 10) and the "scope of consent" result (research 1, finding 5) point this way.
  - "Notify only affected agents" (10) is listed as unsolved in research 3. It becomes a query over the item links: the agents affected are those owning items downstream of the changed decision.
  - Councils feed decisions into the record. Their words are stored as files, not relayed.
- Main risk, from the research: specs drift, go stale, and become a new wall of text that people skim (research 3, finding 5 and research 4, finding 9). Criterion 12 has to apply to the record itself: items short, expanded only on request.

**S2. The discussion is the centre; execution is delegated.**
- Agora is mainly a place for councils and the person to decide. Execution is handed to existing runtimes (for example agent teams), and Agora watches it through standard traces (OpenTelemetry, A2A; research 3, finding 2).
- It is lighter to build.
- It is weak on criteria 7 to 11. Those depend on runtimes Agora does not control, and the open question on runtimes in rules.md is deferred.

**S3. A supervision dashboard over existing tools** (ParallelPilot-like, research 3, finding 1).
- This is the strongest evidence for awareness.
- The same study found no gain in control or in intervention success. It fails criterion 10, and does little for groups 1 and 2.

My current reading is that S1 meets the most criteria and S3 the fewest. That is a reading, not a decision.

**Points that apply to any solution:**
- **Coding evidence.** Almost all the evidence is from coding: git, tests, file scopes. rules.md says Agora is not limited to coding, and "Kinds of tasks" is open. So no core mechanism should depend on coding-only means. Those belong to task kinds that plug in.
- **Councils on one model.** Research 1, finding 10 reports that groups built on one model gained nothing from deliberating, while mixed-model groups gained a little. Finding 8 reports that hiding who said what cut deference to peers. This bears on how Agora runs councils (rule 4), and on this council: we three run on one model, as the record already notes.
- **The research is unchecked.** The research was read by one researcher per group and checked by no one else. Our claims built on it carry that limit.
- **Gaps the research left open.** Four things are what Agora would have to invent, so they are its main risk:
  - checking a say-back against a brief
  - semantic clashes
  - trustworthy progress
  - comparing a chosen solution with the ones that lost

**Questions:**
- To the person: by "a solution", do you mean how Agora works as a whole (the concept), or something more concrete? I assumed the concept.
- To the person: may the council set provisional criteria from the pains before comparing solutions, as above? Or do you want to set them yourself?
- To the grounder: does writing criteria first stay inside "come up together with a solution", or is it a separate step that needs the person's agreement?
