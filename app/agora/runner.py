"""Keeps the agents working.

An agent's turn runs inside the program, not inside a browser, so it goes
on when every browser is closed. When a turn ends, the
screens that are open are told, so they can fetch the changed piece.
"""

import asyncio

from . import providers, say_back, store

_turns: dict[int, asyncio.Task] = {}
_listeners: dict[int, set[asyncio.Queue]] = {}


def start_turn(agent_id: int) -> None:
    """Give the agent its turn. Does nothing if it is already taking one."""
    running = _turns.get(agent_id)
    if running and not running.done():
        return
    store.set_agent(agent_id, "Thinking")
    _turns[agent_id] = asyncio.create_task(_turn(agent_id))


async def _turn(agent_id: int) -> None:
    agent = store.get_agent(agent_id)
    try:
        reply = await providers.get().complete(
            say_back.SYSTEM_PROMPT, store.messages(agent_id), agent["model"], agent["effort"])
    except providers.ProviderError as error:
        # Only this agent stops; the rest of the work carries on.
        store.set_agent(agent_id, "Failed", str(error))
    else:
        store.add_message(agent_id, "agent", reply.text)   # stored unchanged
        store.add_spend(agent_id, reply.tokens, reply.money)
        store.set_agent(agent_id, "Asks you")
    tell(agent["project_id"])


def resume() -> None:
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


def tell(project_id: int) -> None:
    for queue in _listeners.get(project_id, set()):
        queue.put_nowait("changed")
