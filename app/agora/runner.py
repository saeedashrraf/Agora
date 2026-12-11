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

from . import config, councils, prompts, providers, repo, say_back, steps, store, work

_turns: dict[int, asyncio.Task] = {}
_jobs: set[asyncio.Task] = set()
_rounds: dict[int, asyncio.Task] = {}
_listeners: dict[int, set[asyncio.Queue]] = {}
EVERYTHING = 0  # listeners on All projects hear every project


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
    store.set_agent(agent_id, "Thinking")
    _turns[agent_id] = asyncio.create_task(_turn(agent_id))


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
        return {"work": True}
    return {"look": mode in ("work", "check", "whole")}


async def _work(agent_id: int) -> None:
    agent = store.get_agent(agent_id)
    try:
        reply = await providers.get(agent["model"]).complete(
            _instructions(agent), store.messages(agent_id), agent["model"], agent["effort"],
            folder=agent["project_folder"], **_tools(agent))
    except asyncio.CancelledError:
        raise  # Stop: nothing is kept; stop() puts the message back in the send box
    except providers.ProviderError as error:
        # Only this agent stops; the rest of the work carries on.
        store.set_agent(agent_id, "Failed", str(error))
    else:
        await _answered(agent, reply)
        _hold_at_limit(agent_id)   # the limit is checked again, so the next call cannot start
    tell(agent["project_id"])


async def _answered(agent: dict, reply) -> None:
    agent_id, mode = agent["id"], agent["mode"]
    said = say_back.read(reply.text) if mode == "understand" else None
    kind = "expand" if said and said.expanded is not None else "say"
    message_id = store.add_message(agent_id, "agent", reply.text, kind=kind,   # stored unchanged
                                   looked_up=reply.looked_up)
    store.add_spend(agent_id, reply)
    if any(item["kind"] in ("wrote", "ran") for item in reply.looked_up):
        repo.commit(agent["project_id"], f"{agent['name']}: {agent['task_name']}", agent["name"],
                    agent_id=agent_id, message_id=message_id)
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
        found = _rounds.pop(council_id, None)
        if found and not found.done():
            found.cancel()
    for agent_id in store.set_run(level, level_id, "Stopped"):
        turn = _turns.pop(agent_id, None)
        if turn and not turn.done():
            turn.cancel()
            store.take_back_prompt(agent_id)
    tell(store.project_of(level, level_id))


def resume(level: str, level_id: int) -> None:
    for agent_id in store.set_run(level, level_id, "Running"):
        if store.unanswered(agent_id):
            start_turn(agent_id)
    for council_id in store.councils_in(level, level_id):
        found = councils.get(council_id)
        if found["state"] == "Running" and _round_left(found):
            run_round(council_id, again=True)
    tell(store.project_of(level, level_id))


def take_up_cut_off_work() -> None:
    """Called when Agora starts: take up every turn that was cut off."""
    for agent_id in store.thinking_agents():
        start_turn(agent_id)


async def wait_until_quiet() -> None:
    """For the tests: wait for every running turn, round and job to end."""
    while any(not t.done() for t in [*_turns.values(), *_rounds.values(), *_jobs]):
        await asyncio.sleep(0.01)


# ---------- a council's rounds

def _round_left(found: dict) -> bool:
    spoke = {t["agent_id"] for t in councils.talk(found["id"]) if t["round"] == found["round"] and t["sender"] == "agent"}
    return any(s["id"] not in spoke for s in found["members"])


def run_round(council_id: int, again: bool = False, only: int | None = None) -> None:
    """Start a round, or (again) finish the one under way. only: one member
    answers now, because the owner mentioned it."""
    found = _rounds.get(council_id)
    if found and not found.done():
        if only is None:
            return
    _rounds[council_id] = asyncio.create_task(_round(council_id, again, only))


async def _round(council_id: int, again: bool, only: int | None) -> None:
    found = councils.get(council_id)
    if only is None and not again:
        councils.take_restart(council_id)
        councils.begin_round(council_id)
    found = councils.get(council_id)
    order = [s for s in found["members"] if only is None or s["id"] == only]
    spoke = {(t["agent_id"], t["conversation_id"]) for t in councils.talk(council_id)
             if t["round"] == found["round"] and t["sender"] == "agent"}
    for conv in found["conversations"]:
        queue = [s for s in order if s["id"] in conv["members"] and (only or (s["id"], conv["id"]) not in spoke)]
        while queue:
            found = councils.get(council_id)
            if found["run"] != "Running" or found["state"] != "Running":
                return
            if councils.take_restart(council_id):
                return await _round(council_id, False, None) if only is None else None
            seat = queue.pop(0)
            if found["moderator"] and only is None and found["way"] == "Moderated":
                seat = await _moderate(found, conv, queue + [seat]) or seat
                queue = [s for s in queue if s["id"] != seat["id"]]
            await _speak(found, conv, seat)
    tell(found["project_id"])


async def _speak(found: dict, conv: dict, seat: dict) -> None:
    alone = found["round"] == 1 and not any(t["agent_id"] == seat["id"] for t in councils.talk(found["id"]))
    heard = councils.seen_by(found["id"], seat["id"], alone)
    messages = [{"sender": "agent" if t["agent_id"] == seat["id"] else "owner",
                 "text": t["text"] if t["agent_id"] == seat["id"] else
                 f"{t['speaker'] or t['as_name'] or 'The person'} ({t['conv']}): {t['text']}"} for t in heard]
    messages.append({"sender": "owner", "text": f"Your turn in the conversation {conv['name']}, round {found['round']}."})
    store.set_agent(seat["id"], "Thinking")
    tell(found["project_id"])
    try:
        async with _places():
            reply = await providers.get(seat["model"]).complete(
                seat.get("prompt") or prompts.system("member", councils.brief(found, seat)),
                messages, seat["model"], seat["effort"])
    except providers.ProviderError as error:
        store.set_agent(seat["id"], "Failed", str(error))
        return
    councils.add_turn(found["id"], conv["id"], seat["id"], reply.text, alone)
    store.add_spend(seat["id"], reply)
    _, question = prompts.votes_and_asks(reply.text)
    store.set_agent(seat["id"], "Asks you" if question else "Idle")
    tell(found["project_id"])


async def _moderate(found: dict, conv: dict, waiting: list[dict]) -> dict | None:
    mod = found["moderator"]
    names = "\n".join(f"- {s['name']}" for s in waiting)
    try:
        reply = await providers.get(mod["model"]).complete(
            prompts.system("moderator", "Who may speak next:\n" + names),
            [{"sender": "owner", "text": "\n".join(t["text"] for t in councils.talk(found["id"], conv["id"])[-6:])
              or found["question"]}], mod["model"], mod["effort"])
    except providers.ProviderError:
        return None
    councils.add_turn(found["id"], conv["id"], mod["id"], reply.text, False, moderator=True)
    store.add_spend(mod["id"], reply)
    chosen = prompts.next_speaker(reply.text) or ""
    return next((s for s in waiting if s["name"].lower() == chosen.lower()), None)


async def end_discussion(council_id: int) -> None:
    """End the discussion: one call lists its points; the members' words stay as they were."""
    found = councils.get(council_id)
    words = "\n\n".join(f"{t['speaker'] or 'The person'} ({t['conv']}, round {t['round']}): {t['text']}"
                         for t in councils.talk(council_id))
    speaker = found["moderator"] or (found["members"][0] if found["members"] else None)
    try:
        text = await call(found["project_id"], "outcome", words or found["question"], speaker["id"] if speaker else None)
    except providers.ProviderError as error:
        text = json.dumps({"points": [{"text": f"No outcome: {error}", "state": "open", "raised_by": "Agora", "votes": []}]})
    councils.end(council_id, text)
    tell(found["project_id"])


async def suggest_setup(task_id: int, question: str, files: list[str]) -> int:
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
    council_id = councils.create(task_id, question, suggested, files)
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
