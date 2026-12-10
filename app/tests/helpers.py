"""Shared steps for the requirement tests: each test is marked with the
requirement it checks, and carries its words and stories as its docstring."""

import json
from pathlib import Path

from test_slice_zero import agora, fake_models, start  # noqa: F401  (the fixture and helpers)

REQS = json.loads((Path(__file__).parent / "requirements.json").read_text(encoding="utf-8"))
COVERED: set[str] = set()


def req(*ids: str):
    """Mark a test with the requirements it checks."""
    def mark(test):
        for i in ids:
            assert i in REQS, f"No requirement {i}"
            COVERED.add(i)
        test.__doc__ = "\n".join(f"{i} [{REQS[i]['stories']}]: {REQS[i]['text']}" for i in ids)
        return test
    return mark


def confirmed(agora, idea="A booking page for my barber shop"):
    """A project whose understanding is confirmed."""
    start(agora, idea=idea)
    agora.post("/agents/1/messages", data={"text": "Customers"})
    agora.quiet()
    agora.post("/projects/1/steps/1/confirm")


def step_two(agora):
    """Step 1 finished and step 2 started; its Planner has proposed the plan."""
    confirmed(agora)
    agora.post("/steps/1/finish")
    agora.quiet()
    agora.post("/steps/1/next", data={"name": "Build it", "end": "It works"})
    agora.quiet()
    from agora import store
    return store.get_step(1, 2)


def planned(agora, checks=("0",)):
    """Step 2's plan agreed: two work tasks, Join the parts and Check the whole."""
    step = step_two(agora)
    agora.post(f"/steps/{step['id']}/plan/agree", data={"success": "It works\nIt is quick", "check": list(checks)})
    agora.quiet()
    from agora import store
    return store.get_step(1, 2)


def work_tasks(step):
    from agora import work
    return [work.task(t["id"]) for t in step["tasks"] if t["kind"] == "work"]


def worked(agora, checks=("0",)):
    """Every work subtask said back, started, and finished."""
    step = planned(agora, checks)
    for task in work_tasks(step):
        for sub in task["subtasks"]:
            agora.post(f"/subtasks/{sub['id']}/start")
    agora.quiet()
    from agora import store
    return store.get_step(1, 2)


def accepted(agora, checks=("0",)):
    """Every work subtask accepted and its task confirmed; the ways of joining are in."""
    step = worked(agora, checks)
    for task in work_tasks(step):
        for sub in task["subtasks"]:
            agora.post(f"/subtasks/{sub['id']}/accept")
        agora.post(f"/tasks/{task['id']}/confirm")
    agora.quiet()
    from agora import store
    return store.get_step(1, 2)


def joined(agora, checks=("0",)):
    """The parts joined in the agreed way, accepted, and the whole checked."""
    from agora import work
    step = accepted(agora, checks)
    join = work.kind_task(step["id"], "join")
    agora.post(f"/tasks/{join['id']}/way", data={"way": "One folder"})
    agora.quiet()
    join = work.kind_task(step["id"], "join")
    agora.post(f"/subtasks/{join['subtasks'][0]['id']}/accept")
    agora.post(f"/tasks/{join['id']}/confirm")
    agora.quiet()
    return step


def a_council(agora, task_id=2, question="Which day to launch?", files="docs/understanding.md"):
    """A council called in a task, in Setup. Returns its id."""
    r = agora.post("/councils/call", data={"task_id": str(task_id), "question": question, "files": files},
                   follow_redirects=False)
    return int(r.headers["location"].split("/")[2].split("?")[0])


def location(response) -> str:
    return response.headers["location"]
