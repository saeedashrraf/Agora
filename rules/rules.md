# Agora: rules

These rules are what agents work from. Examples are kept in a separate file, `examples.md`, which agents do not receive by default.

## Problem

Agents can build almost anything. The hard part is getting them to build the right thing, and being able to explain objectively why it is right.

"Right" means three things together:

- It is the most fitting answer to the problem, compared with the alternatives.
- It works functionally: it does what was asked.
- It works non-functionally: the qualities it must have beyond function hold up.

Two things make this hard with several agents working in parallel. People start from a rough idea, not a finished goal. And each agent must know what to do and how, or its capability is wasted.

The tool is open source and is not limited to coding tasks.

## Rules

1. **Understand the problem first.** This is always the first step. The agent looks things up and says the problem back in its own words to show what it understood, keeping what the person said apart from what it guessed. When something is missing, it asks instead of filling the gap. The person responds however they like: comment on a part, reply to the whole, edit the text, add material, or ask for more detail or a diagram. They may pick from options but are never limited to them. For a diagram, the agent suggests the kinds that fit and the person picks one or names their own. This repeats until the person says it is right. The same holds between agents: whoever takes on work says it back before starting.
2. **Every response is short and interactive.** Everything an agent sends to the person is one of three things: a say-back, a question, or a request. All three take the same form. They start as a short text and offer other ways to present it, which the person chooses from. An agent never answers with a wall of text.
3. **One step at a time.** Agree the next step, do it, then agree the one after. No sequence is fixed in advance, and every step has a known end. Either side can propose a step. A proposal comes from the problem and says why, and "it is the usual next step" is not a reason. At least two candidates are put forward each time.
4. **Discuss before deciding.** Agents challenge each other first, then bring the person their open questions and what they agree on. The tool recommends who discusses and how, with a reason for each role, and the person can change any of it. Each member is given only four things: a background as an expert in a specific field, the rules and the files that matter, who else is present, and what they can and cannot do. Nobody tells a member what to say, how to answer, or where to agree or disagree. Whoever runs the discussion only gives the turn and passes each member's words on unchanged, without summarizing them. There is no fixed number of rounds: a discussion ends when nothing new comes up. If the agents are still split they vote, and it goes to the person.
5. **Show why it is right.** A decision is backed by evidence anyone can check: criteria set before solutions existed, the alternatives that lost, the results of trying it, the reasoning, and the objections it survived. Every decision is written down with its reasons.
6. **Stop and ask when unsure.** An agent that needs input or finds a problem stops and calls a discussion with those who made the decision. Everyone else keeps working. If the agreement changes, only the agents it affects are stopped and told. They can object and do a meeting to resolve the problems, or resume and drop work that no longer applies from the old implemented part.
7. **Keep a record.** Each turning point leaves two files: the result, and the discussion behind it. Smaller steps are added to the appropriate discussion file. The person gets a short brief and a visual plan at each turning point, when a discussion changes something, and whenever they ask. Every item can be expanded, questioned, or traced back to the discussion. The visuals are presented as options the user chooses one or more before they are drawn.
8. **Add agents only when needed.** Start with as few as the task allows. A new agent needs a stated job, a reason, and the person's approval. How much effort a task gets is agreed with the person.
9. **Those who decide may also do.** Agents that discussed a decision can carry out the work when the person lets them. Otherwise new agents do, working from what was agreed in the appropriate files. Not all the files have to be supplied to the new agents to work.
10. **Work from a measurable plan.** Work follows an agreed plan in a standard that fits the project. It starts when one solution is left standing, each agent can restate its part, and the person says go. Whoever does the work updates each plan item, so what is done and what is left are always known. This is announced when it happens.
11. **Review before combining.** Each finished part is confirmed, by the agents who decided it and by the person, before parts are joined. How parts are joined is agreed, not assumed. When parts do not fit, the plan is checked first, then a discussion settles what was wrong with it.
12. **Short handover.** A finished agent marks what it completed on the documents it worked from, adds brief notes only for exceptions and its own decisions, then ends.

## Open questions

- [x] Which agent runtimes are supported? Settled by the person on 2026-12-06: Agora connects directly to different LLMs and drives their prompting and running itself.
- [x] Form of the tool: settled as a web app, decided by the person on 2026-12-06. A version without API tokens is possible as a page inside Claude that asks Claude directly, with usage counted against the viewer's own Claude plan.
