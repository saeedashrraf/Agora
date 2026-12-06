# Council on a solution: result

Date: 2026-12-06. Status: a recommendation to the person. Nothing here is decided until the person says so.

The discussion behind this result is the nine saved turns in this folder (`round-1-*` to `round-3-*`), each in the member's own words.

## Criteria used

The 13 pains in `problem/problem.md`, in the person's wording, are the only confirmed criteria. The members' readings of how each pain could be checked are guesses and are kept in their turns, not here.

## Two choices, each with what it beat

Every reason below rests on research reports written by one researcher each and checked by nobody else. Much of that evidence comes from coding only. "Lost" means lost on the evidence available, not proven worse.

### What sits at the centre of Agora

| Option | What it is | Council's view |
| --- | --- | --- |
| S1. The shared record | One itemised record of problem, requirements, decisions and plan items. Each item carries where it came from (the person's words or an agent's guess), its status, its owner, and links to the discussion behind it and to what it depends on. Agents are briefed with items, say back against them, and report progress on them. The person approves items at each step. | Recommended |
| S2. The discussion | Agora is mainly a place for councils and the person to decide. The doing is handed to existing tools and only watched. | Lost: weak on stopping agents and on clashes, because those depend on tools Agora does not control. |
| S3. A dashboard | A supervision screen over existing agent tools. | Lost: the one controlled study (16 developers, coding) found better awareness but no gain in control. Does little for pain groups 1 and 2. |

### How much of the doing Agora owns

| Option | What it is | Council's view |
| --- | --- | --- |
| A. A coordination layer | Agora sits above existing agent runtimes and enforces in its own code what it can. | Recommended |
| B. Its own runtime | Agora runs the agents itself. | Lost: costs more to build, and it reopens the question of which runtimes are supported, which `rules/rules.md` defers on purpose. |
| C. A layer on one team runtime | A process interface on top of a single existing tool. | Lost: inherits that tool's known faults (status that lags, files overwritten). |

## Parts proposed, each tied to the pains it answers

1. **Passing words on is done by software, not an agent.** It gives the turn and relays saved files unchanged, so nobody's words can be scripted or summarised. Who discusses is still recommended by an agent or the person. Pain: an agent scripting other agents.
2. **Those who decide and those who do are briefed differently.** Discussion members get only what the discussing rule allows. Doers get a full brief of what to do, not what to conclude, and their say-back is checked by whoever wrote the brief or by code. Pain: hard to tell each agent what to do and how.
3. **Optional per task: a separate agent that watches for missing intent** and pauses the worker so it asks the person. It needs the person's approval each time and has a stated cost (about 70% more per task, measured on coding with simulated users). Pain: the agent assumes instead of asking.
4. **One writer per part, with what it will change declared before work starts.** The declaration names record items or artefacts, not files. Overlapping declarations run one after another, and what was declared is compared with what changed. Pain: agents clash with or undo each other's work.
5. **Each plan item records the decisions it depends on.** When a decision changes, only the agents whose items depend on it are stopped and told. Pain: can't stop or redirect.
6. **An item is done only after its agreed check passes,** never on the agent's word. Outside code, that check is the confirmation by the person and the deciding agents. Pains: can't tell how far an agent is; hard to track what the project contains and needs.
7. **Each step boundary is saved,** so the person can pause, edit and branch from it. Pain: can't stop or redirect.
8. **Results are checked against the person's requirements one by one,** and where agents disagree the person judges that disagreement, not the whole output. Pains: too much to review; nothing shows the right thing was built.

No proposed part was found that answers no pain.

## What this would and would not solve

Of the four gaps the research found nothing for:
- Passing words on unchanged: closed by part 1, since saved files can be compared.
- Telling only the affected agents: closed by part 5.
- Checking a say-back against its brief: partly closed, by comparing them point by point.
- Clashes in meaning between parts, and showing that a result is the most fitting among alternatives: still open.

## Tensions left for the person

- **Checked progress against review load.** Outside code, part 6 means more for the person to review, which is itself a pain. The balance is the person's to set, perhaps per task.
- **Hiding who said what against telling members who is present.** Research found hiding names reduces deference between agents; the rules say each member is told who else is present. Hiding names while keeping fields known might satisfy both.
- **Briefing doers in full.** The council reads the discussing rule as binding discussion members only. That is an interpretation, since the rule's wording does not mention doers.

## Questions for the person

1. What should "a solution" be at the end of this step: one overall shape of Agora, or an answer per pain group?
2. On each of the two choices above, which option do you choose?
3. Do the three parts of "right" in `rules/rules.md` count as criteria for Agora itself?
4. Are cost, speed, or your time limits Agora must respect? Per task, or fixed for all of Agora?
5. May councils mix models? May members' names be hidden while their fields stay known?
6. Where should the balance sit between checked progress and less to review?

## Caveats the members asked to have on record

- All three members ran on the same model and agreed quickly. No split, no vote. Their agreement is weaker evidence than three independent views.
- The proposals touch four open aspects of the problem ("How agents take part", "What gets recorded", "How right is shown", "How output reaches the person"). They stay proposals until the person accepts them.

## The person's decisions (2026-12-06)

These differ in part from the council's recommendation. The council's reasons stay on file above.

- **A solution is both:** one overall shape of Agora, and under it an answer for each pain group.
- **Shape:** Agora connects directly to different LLMs and itself drives their prompting and running. What the person sees and steers from is a dashboard. The person wants access over every part of the system; what that means in detail is still to be defined.
- **Not decided:** whether the council's itemised record sits underneath the dashboard. The person was offered that and did not take it up.
- **Limits:** cost, speed and the person's time are set per task, with the person.
- **Councils may mix models.** Hiding members' names was offered and not chosen.
- **What Agora is judged by:** the three parts of "right". They are to be derived from the pains and from the solutions already tried. In the person's words, the order is: the problem, then the solutions already tried, then what it means when Agora works, then the implementation, then building.
- **Checked progress against review load:** it depends on the step. In the first steps the council reviews together and the person then reviews the decisions it agreed on. Later, the specifications and requirements define what is checked, and it is reviewed as the rules describe.
