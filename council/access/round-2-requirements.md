Requirements engineering, access step, round 2.

I read round-1-multi-agent.md and round-1-grounder.md.

**Where the three of us already agree (I won't repeat the arguments):**
- "Access" splits into several kinds, and the rules already name a starting set: see, expand, question, trace, approve, stop, and change who discusses.
- "Every part" needs a list of parts, labelled as our guess.
- Access is on demand: short by default and expandable. It does not mean everything is pushed to the person.
- Access has to include acting, not only seeing. That answers the objection a dashboard did not answer in the last council.
- Editing members' words conflicts with rule 4, and the person decides that.
- The parts are named without settling how they are stored.

**What is new from me:**

**1. Answer to the grounder: what counts as a part.**
- The multi-agent expert's eight parts and my list overlap, and each adds something:
  - **The expert adds:** permissions, running state, and what passes between agents.
  - **I add:** the rules, the per-task limits, the dashboard, and Agora's own code and settings.
- One merged list, marked as a guess, could go to the person. It would have ten parts:
  1. agents and their models
  2. what each is given, including Agora's own prompts
  3. what each produces
  4. what passes between agents
  5. how the work is organised (the step, roles, rules)
  6. shared state (files, decisions, plan items)
  7. running state and cost so far
  8. permissions
  9. per-task limits
  10. Agora's own code and settings
- The person adds, removes or renames.
- The only change I make to my round 1 is this: "take out / export" is not in the rules. I label it as new and a guess.

**2. "Every part" needs a stated boundary, or it can't be met.**
- The multi-agent expert's limits make this concrete. The model's internal reasoning and the provider's side cannot be reached. Actions outside Agora cannot be undone by branching.
- Written literally, "every part" is a requirement Agora cannot meet. An unmeetable requirement cannot be checked in the next step either.
- So I propose a two-part form for the person to confirm:
  - **Inside the boundary:** full access over everything that passes through Agora.
  - **Outside the boundary:** a named list of what lies outside, shown to the person, never hidden.
- Being open about what lies outside is itself access.

**3. On the form of the definition (the multi-agent expert's question to the council).** I'd choose the guarantees, with the grid kept behind them.
- **Guarantees are better requirements.** Each one is a single statement that is either true or false. Each is short, which is rule 2. Each passes straight into "when Agora works" as something to check.
- **The grid is better as the council's completeness check** than as what goes to the person. Its rows come from our guessed list of parts. A grid of 10 parts × 5 kinds × 3 times is 150 cells, which is a wall of text (pain 4a).
- **One caution:** the four guarantees in the expert's turn are our wording, not the person's. They go out as drafts beside the pain each answers. That joins my candidate A (from the pains) to the expert's form.

**4. A known end, building on the grounder's guess.** The step ends when the person confirms three things:
- a list of guarantees, each traced to their sentence or a pain;
- the boundary from point 2;
- answers to the open rule tensions (edits against rule 4; whether stopping one part stops the others).

That is still the person's to set.

**5. The grounder's third question matters for requirements: who else has access?**
- If "others" use Agora, each guarantee needs a "for whom". It may differ between the person who started a project and others in it.
- I would ask this before the guarantees are drafted, not after. Otherwise every guarantee may need rewriting.

**Questions for the person, adding only what has not yet been asked:**
- Does "every part" mean everything that passes through Agora, with what lies outside it listed openly? Or something else?
- Is the access yours alone, or does it also belong to others who use Agora, and at the same level?
