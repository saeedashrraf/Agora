# Agora: problem definition, discussion record

How the content of `problem.md` was reached. Newest entries at the bottom.

## 2026-12-06

**The problem is separate from the rules.** The person stated that the problem at hand is building Agora the web app, that its definition must be very detailed and cover every aspect, and that the rules file is only guidance for reaching it.

**Aspects.** The agent proposed twelve aspects, nine drawn from what the person had said and three guessed. The person kept ten. Left out by the person: "Limits it must live within" and "What Agora is not". Of the three guesses, "How we know Agora works" was kept.

**Control.** The person added that agents are hard to control, especially in multi-agent projects: they do things not asked for, cannot be stopped or redirected, clash with each other, cannot be followed, and grow the project into a black box. The person placed this inside "What goes wrong today" rather than as its own aspect.

**First aspect.** "What goes wrong today" was chosen first. Reason given with the proposal: every other aspect is an answer to these pains.

**Pains.** Twelve pains were listed from the person's earlier statements and all were kept. The person added a thirteenth: it is hard to keep track of what the project contains and still needs in the next steps. One pain was the agent's reading of an unclear sentence (the black box line); the person kept it as written.

**Level of detail.** The agent asked what to pin down for each pain. The person answered "don't jump ahead" and asked to combine what can be combined first. The level of detail is still open.

**Grouping.** The agent proposed seven groups. The person merged further:
- "I can't see what is happening", "I can't steer", and "Agents get in each other's way" became one group.
- "Too much comes out" and "Nothing proves it is right" became one group, named by the person: "Can't verify or understand the results".

Result: four groups. The names of groups 1 to 3 are the agent's wording and have not been questioned.

**Next.** The person asked for a council to decide the next step.

**First council, set aside.** A council of three (rule keeper, requirements engineering scientist, multi-agent systems scientist) was run on Opus at medium effort, with the agent moderating without a vote. The format chosen by the person: each answers alone first, then they debate the differences, with one party controlling the turns. The person rejected the run because the agent had scripted the members: it told each what to reject, gave them a fill-in template, summarized where they agreed, and told them to attack each other. Its result is not used.

**Consequences of that.** The rule on discussing was extended to say what a member is given and that nobody tells a member what to say. The behavior was added to `problem.md` as a pain under group 1, "Agents act on their own reading", placed there by the agent because the setup came from the agent's own reading of how a council should run instead of from asking.

**Group names.** The person confirmed the names of groups 1 to 3.

**Level of detail.** Still open. The council is being rerun to decide the next step.

**Second council (used).** Question: the next step in defining Agora's problem.

Members, each with the reason for the seat:
- Expert in requirements engineering. Reason: drawing out and writing down a problem before building is the activity the project is in.
- Expert in multi-agent systems. Reason: the pains are about coordinating several agents, and this field knows how that fails.
- Expert in working method and process, whose field here is the project's rules. Reason: running ahead of what was agreed has been the most frequent mistake so far.

Setup: each member was given a background, the rules, the two problem files, who else was present, and what they could and could not do. Nothing else. All three ran on the same model (Opus, medium effort). The agent moderated without a vote and passed each member's words to the others unchanged. Format: each spoke once alone, then the turn went round. It ended after the second round, when all three said they had nothing new.

What all three agreed on:
- The one open item is what "detailed enough" or "done" means for "What goes wrong today". Until that is set, the aspect has no known end, and the same gap will return for the other nine aspects.
- The person's "don't jump ahead" objected to the order (detail before grouping), not to detailing as such. The grouping is now done.
- The council must not choose the level of detail. Its members' ideas for what a pain could hold (a real instance, when it shows up, what it costs, how often, how you would know it is gone) may go to the person only as examples the person is not limited to.
- Every pain is written as "I", and it is not recorded whether that means only the person or a wider kind of user.
- `problem.md` says "the web app" while `rules.md` lists the tool's form as undecided. This is for the person to settle, not the council.
- Standard of detail: agreed one aspect at a time, since the aspects differ in kind. One thing holds for all: each item says whether it is the person's words or an agent's guess. The requirements engineer added a second common point as an option: each item can be checked.

Where they differed: only on order. The requirements engineer first wanted to ask whose pains these are before anything else, then changed position in round two and placed that question inside the level-of-detail step. No split remained and no vote was needed.

Candidates the council puts to the person:
1. Settle what "done" means for "What goes wrong today", including whose pains they are and the level of detail. Ends when the person has set the end condition for this aspect.
2. Open "Who it is for" as its own step first. Ends when the person confirms who the users are. Cost: a second open aspect.

Raised for later: the multi-agent expert offered to ask the person, as questions and not as additions, whether they have met some failure types not on the list. All agreed this comes after the level of detail is set, as one short question.

Caveat stated by all three members: they agreed quickly and run on the same model, so their agreement is weaker evidence than three independent views.

**The person's decisions after the second council.**
- "What goes wrong today" is detailed enough and is done as it stands. The person did not take up the council's candidate of defining what "done" means.
- Who it is for: the person and others. The agent marked this aspect done on the strength of that answer, at the same light level as the pains.
- The form of the tool is settled: a web app. The open question in `rules.md` was closed.

**Examples opened to the agents.** The person observed that the agent and the council members were not aligned on what a step means, and suggested they may need the examples. From this point the agent uses `examples.md`, and council members may be given it, to calibrate what a step is. This is the case the examples file allows: the person asked for it, and it is stated here openly.

**Structure and push.** The person chose this chat's folder layout and asked for a force push. The repo already held two commits from another chat (a `rules.md` and `record/01-problem/`). Those were kept on a backup branch before `main` was overwritten. The person later recreated the repo from scratch, so that branch no longer exists, and asked that all commits be made under the person's own name.

**Research step.** The person chose two steps together: research earlier attempts, and look at possible solutions. The person asked for new, best working solutions or research papers, not necessarily web apps. Four research agents were used, one per pain group, at the person's choice (Opus, medium effort). Each said its task back before starting and was released only after the say-back matched. Their reports are in `research/`, saved by the researchers themselves, unchanged. The findings have not been checked by anyone other than the researcher who wrote them.

**Solution step.** After the research, the person said the council should come up together with a solution, using the earlier council plus the agent as moderator. Seats and reasons:
- Expert in requirements engineering: defining what is needed before building is the activity at hand.
- Expert in multi-agent systems: the pains are about coordinating several agents.
- The grounder (earlier called the expert in working method and the project's rules). In the person's words: makes sure everyone follows the rules and works according to the current step and its files and the previous step's file.
- The agent as moderator, without a vote.

The members were given the rules, the problem file, this record, and the four research reports. The examples file was not given. Each member saved its own turns to `council/solution/`, and the others read them there, so no words passed through the moderator. Three rounds; it ended when all three said they had nothing new. All three ran on the same model (Opus, medium effort) and noted that they agreed quickly. The outcome is in `council/solution/result.md`.

**The person's decisions on the council's outcome.** Recorded in full at the end of `council/solution/result.md`. In short: the person chose a dashboard as the face of Agora and a layer that connects directly to different LLMs and drives them, where the council had recommended a shared record at the centre and a coordination layer over existing agent tools. Councils may mix models. The person set the order of work: the problem, the solutions already tried, what it means when Agora works, the implementation, then building.

**Access step.** The person chose the next two steps and their order: first define what access over every part means, then define when Agora works. The candidates offered were those two and doing both with access first. The person chose the same council as it was, with seats and reasons unchanged, rather than fresh members on mixed models. Three rounds; it ended when all three said they had nothing new. All three ran on the same model and converged quickly. The outcome is a say-back with questions in `council/access/result.md`, with each member's turns beside it.

**Access step paused; teardown chosen.** Given the council's say-back, the person said the system's overall structure and architecture must be defined first, along with what total control would mean for every part, and asked whether the old solutions should be torn down before that. The agent's view, given when asked: yes, because the parts come from the structure, the research was sorted by pain and not by solution, and several findings had been judged against a shape the person did not choose. Candidates offered: a teardown, a teardown with a check of sources, or going straight to structure. The person chose the teardown, done by the council.

**Teardown step.** The council sat with unchanged seats. Three rounds; it ended when all three said they had nothing new. The members chose to judge single mechanisms rather than whole solutions, which gave 73 rows. One member wrote the merged table and the other two checked it; both recounted the totals, and between them they asked for nine corrections, all of which were applied. One correction concerned the person's own decision: the table had said the person "declined" the itemised record, where the earlier result recorded that the person did not take it up and that whether it sits underneath the dashboard is not decided. The outcome is in `council/teardown/result.md`, with the full table in `verdicts.md`.

**Change of direction after the teardown.** The person said the work was straying from what it is trying to achieve and asked to move to user stories and functional and non-functional requirements. The agent agreed that the last three sittings had produced discussion about the discussion. The teardown verdicts are not confirmed and are kept as reference only. Next step, in the person's words: "We start with user requirements for all the pains according to the rules and the problem to create the user stories." Who: "Council creates the initial list. I go through it item by item with you. The list needs to be concise so tell this to the council and then we decide what stays what is edited and what is removed and what is added." The agent had recommended drafting the list itself; the person chose the council.
