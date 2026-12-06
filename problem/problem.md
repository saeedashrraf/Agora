# Agora: problem definition

The problem at hand is building Agora, the web app. This file defines that problem. It is separate from `rules.md`, which only guides how we get there.

Status: in progress. Two aspects are done, eight are open.

## Aspects to cover

- [x] What goes wrong today
- [x] Who it is for
- [ ] What the person does in it
- [ ] How agents take part
- [ ] How output reaches the person
- [ ] What gets recorded
- [ ] How right is shown
- [ ] Where it runs (settled so far: a web app that connects directly to different LLMs and drives their prompting and running; the person steers from a dashboard)
- [ ] Kinds of tasks
- [ ] How we know Agora works

## What goes wrong today

Four groups of pain when working with several agents.

### 1. Agents act on their own reading

- The agent assumes instead of asking.
- They do things I didn't ask for and run ahead.
- An agent that sets up other agents scripts them: it tells them what to say and where to disagree, and summarizes them in its own words, so the discussion is its own and not theirs.

### 2. Agents don't get the right part or the same understanding

- Splitting one task between agents is hard.
- It is hard to tell each agent what to do and how, so its ability is wasted.
- Nothing shows whether agents understand the task the same way.

### 3. I lose sight and control of the work

- I can't tell what each agent is doing or how far it is.
- It is hard to keep track of what the project contains and still needs in the next steps.
- It becomes a black box, with no specification, requirements, or documentation to see inside.
- I can't stop or redirect them.
- They clash with or undo each other's work.

### 4. Can't verify or understand the results

- Too much output to review, delivered as walls of text.
- The project grows beyond what is needed.
- Building is easy, but nothing shows objectively that the right thing was built.

## Who it is for

The person who started the project, and others.
