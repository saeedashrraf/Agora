"""Keeps the agents working.

An agent's turn runs inside the program, not inside a browser, so it goes
on when every browser is closed. When something changes, the screens that
are open are told, so they can fetch the changed piece.

Pause lets a call in flight finish and keeps its answer; nothing new starts
until Resume. Stop throws the call in flight away and puts the message it
was answering back in the send box.
"""

import asyncio

from . import providers, say_back, store

_turns: dict[int, asyncio.Task] = {}
_listeners: dict[int, set[asyncio.Queue]] = {}
EVERYTHING = 0  # listeners on All projects hear every project


def start_turn(agent_id: int) -> None:
    """Give the agent its turn, unless it is taking one, is not running, or a
    spend limit above it is reached. Then the level whose limit is reached is
    paused, marked 'limit reached', and waits for the owner."""
    running = _turns.get(agent_id)
    if running and not running.done():
        return
    agent = store.get_agent(agent_id)
    if not agent or agent["run"] != "Running":
        return
    if _hold_at_limit(agent_id):
        return
    store.set_agent(agent_id, "Thinking")
    _turns[agent_id] = asyncio.create_task(_turn(agent_id))


def _hold_at_limit(agent_id: int) -> bool:
    reached = store.limit_reached(agent_id)
    if not reached:
        return False
    store.set_run(*reached, "Paused", reason="limit reached")
    tell(store.project_of(*reached))
    return True


def _instructions(agent: dict) -> str:
    models = [(m.id, m.efforts) for m in store.saved_models()[0]]
    return say_back.system_prompt(models, agent.get("role") if agent.get("council_id") else None,
                                  agent.get("background"))


async def _turn(agent_id: int) -> None:
    agent = store.get_agent(agent_id)
    try:
        reply = await providers.get().complete(
            _instructions(agent), store.messages(agent_id), agent["model"], agent["effort"],
            folder=agent["project_folder"], look=True)
    except asyncio.CancelledError:
        raise  # Stop: nothing is kept; stop() puts the message back in the send box
    except providers.ProviderError as error:
        # Only this agent stops; the rest of the work carries on.
        store.set_agent(agent_id, "Failed", str(error))
    else:
        said = say_back.read(reply.text)
        message_id = store.add_message(agent_id, "agent", reply.text,   # stored unchanged
                                       kind="expand" if said.expanded is not None else "say",
                                       looked_up=reply.looked_up)
        store.add_spend(agent_id, reply)
        if said.request:
            store.create_request(agent_id, message_id, said.request)
        store.set_agent(agent_id, "Asks you")
        if agent["council_id"] and said.is_say_back:
            await _compare(agent["council_id"], agent_id)
        _hold_at_limit(agent_id)   # the limit is checked again, so the next call cannot start
    tell(agent["project_id"])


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
        reply = await providers.get().complete(
            say_back.COMPARE_PROMPT, [{"sender": "owner", "text": text}], agent["model"], agent["effort"])
    except providers.ProviderError:
        return
    store.add_spend(by_agent, reply)
    store.save_comparison(council_id, reply.text)


async def suggest_answer(agent_id: int) -> str:
    """Draft an answer to the agent's question, for the owner to check. Not
    put in the conversation; its spend counts toward the agent."""
    agent = store.get_agent(agent_id)
    reply = await providers.get().complete(say_back.SUGGEST_PROMPT, store.messages(agent_id),
                                           agent["model"], agent["effort"])
    store.add_spend(agent_id, reply)
    tell(agent["project_id"])
    return reply.text.strip()


# ---------- pause, stop, resume

def pause(level: str, level_id: int) -> None:
    store.set_run(level, level_id, "Paused")   # calls in flight finish by themselves
    tell(store.project_of(level, level_id))


def stop(level: str, level_id: int) -> None:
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
    tell(store.project_of(level, level_id))


def take_up_cut_off_work() -> None:
    """Called when Agora starts: take up every turn that was cut off."""
    for agent_id in store.thinking_agents():
        start_turn(agent_id)


async def wait_until_quiet() -> None:
    """For the tests: wait for every running turn to end."""
    while any(not t.done() for t in _turns.values()):
        await asyncio.sleep(0.01)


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
