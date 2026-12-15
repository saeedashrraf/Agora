"""Keeps the agents working.

An agent's turn runs inside the program, not inside a browser, so it goes
on when every browser is closed. When something changes, the screens that
are open are told, so they can fetch the changed piece.

Pause lets a call in flight finish and keeps its answer; nothing new starts
until Resume. Stop throws the call in flight away and puts the message it
was answering back in the send box.
"""

import asyncio
import json
from pathlib import Path

from . import config, context, councils, foundation, herald, prompts, providers, repo, say_back, sessions, steps, store, work
from . import ways as discussing

_turns: dict[int, asyncio.Task] = {}
_jobs: set[asyncio.Task] = set()
_rounds: dict[tuple[int, int], asyncio.Task] = {}      # (council, conversation): the rounds of one conversation
_epochs: dict[tuple[int, int], int] = {}
_listeners: dict[int, set[asyncio.Queue]] = {}
EVERYTHING = 0  # listeners on All projects hear every project


class Live(dict):
    """An agent's thinking and steps so far in the turn under way. Each new
    part is shown on its page at once, not only when the answer is done."""

    def __init__(self, project_id: int):
        super().__init__()
        self.project_id = project_id

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        tell(self.project_id)


_live: dict = {}     # by agent, or (member, conversation), while its turn is under way


_free: asyncio.Semaphore | None = None
_free_size = 0


def at_once() -> int:
    """How many agents may work at the same time; the rest wait their turn."""
    return store.setting("agents_at_once", config.AGENTS_AT_ONCE)


def _places() -> asyncio.Semaphore:
    global _free, _free_size
    size = at_once()
    if _free is None or _free_size != size:
        _free, _free_size = asyncio.Semaphore(size), size
    return _free


def start_turn(agent_id: int) -> None:
    """Give the agent its turn, unless it is taking one, is not running, or a
    spend limit above it is reached. Then the level whose limit is reached is
    paused, marked 'limit reached', and waits for the owner."""
    running = _turns.get(agent_id)
    if running and not running.done():
        return
    agent = store.get_agent(agent_id)
    if not agent or agent["run"] != "Running" or agent["mode"] in ("member", "moderator"):
        return
    if _hold_at_limit(agent_id):
        return
    if herald.waits(agent):                 # its item's handover is not approved yet: it waits, and the Herald is asked
        store.set_agent(agent_id, "Waits")
        herald_next(agent["project_id"])
        return
    herald.give(agent)                      # the approved handover goes at the top of its first message
    store.set_agent(agent_id, "Thinking")
    _turns[agent_id] = asyncio.create_task(_turn(agent_id))


def herald_next(project_id: int, inside: bool = False) -> None:
    """Give the Herald the next handover that waits its turn. One at a time, in
    one conversation, so it keeps one memory of the project.
    inside: called from the Herald's own turn, which is about to end."""
    herald_id = store.herald_of(project_id)
    running = _turns.get(herald_id)
    if not herald_id or (not inside and running and not running.done()) or herald.writing(project_id):
        return
    waiting = herald.next_queued(project_id)
    agent = store.get_agent(herald_id)
    if not waiting or agent["run"] != "Running" or _hold_at_limit(herald_id):
        return
    message_id = store.add_message(herald_id, "owner", herald.request(waiting), kind="handover")
    store.mark_handover(message_id, waiting["id"])
    herald.put(waiting["id"], state="Writing")
    store.set_agent(herald_id, "Thinking")
    if inside:
        later(_herald_turn(herald_id))
    else:
        _turns[herald_id] = asyncio.create_task(_turn(herald_id))


async def _herald_turn(herald_id: int) -> None:
    """The Herald's next turn, once the one that asked for it has ended."""
    await asyncio.sleep(0)
    _turns[herald_id] = asyncio.create_task(_turn(herald_id))


def release(project_id: int) -> None:
    """A handover was approved: the agents that waited for it start, if nothing else holds them."""
    for agent_id in herald.waiting_agents(project_id):
        start_turn(agent_id)
    tell(project_id)


def start_all(agent_ids: list[int]) -> None:
    for agent_id in agent_ids:
        start_turn(agent_id)


def _hold_at_limit(agent_id: int) -> bool:
    reached = store.limit_reached(agent_id)
    if not reached:
        return False
    store.set_run(*reached, "Paused", reason="limit reached")
    tell(store.project_of(*reached))
    return True


def _instructions(agent: dict) -> str:
    if agent.get("prompt"):
        return agent["prompt"]          # the owner's own version, from Setup
    return default_prompt(agent)


def default_prompt(agent: dict) -> str:
    if agent["mode"] == "understand":
        models = [(m.id, m.efforts) for m in store.saved_models()[0]]
        return say_back.system_prompt(models, agent.get("role") if agent.get("council_id") else None,
                                      agent.get("background"))
    extra = f"Your role: {agent['role']}." + (f" Your background: {agent['background']}" if agent.get("background") else "")
    return prompts.system(agent["mode"], extra)


async def _turn(agent_id: int) -> None:
    agent = store.get_agent(agent_id)
    places = _places()
    if places.locked():
        store.set_agent(agent_id, "Queued")
        tell(agent["project_id"])
    async with places:
        store.set_agent(agent_id, "Thinking")
        tell(agent["project_id"])
        await _work(agent_id)


def _tools(agent: dict) -> dict:
    """In any step, an agent may edit files and run commands in the project
    folder. A worker waits until the owner says Start the work; a checking
    agent only looks; council members only talk."""
    mode = agent["mode"]
    if mode in ("understand", "plan", "join") or \
            (mode == "work" and (work.subtask(agent["subtask_id"]) or {}).get("state") == "Working"):
        usual = {"work": True}
    else:
        usual = {"look": mode in ("work", "check", "whole", "herald")}
    if agent.get("tools") is not None:                    # the permissions the owner set in its full prompt
        return dict(usual, allow=json.loads(agent["tools"]))
    return usual


async def say(agent: dict, system: str, messages: list[dict], conversation_id: int = 0, epoch: int = 0,
              tail: int = 0, form: dict | None = None, **more):
    """One turn of an agent. An agent that keeps a session continues it and is
    sent only what is new; when the session no longer matches Agora's record, or
    the provider cannot continue it, a fresh one starts from the record. Where a
    provider's sessions fail, its agents are sent everything, as before.
    tail: how many of the last messages are of this turn only, not of the record."""
    provider, model = providers.get(agent["model"]), agent["model"]
    async def ask(given, **how):                         # the turn as a form where the provider can; else plain words
        if form:
            try:
                return await provider.complete(system, given, model, agent["effort"], form=form, **how, **more)
            except providers.ProviderError:
                pass
        return await provider.complete(system, given, model, agent["effort"], **how, **more)
    # a fresh start is given the owner's edit of the messages, if any, and each turn with what it did inside it
    fresh = context.for_fresh(agent, messages) if not conversation_id else messages
    if agent["mode"] not in sessions.KEEP or not getattr(provider, "sessions", False) or provider.name in sessions.OFF:
        return await ask(fresh)
    record = len(messages) - tail
    where = (agent["id"], conversation_id, provider.name)
    session, new = sessions.plan(*where, system, model, messages[:record], epoch, need_new=not tail)
    at = None
    if not session and not conversation_id and getattr(provider, "points", False):
        back = _point(agent, messages[:record])       # after a Restore or an Edit: its memory as it was then
        if back:
            session, at, i = back
            new = [m for m in messages[i + 1:record] if m["sender"] != "agent"]
    continued = bool(session)
    try:
        try:
            reply = await ask(new + messages[record:] if session else fresh, session={"id": session, "at": at})
        except providers.ProviderError:
            if not session:
                raise
            sessions.drop(agent["id"], conversation_id)    # it could not be continued: a fresh one, from the record
            continued = False
            reply = await ask(fresh, session={"id": None})
    except providers.ProviderError as error:              # no session at all with this provider: as before, and not tried again
        reply = await ask(fresh)
        sessions.OFF[provider.name] = str(error)
        return reply
    sessions.keep(*where, reply.session, system, model, messages[:record], record, epoch)
    reply.kept = "continued" if session and continued else "fresh"      # shown with what the turn cost
    reply.carried = len(new) + tail if session and continued else len(messages)
    return reply


def _point(agent: dict, messages: list[dict]) -> tuple[str, str, int] | None:
    """The agent's last turn in these messages whose memory can be gone back to:
    its session, the point in it, and where that turn is. None when there is
    none, or when the owner's edit of the messages came after it."""
    for i in range(len(messages) - 1, -1, -1):
        m = messages[i]
        if m["sender"] == "agent" and m.get("session") and m.get("point"):
            if agent.get("context") and m["id"] <= (agent.get("context_upto") or 0):
                return None
            return m["session"], m["point"], i
    return None


async def _work(agent_id: int) -> None:
    agent = store.get_agent(agent_id)
    live = _live[agent_id] = Live(agent["project_id"])
    try:
        reply = await say(agent, _instructions(agent), store.messages(agent_id),
                          folder=agent["project_folder"], live=live, **_tools(agent))
    except asyncio.CancelledError:
        raise  # Stop: nothing is kept; stop() puts the message back in the send box
    except providers.ProviderError as error:
        # Only this agent stops; the rest of the work carries on.
        store.set_agent(agent_id, "Failed", str(error))
        if agent["mode"] == "herald" and herald.writing(agent["project_id"]):
            herald.put(herald.writing(agent["project_id"])["id"], state="Failed")     # the owner can ask again
    else:
        await _answered(agent, reply)
        _hold_at_limit(agent_id)   # the limit is checked again, so the next call cannot start
    finally:
        if _live.get(agent_id) is live:          # a turn started after a Restore or an Edit keeps its own
            _live.pop(agent_id)
    tell(agent["project_id"])


async def _answered(agent: dict, reply) -> None:
    agent_id, mode = agent["id"], agent["mode"]
    said = say_back.read(reply.text) if mode == "understand" else None
    kind = "expand" if said and said.expanded is not None else "say"
    message_id = store.add_message(agent_id, "agent", reply.text, kind=kind,   # stored unchanged
                                   looked_up=reply.looked_up)
    store.set_turn(message_id, reply.thinking, reply.steps, reply.session, reply.point)
    store.add_spend(agent_id, reply)
    store.link_calls(agent_id, message_id=message_id)
    if mode == "herald":
        _handed(agent, reply, message_id)
        return
    if any(item["kind"] in ("wrote", "ran") for item in reply.looked_up):
        repo.commit(agent["project_id"], f"{agent['name']}: {agent['task_name']}", agent["name"],
                    agent_id=agent_id, message_id=message_id)
    change = prompts.parse(reply.text).get("foundation") if mode in ("work", "plan", "join") else None
    if isinstance(change, dict):                           # it proposes a change to the project foundation: the owner decides
        foundation.propose(agent["project_id"], agent, change)
    if mode == "understand" and foundation.DRAFTS_ITSELF and not foundation.get(agent["project_id"])["drafted"] \
            and said and said.is_say_back and not agent["council_id"]:
        later(draft_foundation(agent["project_id"], agent_id))        # the first draft, once the idea is said back
    asked = prompts.parse(reply.text).get("council")
    if isinstance(asked, dict) and asked.get("question"):
        store.create_request(agent_id, message_id, say_back.Request(job=asked["question"], reason=asked.get("reason", "")),
                             kind="call council")
    state = "Asks you"
    if mode == "understand":
        if said.request:
            store.create_request(agent_id, message_id, said.request)
        if agent["council_id"] and said.is_say_back:
            await _compare(agent["council_id"], agent_id)
    elif mode == "plan":
        read = steps.save_proposal(agent_id, reply.text) or bool(prompts.parse(reply.text).get("question"))
        if not read and store.messages(agent_id)[-2]["text"] != prompts.AGAIN:
            store.add_message(agent_id, "owner", prompts.AGAIN, kind="reply")     # ask once more, by itself
            store.set_agent(agent_id, "Thinking")
            later(_turn(agent_id))
            return
    elif mode in ("work", "join", "whole"):
        work.save_report(agent, reply.text)     # a report waits for the owner to accept it
    elif mode == "check":
        work.save_verdict(agent, reply.text)
        state = "Done"
    store.set_agent(agent_id, state)


async def draft_foundation(project_id: int, agent_id: int | None = None, thoughts: str = "") -> bool:
    """Agora drafts the project foundation, or drafts it again with the owner's thoughts."""
    try:
        text = await call(project_id, "foundation", foundation.about(project_id, thoughts), agent_id)
    except providers.ProviderError:
        return False
    done = foundation.save_draft(project_id, text)
    tell(project_id)
    return done


def _handed(agent: dict, reply, message_id: int) -> None:
    """The Herald answered: its question or its draft is kept on the item, and it takes the next one."""
    project_id = agent["project_id"]
    waiting = herald.writing(project_id)
    if waiting:
        store.mark_handover(message_id, waiting["id"])
        state = herald.save(waiting, reply.text, reply.thinking)
        if state == "Draft" and herald.AUTO:
            herald.approve(waiting["id"])
    left = [h for h in herald.all_of(project_id) if h["state"] in ("Draft", "Asks you")]
    store.set_agent(agent["id"], "Asks you" if left else "Idle")
    herald_next(project_id, inside=True)
    if waiting and herald.get(waiting["id"])["state"] == "Approved":
        release(project_id)


async def call(project_id: int, mode: str, text: str, agent_id: int | None = None, extra: str = "") -> str:
    """One model call outside a conversation, such as the next step's options.
    Its spend counts toward the agent given, or the project."""
    project = store.get_project(project_id)
    agent = store.get_agent(agent_id) if agent_id else None
    model = agent["model"] if agent else project["model"]
    effort = agent["effort"] if agent else project["effort"]
    messages = [{"sender": "owner", "text": text}]
    for attempt in range(2):          # an answer that cannot be read is asked for once more
        reply = await providers.get(model).complete(prompts.system(mode, extra), messages, model, effort)
        if agent:
            store.add_spend(agent_id, reply)
        else:
            store.add_project_spend(project_id, reply, model)
        if prompts.EXPECTS.get(mode, "") in prompts.parse(reply.text) or mode not in prompts.EXPECTS:
            break
        messages += [{"sender": "agent", "text": reply.text}, {"sender": "owner", "text": prompts.AGAIN}]
    tell(project_id)
    return reply.text


def later(job) -> asyncio.Task:
    """Run a job in the background and keep it, so it is not lost."""
    task = asyncio.create_task(job)
    _jobs.add(task)
    task.add_done_callback(_jobs.discard)
    return task


async def next_options(step_id: int) -> None:
    """After a step is finished, Agora asks for the next step's options."""
    step = store._level_row("step", step_id)
    planner = store.planner_of(step_id)
    project = store.get_project(step["project_id"])
    result = Path(project["folder"], "docs", f"step-{step['number']}-result.md")
    text = (f"The project, as understood:\n{steps.understanding(project)}\n\nThe step just finished:\n" +
            (result.read_text(encoding="utf-8") if result.exists() else step["name"]))
    try:
        steps.save_options(step_id, await call(step["project_id"], "options", text, planner))
    except providers.ProviderError as error:
        steps.save_options(step_id, "{}")
        store.note_problem(step["project_id"], str(error))
    tell(step["project_id"])


async def ways(task_id: int) -> None:
    """Each agent that worked on an accepted part suggests a way of joining."""
    joined = work.task(task_id)
    for part in work.parts(joined["step_id"]):
        if part["state"] != "Accepted" or not part["agent_id"]:
            continue
        worker = store.get_agent(part["agent_id"])
        try:
            text = await call(worker["project_id"], "ways", f"Your part: {part['name']}", worker["id"])
        except providers.ProviderError:
            continue
        work.save_way(task_id, worker["name"], text)
    tell(store.project_of("task", task_id))


async def _compare(council_id: int, by_agent: int) -> None:
    """Once every member of a council has said the idea back, a model call
    lists what they share and where they differ. It runs on the agent that
    just answered, and counts toward its spend."""
    found = store.council(council_id)
    said = {a["name"]: store.latest_say_back(a["id"]) for a in found["members"]}
    if len(said) < 2 or any(s is None for s in said.values()):
        return
    text = "\n\n".join(f"{name} said the idea back:\n{s.understood}\nAssumed: {'; '.join(s.assumptions)}"
                        for name, s in said.items())
    agent = store.get_agent(by_agent)
    try:
        reply = await providers.get(agent["model"]).complete(
            say_back.COMPARE_PROMPT, [{"sender": "owner", "text": text}], agent["model"], agent["effort"])
    except providers.ProviderError:
        return
    store.add_spend(by_agent, reply)
    store.save_comparison(council_id, reply.text)


async def suggest_answer(agent_id: int) -> str:
    """Draft an answer to the agent's question, for the owner to check. Not
    put in the conversation; its spend counts toward the agent."""
    agent = store.get_agent(agent_id)
    reply = await providers.get(agent["model"]).complete(say_back.SUGGEST_PROMPT, store.messages(agent_id),
                                           agent["model"], agent["effort"])
    store.add_spend(agent_id, reply)
    tell(agent["project_id"])
    return reply.text.strip()


# ---------- pause, stop, resume

def pause(level: str, level_id: int) -> None:
    store.set_run(level, level_id, "Paused")   # calls in flight finish by themselves
    tell(store.project_of(level, level_id))


def stop(level: str, level_id: int) -> None:
    for council_id in store.councils_in(level, level_id):
        _drop(council_id)
    for agent_id in store.set_run(level, level_id, "Stopped"):
        turn = _turns.pop(agent_id, None)
        if turn and not turn.done():
            turn.cancel()
            store.take_back_prompt(agent_id)
    tell(store.project_of(level, level_id))


def cut(agent_id: int) -> bool:
    """Restore or Edit while the agent answers: the answer under way is dropped,
    so it never lands after the change. Returns whether one was."""
    turn = _turns.pop(agent_id, None)
    if turn and not turn.done():
        turn.cancel()
        return True
    return False


def resume(level: str, level_id: int) -> None:
    for agent_id in store.set_run(level, level_id, "Running"):
        if store.unanswered(agent_id):
            start_turn(agent_id)
    for council_id in store.councils_in(level, level_id):
        run_round(council_id)
    tell(store.project_of(level, level_id))


def take_up_cut_off_work() -> None:
    """Called when Agora starts: take up every turn that was cut off."""
    for agent_id in store.thinking_agents():
        start_turn(agent_id)
    for council_id in councils.under_way():
        run_round(council_id)


async def wait_until_quiet() -> None:
    """For the tests: wait for every running turn, round and job to end."""
    while any(not t.done() for t in [*_turns.values(), *_rounds.values(), *_jobs]):
        await asyncio.sleep(0.01)


# ---------- a council's rounds, which Agora runs itself, the same way for every council

def run_round(council_id: int, restart: bool = False) -> None:
    """Carry every conversation of a council on from wherever it stands; each
    runs its own rounds, side by side. restart: a conversation whose round was
    started again drops what it had under way; the others are left alone."""
    found = councils.get(council_id)
    for conv in found["conversations"] if found else []:
        key = (council_id, conv["id"])
        task = _rounds.get(key)
        if task and not task.done():
            if not restart or _epochs.get(key) == conv["epoch"]:
                continue
            task.cancel()
        _epochs[key] = conv["epoch"]
        _rounds[key] = asyncio.create_task(_run(council_id, conv["id"]))


def _drop(council_id: int, conversation_id: int | None = None) -> None:
    """Drop what is under way in a council's conversations, or in one of them."""
    for key in [k for k in _rounds if k[0] == council_id and conversation_id in (None, k[1])]:
        task = _rounds.pop(key)
        if not task.done():
            task.cancel()


async def _run(council_id: int, conversation_id: int) -> None:
    """One conversation's loop: all its members think at once; Agora collects
    their questions and waits for the owner; the turns are posted one by one;
    the next round starts. When no member has anything to add, the rounds stop
    and wait for the owner."""
    while True:
        found = councils.at(council_id, conversation_id)
        if not found or found["state"] != "Running" or found["run"] != "Running" or found["conv"]["ended"]:
            return
        turns = councils.turn_states(found)
        if turns and all(t["status"] == "failed" for t in turns):            # no member could write its turn
            councils.agora_line(council_id, "No member could write its turn, so Agora paused the council. Resume to try again.",
                                conversation_id)
            store.set_run("council", council_id, "Paused")
            return tell(found["project_id"])
        if all(t["status"] in ("spoken", "failed") for t in turns):          # the round is over, or none has begun
            if councils.pending_calls(found):                                # a vote was called in it: held first
                await _hold_votes(found)
                continue
            if found["round"] >= store.setting("council_rounds", config.COUNCIL_ROUNDS) and not found["force"]:
                councils.rest(council_id, conversation_id,
                              f"Agora stopped after {found['round']} rounds. End the conversation, or ask for a new round.")
                return tell(found["project_id"])
            if not councils.begin_round(found):                              # it waits for the owner
                await _moderate(found, conv=found["conv"], whole=True)
                councils.rest(council_id, conversation_id,
                              "No member has anything more to add. End the conversation, or write in it to go on.")
                return tell(found["project_id"])
        elif discussing.row_for(found["table"], found["round"])["sees"] == "turn":
            if not await _in_turn(found, turns):
                return tell(found["project_id"])                              # waits on the owner, or was paused
        elif any(t["status"] == "none" for t in turns):
            await asyncio.gather(*[_think(found, t) for t in turns if t["status"] == "none"])
        elif any(t["status"] == "asking" for t in turns):
            return tell(found["project_id"])                                  # waits on the owner's answers
        else:
            await _post(found, turns)
        tell(found["project_id"])


def _heard(found: dict, seat: dict, conv: dict) -> list[dict]:
    """What a member has heard in a conversation, as the messages it is sent."""
    def name(t):                                         # a round whose row hides names shows "A member"
        hidden = t["sender"] == "agent" and not discussing.row_for(found["table"], t["round"])["names"]
        return "A member" if hidden else t["speaker"] or t["as_name"] or "The person"
    return [{"sender": "agent" if t["agent_id"] == seat["id"] and t["sender"] == "agent" else "owner",
             "text": t["text"] if t["agent_id"] == seat["id"] and t["sender"] == "agent" else f"{name(t)}: {t['text']}"}
            for t in councils.seen_by(found["id"], seat["id"], conv["id"])]


async def _hold_votes(found: dict) -> None:
    """After a round, each vote a member called in it: every voting member in
    the conversation votes once, with a reason, and Agora posts the result.
    All of it is in the conversation, so everyone reads it in the next round."""
    conv = found["conv"]
    for call in councils.pending_calls(found):
        voters = [s for s in found["members"] if s["votes"] and s["id"] in conv["members"] and s["run"] == "Running"]
        cast = await asyncio.gather(*[_vote(found, seat, conv, call) for seat in voters])
        for seat, (vote, reason, reply) in zip(voters, cast):
            if vote:
                made = councils.add_vote(found["id"], conv["id"], seat["id"], f"VOTE: {call['pid']} | {vote} | {reason}")
                store.link_calls(seat["id"], conv["id"], talk_id=made)
        sides = [v.lower() for v, _, _ in cast if v]
        count = ", ".join(f"{sides.count(s)} {s}" for s in sorted(set(sides))) or "no vote"
        councils.add_vote(found["id"], conv["id"], None,
                          f"Result on {call['pid']} ({call['text']}), called by {call['caller']}: {count}.\n\n"
                          f"The case: {call['case']}")
        tell(found["project_id"])


async def _vote(found: dict, seat: dict, conv: dict, call: dict) -> tuple[str, str, object]:
    """One member's vote on a called point: for or against, with its reason; empty when it gave none."""
    messages = _heard(found, seat, conv)
    messages.append({"sender": "owner", "text": prompts.vote_ask(call)})
    try:
        async with _places():
            reply = await say(seat, councils.full_prompt(found, seat, conv), messages, conv["id"], found["epoch"],
                              tail=1, **_member_tools(found, seat))
    except providers.ProviderError as error:
        store.set_agent(seat["id"], "Failed", str(error))
        return "", "", None
    store.add_spend(seat["id"], reply, conv["id"])
    vote, reason = prompts.vote_of(reply.text)
    return vote, reason, reply


async def _think(found: dict, turn: dict) -> None:
    """A member writes its turn of the round, or asks the owner. It has heard
    every earlier round and none of this round's other turns."""
    seat, conv = turn["seat"], turn["conv"]
    if seat["run"] != "Running":
        return councils.save_draft(found, seat["id"], conv["id"], "")
    before = councils.asked(found, seat["id"])
    left = max(prompts.MAX_ASKS - len(before), 0)
    told = prompts.turn_prompt(discussing.row_for(found["table"], found["round"])["told"], found["round"], conv["name"], left)
    answers = [f"- You asked: {q['question']} The person answered: {q['answer']}" for q in before if q["answer"]]
    if answers:
        told += "\nThe person answered you:\n" + "\n".join(answers) + "\nNow write your turn."
    messages = _heard(found, seat, conv)
    told += "\n\n" + prompts.ballot_text(councils.ballot(found["id"], conv["id"]))     # every vote call names one of these
    messages.append({"sender": "owner", "text": told})
    store.set_agent(seat["id"], "Thinking")
    tell(found["project_id"])
    live = _live[(seat["id"], conv["id"])] = Live(found["project_id"])     # a member is one of itself per conversation
    try:
        async with _places():
            reply = await say(seat, councils.full_prompt(found, seat, conv), messages, conv["id"], found["epoch"],
                              tail=1, form=prompts.TURN, live=live, **_member_tools(found, seat))
    except providers.ProviderError as error:
        store.set_agent(seat["id"], "Failed", str(error))
        return councils.save_draft(found, seat["id"], conv["id"], "")
    finally:
        if _live.get((seat["id"], conv["id"])) is live:
            _live.pop((seat["id"], conv["id"]))
    store.add_spend(seat["id"], reply, conv["id"])
    _member_did(found, seat, reply)
    if reply.form:
        reply.text = prompts.from_form(reply.form)
    now = councils.at(found["id"], conv["id"])
    if not now or now["epoch"] != found["epoch"]:
        return                                                               # the setup changed meanwhile
    questions = prompts.asks(reply.text)[:left]
    if questions:
        councils.ask(found, seat, conv["id"], told, reply.text, questions)
    else:
        kind, text = prompts.marked(reply.text)
        if not kind:                                     # neither ADD nor PASS: it goes idle, as with a pass
            text = prompts.PASS
        councils.save_draft(found, seat["id"], conv["id"], text)
    store.set_agent(seat["id"], "Asks you" if questions else "Ready")
    tell(found["project_id"])


async def _in_turn(found: dict, turns: list[dict]) -> bool:
    """A round where members speak one after the other: each writes having
    seen the turns before it, and its turn is posted at once. False when it
    must wait: a member asked the owner, or the council was paused."""
    by = {(t["seat"]["id"], t["conv"]["id"]): t for t in turns}
    for conv in found["conversations"]:
        for seat in councils.order_in(found, conv):
            now = councils.at(found["id"], conv["id"])
            if not now or now["run"] != "Running" or now["epoch"] != found["epoch"]:
                return False
            if seat["mode"] == "moderator":
                await _moderate(now, conv)
                continue
            turn = by.get((seat["id"], conv["id"]))
            if not turn or turn["status"] in ("spoken", "failed"):
                continue
            if turn["status"] == "none":
                await _think(now, turn)
                turn = next(t for t in councils.turn_states(councils.at(found["id"], conv["id"])) if t["seat"]["id"] == seat["id"])
            if turn["status"] == "asking":
                return False
            if turn["status"] == "drafted":
                await _post(now, [turn])
    return True


async def _post(found: dict, turns: list[dict]) -> None:
    """Every turn of the round is in: post them one by one, in the speaking
    order. The moderator, where there is one, speaks at the place the owner chose."""
    written = {(t["seat"]["id"], t["conv"]["id"]): t["text"] for t in turns if t["status"] == "drafted"}
    for conv in found["conversations"]:
        for seat in councils.order_in(found, conv):
            text = written.get((seat["id"], conv["id"]))
            if seat["mode"] == "moderator":
                if len(turns) != 1:
                    await _moderate(found, conv)
            elif text:
                councils.add_turn(found["id"], conv["id"], seat["id"], text)
                store.set_agent(seat["id"], "Nothing to add" if prompts.passed(text) else "Spoke")
                tell(found["project_id"])


async def _moderate(found: dict, conv: dict, whole: bool = False) -> None:
    """The summarizer's turn: after a round, if a member added something in it;
    or, whole, once every member has nothing more to add: the conversation so
    far, if something was said since its last such summary."""
    mod = found["moderator"]
    said = councils.talk(found["id"], conv["id"])
    now = [t for t in said if t["round"] == found["round"]]
    if whole:
        since = said[max([n for n, t in enumerate(said) if t["whole"]], default=-1) + 1:]
        skip = not mod or mod not in councils.order_in(found, conv) or \
            not any(t["sender"] in ("agent", "owner") and not t["passed"] for t in since)
    else:
        skip = any(t["sender"] == "moderator" for t in now) or not any(t["sender"] == "agent" and not t["passed"] for t in now)
    if skip or mod["run"] != "Running":
        return
    store.set_agent(mod["id"], "Thinking")
    tell(found["project_id"])
    messages = [{"sender": "agent", "text": t["text"]} if t["sender"] == "moderator" else
                {"sender": "owner", "text": f"{t['speaker'] or t['as_name'] or 'The person'}: {t['text']}"}
                for t in said if t["sender"] != "agora" and not t["passed"]]
    messages.append({"sender": "owner", "text":
                     f"Every member has nothing more to add. Sum up the whole conversation {conv['name']}: what is agreed, "
                     "where the members differ, and what is undecided." if whole else
                     f"Your turn, round {found['round']}, in the conversation {conv['name']}."})
    try:
        async with _places():
            reply = await say(mod, (mod.get("prompt") or prompts.system("moderator")) + f"\n\nQuestion: {councils.question_of(found)}",
                              messages, conv["id"], found["epoch"], tail=1, **_member_tools(found, mod))
    except providers.ProviderError as error:
        return store.set_agent(mod["id"], "Failed", str(error))
    store.add_spend(mod["id"], reply, conv["id"])
    _member_did(found, mod, reply)
    councils.add_turn(found["id"], conv["id"], mod["id"], reply.text, moderator=True, whole=whole)
    store.set_agent(mod["id"], "Spoke")


async def _result(found: dict, convs: list[dict]) -> list[dict]:
    """The points Agora suggests from what was said in these conversations:
    counted by code where the way ends in a tally, else written in one call."""
    ids = {c["id"] for c in convs}
    said = [t for t in councils.talk(found["id"]) if t["conversation_id"] in ids]
    if found["table"]["result"] == "tally" and (counted := discussing.tally(said)):
        return counted
    words = "\n\n".join(f"{t['speaker'] or 'The person'} ({t['conv']}, round {t['round']}): {t['text']}"
                         for t in said if t["sender"] != "agora" and not t["passed"])
    speaker = found["moderator"] or (found["members"][0] if found["members"] else None)
    extra = "List the options as points, ordered from the most supported to the least." if found["table"]["result"] == "ranking" else ""
    try:
        text = await call(found["project_id"], "outcome", words or councils.question_of(found), speaker["id"] if speaker else None, extra)
    except providers.ProviderError as error:
        return [{"text": f"No result: {error}", "state": "open", "raised_by": "Agora", "votes": []}]
    return prompts.parse(text).get("points", [])


async def end_discussion(council_id: int, why: str = "You ended the conversation.", conversation_id: int | None = None) -> None:
    """End one conversation, or all that still run: Agora suggests each one's
    own result; the members' words stay as they were. Once every conversation
    has ended, Agora suggests the council's result from all of them, which the
    owner edits, adds to and confirms."""
    found = councils.get(council_id)
    points = []
    for conv in found["conversations"]:
        if not conv["ended"] and conversation_id in (None, conv["id"]):
            councils.agora_line(council_id, why, conv["id"])
            points = await _result(found, [conv])
            councils.end_conversation(council_id, conv["id"], points)
    found = councils.get(council_id)
    if found["state"] == "Running" and all(c["ended"] for c in found["conversations"]):
        only = len(found["conversations"]) == 1         # one conversation: its result is the council's
        councils.end(council_id, found["conversations"][0]["outcome"] if only else await _result(found, found["conversations"]))
    tell(found["project_id"])


def end_now(council_id: int, conversation_id: int | None = None):
    """The owner ends a conversation, or all of them, early: what is under way there is dropped."""
    _drop(council_id, conversation_id)
    return end_discussion(council_id, conversation_id=conversation_id)


def _member_tools(found: dict, seat: dict) -> dict:
    """What a member's turn may use: the tools the owner set, in the project folder."""
    tools = councils.tools_of(found, seat)[0]
    if not tools:
        return {}
    return {"folder": store.get_project(found["project_id"])["folder"], "look": True, "allow": tools}


def _member_did(found: dict, seat: dict, reply) -> None:
    """What a member wrote or ran in its turn is committed under its name, as any agent's is."""
    if any(item["kind"] in ("wrote", "ran") for item in reply.looked_up or []):
        repo.commit(found["project_id"], f"{seat['name']}: {found['name']}", seat["name"], agent_id=seat["id"])


def plan_councils(subtask_ids: list[int]) -> None:
    """Make the council of each planned subtask that a council works on; each waits in Setup."""
    for subtask_id in subtask_ids:
        later(_council_for(subtask_id))


async def _council_for(subtask_id: int) -> None:
    task_id, question, name = steps.council_question(subtask_id)
    same = councils.named(task_id, f"Council: {name}") if name else None      # one council may work on several subtasks
    if same:
        councils.also_asked(same, question)
        council_id = same
    else:
        council_id = await suggest_setup(task_id, question, [], name)
    work._set(subtask_id, council_id=council_id)
    tell(store.project_of("task", task_id))


async def suggest_setup(task_id: int, question: str, files: list[str], name: str = "") -> int:
    """Agora suggests the seats and the way of discussing; the council waits in Setup."""
    project_id = store.project_of("task", task_id)
    try:
        text = await call(project_id, "setup", question)
    except providers.ProviderError:
        text = "{}"
    suggested = prompts.parse(text)
    if not suggested.get("seats"):
        suggested["seats"] = [{"name": "Member A", "role": "Gives one view", "votes": True},
                              {"name": "Member B", "role": "Gives another view", "votes": True}]
    council_id = councils.create(task_id, question, suggested, files, name=f"Council: {name}" if name else "")
    tell(project_id)
    return council_id


# ---------- telling the open screens

def listen(project_id: int) -> asyncio.Queue:
    queue: asyncio.Queue = asyncio.Queue()
    _listeners.setdefault(project_id, set()).add(queue)
    return queue


def stop_listening(project_id: int, queue: asyncio.Queue) -> None:
    _listeners.get(project_id, set()).discard(queue)


def tell(project_id: int | None) -> None:
    for key in {project_id, EVERYTHING}:
        for queue in _listeners.get(key, set()):
            queue.put_nowait("changed")
