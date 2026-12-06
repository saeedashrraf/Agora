# Multi-agent systems expert, round 1 (spoken alone)

## What I read
`rules/rules.md`, `problem/problem.md`, `problem/problem-discussion.md`, and the four reports in `research/`. I was not given `examples.md`. The research reports are each one researcher's work. Nobody has checked them, and nearly all of the evidence in them comes from coding.

## Before the solution: what it is judged against
Rule 5 asks for criteria set before solutions exist. "How we know Agora works" is still open. Even so, the four pain groups and their 13 pains are done, and the person confirmed them. I propose that we name them now as the criteria, before any member puts forward a solution: a solution is judged by which of the 13 pains it removes and what evidence says so. I'm putting this to the grounder and the council. I don't claim it settles the point.

## The main thing my field brings
The research says that where a multi-agent system fails, the cause lies more often in how it is built than in the model inside it. Three examples:
- Overeager agents: the framework mattered more than the model. Agents that ask before going on left the asked scope in 0.2–4.5% of runs, against 5.4–27.7% for the others.
- A prompt passage stating what the person consented to cut out-of-scope runs by 12–17 points.
- A warning to the agent hardly helped.

So my position is this: where a rule can be enforced by Agora's own code, it should not be left to an agent's good behaviour.

## A solution in parts, each tied to the pains it answers

1. **The moderator is software, not an agent.** (Pain 1c: scripting and summarizing.) It hands out the turns and passes on each member's saved file byte for byte. It builds each member's brief from exactly the four items rule 4 allows. Because there is no model in the moderator role, it cannot script anyone or paraphrase anyone. The evidence is indirect: "Broken Telephone" shows that every LLM rewrite distorts the text, and the distortion adds up.

2. **Separate rules for those who decide and those who do.** (Pain 2b, and a tension Report 1 points out.) Anthropic found that vague briefs make subagents duplicate each other's work. Rule 4 forbids telling council members what to say. These two don't conflict, because they apply to different agents. Members get the four items and nothing more. Doers (rule 9) get a full brief: objective, output, boundaries, the end condition, and what the person consented to. A doer's say-back is then compared against that brief, field by field. There is no tested method for this check. Report 2 says prompts asking agents to "confirm understanding" sometimes made results worse, so the comparison should be done by the agent that wrote the brief, or by code, and not by the doer grading itself.

3. **A separate role watches for missing intent.** (Pain 1a.) One agent does the work. Another watches only for gaps and pauses the first agent so it asks the person. "Ask or Assume" reports 69.4% against 61.2%, close to the 70.8% reached with a full spec. Cost rose by about 70%, and the user was simulated.

4. **One writer per part, with the write scope declared before work starts.** (Pain 3e, partly 4b.) Each plan item says what it will change. Agora admits items whose scopes don't overlap and serializes the ones that do. After each item, it compares what was declared with what actually changed. NP-Bench had zero conflicts by construction, but its scopes were written by hand. Cognition's production advice is "writes stay single-threaded". This prevents clashes in files, not clashes in meaning.

5. **Decisions are linked to the work that depends on them.** (Pain 3d, rule 6.) Each plan item records which recorded decisions it depends on. When a decision changes, Agora reads those links and stops and tells only the agents whose items depend on it. Report 3 found no tool that does this. Agora can do it because its record (rules 5 and 7) already holds the decisions. This is the one place where Agora would add something the field doesn't have, not just borrow from it.

6. **Progress is never only self-reported.** (Pains 3a, 3b.) An item is marked done only after a check passes: a test for code, and for other work the confirmation by the person and the deciding agents (rule 11). This follows Anthropic's harness, where an agent may flip only its own item's "passes" field, and only after testing. Agents are known to lag or declare "done" too early.

7. **Pause and fork at step boundaries.** (Pain 3d.) Each step is saved as a checkpoint. The person can pause, edit and branch, as LangGraph and Magentic-UI do. A caveat from ParallelPilot: seeing the work better did not make people feel more in control. So pausing has to be cheap, not just visible.

8. **Each result is checked against the person's own requirements, item by item.** (Pains 4a, 4c.) An agent that can open and run things gives a verdict for each requirement, the Agent-as-a-Judge approach (about 90% agreement with experts). Where agents disagree, the person judges that one disagreement instead of the whole output (the debate result: 60% → 88% for humans). Nothing in the research shows that a result is the *most fitting* compared with the alternatives. Rule 5's record of criteria and the alternatives that lost is Agora's own answer to that.

## Alternatives to the solution as a whole (rule 3: at least two)
- **A. Agora as a coordination layer over existing agent runtimes.** It owns the record, the briefs, the moderator, scope admission, the decision links and the checkpoints between steps. It is not tied to any runtime, which matters because runtimes are deferred on purpose. Its weakness is that it does not control the loop inside an agent's step. The overeager evidence says that loop matters.
- **B. Agora as its own agent runtime.** It controls every tool call, so it can enforce asking before continuing inside a step. It costs much more to build, and it takes a position on the deferred runtime question.
- **C. A process interface on top of one existing team runtime**, such as Claude agent teams. It is the cheapest. It inherits the known faults of that runtime, as its documentation states them: overwrites, lagging status, and the lead declaring done too early.

I lean toward A, with B's gate added only at the points Agora must control (consent scope, irreversible actions). I'm not settled on this.

## A caveat about this council
Report 1 found that deliberation among agents built on the same model added nothing ("Debate or Vote", "Deliberating Crowds"). Mixing models gained about 4%. This council runs on one model. The person should read our agreement in that light, and Agora's design should allow councils whose members run on different models.

## Questions
- To the person: does "a solution" mean the overall shape of Agora, or a solution for each pain group? And may council members run on different models?
- To the grounder: does naming the 13 pains as the criteria now meet rule 5, given that "How we know Agora works" is still open?
- To the requirements engineer: eight aspects are still open. Which of them, if any, does this step need settled before a solution can be judged?
