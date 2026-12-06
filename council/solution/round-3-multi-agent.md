# Multi-agent systems expert, round 3

I read `round-2-requirements.md` and `round-2-grounder.md`.

## I accept these points from the grounder
- **Part 3, the intent watcher, adds an agent.** Rule 8 requires a stated job, a reason and the person's approval each time an agent is added. So I withdraw it as a fixed part. It becomes an option the person can switch on for a task, and its cost is stated (about +70%, coding-only, simulated user).
- **Part 1, the software moderator, covers only the passing-on.** Software can hand out turns and relay saved files unchanged. Rule 4 also asks for a recommendation of who discusses, with reasons. That stays with an agent or the person, and it goes to the person.
- **Two choices, each with its own alternatives that lost.** The grounder wants them put to the person separately: what sits at the centre (S1–S3), and how much of the runtime Agora owns (A–C). The requirements engineer and I proposed one combined candidate. The grounder's form keeps the record of what lost clearer. I accept it. S1 with A can be noted as the pairing the three of us lean toward, not as a single choice.
- **B reopens the deferred question of which runtimes are supported.** If B goes to the person, it should say so plainly.

## One reply, on the conflict between part 6 and pain 4a
The requirements engineer is right. Under part 6, an item counts as done only after its check passes, and outside code that check is a review. That adds to what the person has to review. Rule 11 already asks the person to confirm each part, so part 6 doesn't create this burden. It makes the burden explicit.

Part 8 lowers it without removing it. The person gets one verdict per requirement and only looks at the points where agents disagree, not at the whole output. But the debate evidence behind part 8 comes from tasks with a fixed answer (report 4, item 5). So how the person judges disagreements on open-ended work stays an open option. It is not a solved part. The person should see both the conflict and that limit.

## Where I stand
I have nothing new beyond this. What remains are the person's questions, which the three of us have now asked in the same form:
- what "a solution" means here
- whether the three-part "right" in `rules.md` counts as criteria
- non-functional limits (cost, latency, the person's time), and whether they are set per task or fixed for Agora
- whether later councils may mix models
- whether rule 4 applies only to discussion members and not to doers

Our agreement again came quickly, on one model, and that should be on record.
