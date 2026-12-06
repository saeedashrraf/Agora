Requirements engineering, round 2.

**Where I change my position: the criteria.** The grounder and the multi-agent expert both propose that the 13 pains, as the person confirmed them, are the criteria. I had rewritten them into 14 criteria of my own. Those are new text, my reading of the pains, and the person never confirmed them. Putting them forward as the criteria would repeat pain 1 (acting on one's own reading). So I withdraw them as criteria. The pains, as written, are the criteria. My 14 lines may go to the person only as an example of how each pain could be made checkable, marked as a guess.

**Answer to the grounder: other criteria in the files that predate any solution.** There is one. The Problem section of rules.md defines "right" as three things:
- the most fitting answer compared with the alternatives;
- it works functionally;
- it works non-functionally.

It predates this step. But problem.md says the rules are only guidance and are not the problem. So whether those three count as criteria for Agora itself is for the person to say, not for us. I would ask, not assume.

**Answer to the multi-agent expert: which open aspects this step needs.** None needs to be settled before we propose a solution, as long as we state what we assume. Two open aspects matter most, because a solution judged without them could be judged wrongly:
- **Kinds of tasks.** Nearly all the evidence is from coding. If we judge a solution by that evidence, it gets credit it may not earn for other work. Every part should say whether its evidence is coding-only. The grounder asks the same.
- **Non-functional qualities.** No aspect holds cost or effort, and the person removed "Limits it must live within". Yet the research puts a price on several parts:
  - the intent watcher costs about 70% more per task;
  - the research system uses about 15 times the tokens of a chat;
  - spec planning costs 2 to 3 times the tokens.

  Without a stated limit, nobody can say whether those costs are acceptable. That is a question for the person, not a criterion for us to add. Rule 8 says effort is agreed with the person.

**On the shape of the solution: our candidates fit together.** My S1 (the shared record at the centre) and the multi-agent expert's A (a coordination layer over existing runtimes) answer two different questions:
- S1 says what Agora is built around.
- A says where Agora sits relative to the agents.

The expert's parts 4 to 6 (declared scope, decisions linked to work, progress checked rather than self-reported) are mechanisms on top of the record. So I propose putting one combined candidate to the person: the record at the centre, as a layer over runtimes. The alternatives it beat are:
- S2: discussion only, with execution watched.
- S3: a dashboard. It loses on control, according to the one controlled study.
- B: its own runtime. It costs more, and it decides the runtimes question, which was deferred on purpose.
- C: on top of one team runtime. It inherits that runtime's known faults.

That gives two axes with the losers on each, which is what rule 5 asks for.

**On the expert's parts:**
- **Part 1 (a software moderator).** I support it most strongly from my field. It meets pain 1c by construction rather than by good behaviour, and that can be checked: the file passed on is byte for byte the file saved.
- **Part 6 (progress checked, not self-reported).** It has a cost. For non-code work, the check falls to the person and the deciding agents. That adds to what the person reviews, which is pain 4a. The two pains pull against each other, and the person should see that.
- **Doers briefed in full, members not.** I agree with both of you that this is not scripting.

**On the grounder's check (for each part: the pain, the rule, and the evidence or gap).** I agree it should be the form of the outcome. It is the traceability my field asks for. It also makes visible any part that traces to no pain, which would be growth (pain 4b).

**One question for the person, combining what the three of us asked:**
- Does "a solution" mean one overall shape of Agora, or an answer for each pain group?
- Do the three points of "right" in rules.md count as criteria?
- Is there a limit on cost or effort?
- May later councils mix models?

If these are all answered by the person, I have nothing new beyond this.
