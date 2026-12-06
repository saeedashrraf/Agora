# Round 1, the grounder (council on access)

I read `rules/rules.md`, `problem/problem.md`, `problem/problem-discussion.md`, `council/solution/result.md` with the turns beside it, and the four research reports. I did not read `rules/examples.md`, because it is not among the files for this sitting.

## Where we are, by the files

- **The step**, in the person's words: "I want to have access over every part of the system; we need to define the details of what this means in Agora."
- **The order the person set:** this step first, then "when Agora works". The person's wider order is the problem, the solutions already tried, what it means when Agora works, the implementation, then building.
- **What the person decided last time** (`result.md`, end):
  - Agora connects directly to different LLMs and drives their prompting and running itself. That is the council's option B. It closes the runtime question in `rules.md`.
  - The person sees and steers from a dashboard, close to the council's S3.
  - Whether an itemised record sits underneath was offered and not taken up. It is **not decided**.
  - Limits are set per task with the person. Councils may mix models.
- **The record** shows the person's decisions. It does not yet show this step being chosen, or the candidates it was chosen from (rule 3). That should be added.

## What the rules ask of this step

1. **A known end (rule 3).** The step does not yet say when it is finished. One reading: a list of Agora's parts, and for each part what kind of access the person has, each line labelled as the person's words or the council's guess, until the person says it is right (rule 1). That is my guess at an end, not a decision. The person should set it.

2. **Stay on "what", not "how".** By the person's order, implementation comes after "when Agora works". So this step should say what the person can reach and do. It should not say how the dashboard shows it (screens, buttons, technology). It also should not write the criteria for "Agora works", because that is the next step. Access details will feed those criteria, but should not become them here.

3. **Trace each line to a source.** The person's sentence is itself a requirement in their own words. Each detail we add under it should say which pain it answers, or that it is our guess. Pain group 3 is the obvious home: 3a sight, 3b what the project holds, 3c black box, 3d stop or redirect, 3e clashes. Pain 1c (scripting) also belongs, because Agora now writes the prompts, and access to them makes scripting visible. A detail that traces to neither the person's words nor a pain is growth (pain 4b).

4. **Don't settle the record question by the back door.** "Every part of the system" needs a list of parts. Some parts (decisions, plan items, discussions) are close to the itemised record the person did not take up. We can name the parts without deciding how they are stored. If a part only makes sense with that record, we ask the person; we don't assume it.

## Points from the files that bear on what "access" must hold

- **The council's objection to a dashboard should be met here, not forgotten.** S3 lost because the one controlled study found better awareness but no gain in control (`result.md`; report 3, item 1). The person chose a dashboard anyway. Rule 5 asks for the objections a decision survived. This step is where that objection gets answered. So access has to mean acting on a part, not only seeing it. Report 3 also says redirecting mid-task was found inefficient (supervision studies), and pause-and-fork exists only for one agent or one graph.
- **Kinds of access already named in the rules**, before any council:
  - see (rules 7, 10: what is done and what is left);
  - expand, question and trace back (rule 7);
  - change who discusses and how (rule 4);
  - approve, and say go (rules 8, 10, 11);
  - stop when a decision changes (rule 6).

  Those are a starting set that predates this step. Anything beyond them is new and should be marked so.
- **Rule tensions the person should rule on:**
  - **Editing members' words.** Rule 4 says words are passed on unchanged and nobody tells a member what to say. If "access over every part" includes editing a member's prompt or saved turn, those two conflict. One possible line: the person may change the setup (who, background, files, model), and may read and question anything, but a member's words are not edited, only answered. That is for the person to say.
  - **Every part against walls of text.** Access to everything can bring back pain 4a. Rule 7 already offers a way through: short by default, every item expandable. Whether that is enough is the person's call.
  - **Stopping and resuming.** Rule 6 says everyone else keeps working when one agent stops. Access to stop "any part" should say whether stopping one part stops the others.

## Questions

**To the person:**
1. When is this step finished? For example: a list of parts with the access for each, confirmed by you. You are not limited to that.
2. Does "access" mean seeing and steering only, or also editing anything Agora sends to a model: prompts, briefs, members' words?
3. "Who it is for" is you and others. Is "access over every part" yours alone, or also for others, and at the same level?

**To the council:** what counts as a "part of the system"? I would rather we list candidate parts from the files and the person's decisions, labelled as guesses, than define access before we agree on what it is over.
