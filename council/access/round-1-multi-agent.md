# Multi-agent systems expert, round 1 (spoken alone)

I read `rules/rules.md`, `problem/problem.md`, `problem/problem-discussion.md`, the four research reports, and `council/solution/` (the result with the person's decisions, and the nine turns).

## What changed, and why it matters for this step
The person chose that Agora connects directly to the LLMs and drives their prompting and running itself. The council had recommended a layer over existing runtimes. That layer could not see inside another runtime's loop. Agora driving the models can, because every request to a model and every reply from it passes through Agora. So "access over every part" can be met by construction rather than by asking agents to report on themselves. This step decides what that construction has to cover.

## The parts of the system, as my field sees them
These are my reading of "every part". The person may add to it or remove from it.

1. **Agents.** For each agent: which model and provider, its role or background, its effort and budget, and the tools it may use.
2. **What each agent is given.** The exact text sent to the model: the system prompt, the messages, and the files included. This includes **Agora's own prompts**, the instructions Agora itself adds when it drives a model.
3. **What each agent produces.** Its replies, its tool calls and their results, and its saved files.
4. **Between agents.** Who sends what to whom, in which order, and whether it arrives unchanged. In a council this is the turn-giving and the relay.
5. **How the work is organised.** The current step, who does which part, the order, and the rules Agora applies (for example `rules.md` and the council setup).
6. **Shared state.** The files, decisions and plan items that agents read and change.
7. **Running.** For each agent and for the whole: running, paused, stopped, waiting for the person. Also cost, tokens and time so far.
8. **Permissions.** What each agent may read, write or do outside Agora.

## What "access" can mean, for each part
My reading, offered as options, not a definition:
- **See** it, at any level from a one-line summary down to the exact bytes.
- **Trace** it: where it came from, and what depends on it.
- **Change** it: before a run, between steps, or during a run.
- **Stop, pause, resume or branch** it.
- **Approve** it before it takes effect.

Each part can be combined with each kind of access at three points in time: before, during and after a run. The person could mark which combinations they want. That is one way to write the definition down.

A second way is a short list of guarantees, for example:
- "No text reaches any model that I cannot see."
- "Nothing an agent does is hidden from me."
- "I can stop any one agent without stopping the others."
- "Every change, mine or an agent's, is kept with who made it, and the earlier version survives."

The grid is more complete. The guarantees are shorter and easier to check. These are two candidates for the form the definition takes.

## Limits the person should know about, from the research and from how LLMs work
- **The model's own thinking is not fully reachable.** Providers hide or summarise internal reasoning. Report 3 also notes that agents' stated reasoning was unreliable. Access can be complete over inputs, outputs and actions. It cannot be complete over why a model did something.
- **The provider's side is outside reach.** That includes the provider's own hidden instructions, its filters and changes to its models.
- **Stopping during a call ends the call. It does not edit it.** A change takes effect at the next call.
- **Actions outside Agora cannot be undone by branching.** LangGraph's documentation says the same: branching does not roll back side effects. Access to "undo" ends at Agora's boundary.

## Tensions this step should resolve or hand to the person
- **Access against too much to review (pain 4a).** Seeing every part must not mean being shown every part. The research suggests access should be on demand: short by default and expandable down to the raw text (rule 7, "every item can be expanded"). ParallelPilot also found that being able to see the work did not give people control. So acting on what you see has to be as cheap as seeing it.
- **The person changing things against the record.** If the person edits an agent's brief, output or a shared file, the original and the edit should both be kept, the edit marked as the person's. Otherwise access undoes traceability (pain 3c).
- **The person's edits against rule 4.** Rule 4 says nobody tells a member what to say. Does that bind the person too? For example, may the person edit a council member's brief or turn? This is for the person to answer.
- **A change while agents are running.** "Stop only the agents it affects" (rule 6) needs Agora to know what depends on what. The person did not take up the itemised record. So the step should say how Agora knows which agents a change affects. Some link from each piece of work to what it relied on is needed.

## Questions
- **To the person:** does "every part" include Agora's own prompts and its own logic, to see only or also to change?
- **To the person:** must you be able to change things during a run, or are changes between steps enough?
- **To the person:** when you edit a member's brief or words, does rule 4 apply to you?
- **To the council:** should the definition be written as the grid of parts, access and time, or as a list of guarantees, or both? Each would also serve the next step, "when Agora works", as something to check against.
