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
    """Give the agent its turn, unless it is taking one or is not running."""
    running = _turns.get(agent_id)
    if running and not running.done():
        return
    agent = store.get_agent(agent_id)
    if not agent or agent["run"] != "Running":
        return
    store.set_agent(agent_id, "Thinking")
    _turns[agent_id] = asyncio.create_task(_turn(agent_id))


async def _turn(agent_id: int) -> None:
    agent = store.get_agent(agent_id)
    try:
        reply = await providers.get().complete(
            say_back.SYSTEM_PROMPT, store.messages(agent_id), agent["model"], agent["effort"])
    except asyncio.CancelledError:
        raise  # Stop: nothing is kept; stop() puts the message back in the send box
    except providers.ProviderError as error:
        # Only this agent stops; the rest of the work carries on.
        store.set_agent(agent_id, "Failed", str(error))
    else:
        store.add_message(agent_id, "agent", reply.text)   # stored unchanged
        store.add_spend(agent_id, reply.tokens, reply.money)
        store.set_agent(agent_id, "Asks you")
    tell(agent["project_id"])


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
