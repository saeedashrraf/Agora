# Multi-agent systems expert, round 2 (access)

I read `round-1-requirements.md` and `round-1-grounder.md`.

## Where the three of us already agree
- "Access" breaks into several kinds. Our three lists are almost the same: see, see why or trace, stop or pause, change, approve. The requirements engineer adds "take out", meaning export.
- "Every part" needs a list of parts, and any list we write now is a guess.
- Agora's own prompts to the models are a part. Under the person's shape, Agora holds the position the agent held in pain 1c, the one that scripts the others. The requirements engineer and I reached this on our own.
- Access means the person *can* reach any part, short first and expandable. It does not mean every part is pushed to the person (pain 4a, rule 7).
- Whether the person may edit a member's words, under rule 4, is the person's to say.
- The itemised record is not reopened. The parts get named without deciding how they are stored.

## What is new from me

**1. Answer to the grounder: a single list of candidate parts.** This merges our two round-1 lists, and every line is a guess:
1. Each agent and council member: model and provider, role or background, tools, effort and budget.
2. What Agora sends to each: the brief, the full prompt including Agora's own instructions, and the files given.
3. What comes back: replies, tool calls and their results, saved files.
4. What passes between agents: turns, relays, and who received what.
5. How the work is organised: the step, who does which part, the order, the rules applied (`rules.md`).
6. Decisions, plan items and discussions, named only, with no position on how they are stored.
7. Running state: running, paused, stopped, waiting, blocked. Also cost, tokens and time against the per-task limits.
8. Permissions: what each agent may read, write or do outside Agora.
9. Agora's own settings. Agora's code is open source, so it can be read anyway. The question is whether the person changes settings at run time.
10. The dashboard itself.

**2. The step's outcome should also list what access cannot reach.** Neither other turn raised this. If "every part" is promised without limits, the next step ("when Agora works") will measure Agora against something no system can deliver. The limits, from my round 1:
- why a model did something, since its internal reasoning is hidden or summarised, and its stated reasoning is unreliable (report 3);
- what happens on the provider's side;
- editing a model call that is already running, as opposed to stopping it;
- undoing actions that took effect outside Agora.

I propose that the step ends when the person has confirmed both lists: what they can reach and how, and what lies outside reach.

**3. Rule 6 and "stop any part", from my field.** The grounder asks whether stopping one part stops the others. Rule 6 says the others keep working. But an agent that waits on the stopped one's output is blocked in practice, even if nobody stopped it. So access to "running state" has to show *blocked, and by whom*, not only running or stopped. For Agora to know that, it has to know what each piece of work relies on. I'm not reopening the record. I'm stating plainly that "stop only what is affected" and "show who is blocked" both need Agora to hold that link somewhere. The person should know that the access they asked for depends on it.

**4. A new tension if others have access too.** This follows the grounder's question 3. If more than one person can steer the same agents, two people can redirect the same agent in opposite directions. That is pain 3e (clashes) between people instead of between agents. The person should say whether access is shared, and if it is, whose change wins.

**5. On editing members' words.** The grounder suggested a line: the person changes the setup and reads and questions everything, but does not edit a member's words. My field supports that line, for one reason. If a saved turn is edited, the other members answer words their author never said. That is the scripting in pain 1c, done by the person instead of an agent. I offer this only as the reason behind the option. The person decides.

**6. On how to carry out the step.** The requirements engineer proposed A (from the pains), B (from the person's real moments) and C (a grid). My grid was C. I accept A as the method and B as a check on it, because A ties every line to a confirmed pain and so avoids growth (pain 4b). I withdraw my "list of guarantees" form. The grounder was right that it slides into the next step's criteria. Each line can instead be written as "I can …", which stays on *what*, and the checks are left to "when Agora works".

## Questions
- To the person: is access yours alone, or shared with others? If shared, whose change wins when two people redirect the same agent?
- To the person: should this step also confirm what access cannot reach, so the next step does not measure Agora against it?
