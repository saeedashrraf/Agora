"""Screens and actions for a step's plan, its tasks and subtasks, and an agent's
own setup (slices 4, 5 and 7)."""

import json

from fastapi import Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from . import past, prompts, repo, runner, steps, store, work
from fastapi import APIRouter

from .web import _frame, _framed, _past_counts, _step_context, page

router = APIRouter()


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _back(url: str, project_id: int | None):
    runner.tell(project_id)
    return RedirectResponse(url, status_code=303)


def _step_row(step_id: int) -> dict:
    row = store._level_row("step", step_id)
    if not row:
        raise HTTPException(404, "There is no such step.")
    return row


# ---------- the plan

@router.get("/projects/{project_id}/steps/{number}/plan", response_class=HTMLResponse)
async def plan_view(request: Request, project_id: int, number: int):
    return page(request, "plan.html", **_step_context(project_id, number))


@router.post("/steps/{step_id}/plan/agree")
async def agree_plan(request: Request, step_id: int, success: str = Form("")):
    row = _step_row(step_id)
    form = await request.form()
    chosen = [int(i) for i in form.getlist("check")]
    try:
        started, for_councils = steps.agree_plan(step_id, _lines(success), chosen)
    except ValueError as error:
        raise HTTPException(409, str(error))
    runner.start_all(started)
    runner.plan_councils(for_councils)
    return _back(f"/projects/{row['project_id']}/steps/{row['number']}", row["project_id"])


@router.post("/steps/{step_id}/tasks")
async def add_task(step_id: int, name: str = Form(...), goal: str = Form("")):
    row = _step_row(step_id)
    if not name.strip():
        raise HTTPException(400, "Give the task a name.")
    task_id = steps.add_task(step_id, name, goal)
    return _back(f"/tasks/{task_id}", row["project_id"])


@router.post("/projects/{project_id}/understanding/agents")
async def add_understanding_agents(request: Request, project_id: int):
    """The owner adds one or more agents to Understanding: one per filled row."""
    form = await request.form()
    step = store.get_step(project_id, 1)
    if not step or step["state"] != "Running":
        raise HTTPException(409, "Agents join Understanding only while it runs.")
    project = store.get_project(project_id)
    added = []
    for n in range(5):
        name, role = (form.get(f"name-{n}") or "").strip(), (form.get(f"role-{n}") or "").strip()
        if name and role:
            added.append(store.add_understanding_agent(project_id, name, role, (form.get(f"background-{n}") or "").strip(),
                                                       form.get(f"model-{n}") or project["model"], project["effort"]))
    if not added:
        raise HTTPException(400, "Give each new agent a name and a role.")
    runner.start_all(added)
    return _back(f"/projects/{project_id}/steps/1", project_id)


# ---------- finishing a step, and the next one

@router.post("/steps/{step_id}/finish")
async def finish(step_id: int):
    row = _step_row(step_id)
    try:
        steps.finish_step(step_id)
    except ValueError as error:
        raise HTTPException(409, str(error))
    runner.later(runner.next_options(step_id))
    return _back(f"/projects/{row['project_id']}/steps/{row['number']}", row["project_id"])


@router.post("/steps/{step_id}/not-yet")
async def not_yet(step_id: int):
    row = _step_row(step_id)
    steps.not_yet(step_id)
    return _back(f"/projects/{row['project_id']}/steps/{row['number']}", row["project_id"])


@router.post("/steps/{step_id}/plan/again")
async def plan_again(step_id: int, thoughts: str = Form("")):
    """Ask the Planner for a different plan, with the owner's thoughts. Its plan waits for the owner to agree."""
    row = _step_row(step_id)
    planner = store.planner_of(step_id)
    if not planner or row["state"] == "Finished":
        raise HTTPException(409, "This step has no Planner to ask.")
    said = thoughts.strip()
    store.add_message(planner, "owner", "Propose a different plan." + (f" My thoughts:\n{said}" if said else ""), kind="reply")
    store.resume_agent(planner)
    runner.start_turn(planner)
    return _back(f"/projects/{row['project_id']}/steps/{row['number']}/plan", row["project_id"])


@router.post("/steps/{step_id}/next")
async def start_next(step_id: int, name: str = Form(...), end: str = Form("")):
    """Start an option for the next step, as it is or changed first."""
    row = _step_row(step_id)
    if row["state"] != "Finished" or not name.strip():
        raise HTTPException(409, "Finish the step first, and give the next step a name.")
    number = steps.start_step(row["project_id"], name, end)
    planner = store.planner_of(store.get_step(row["project_id"], number)["id"])
    runner.start_turn(planner)
    return _back(f"/projects/{row['project_id']}/steps/{number}", row["project_id"])


@router.post("/steps/{step_id}/options/council")
async def options_to_council(step_id: int):
    """Send the options to a council: a task in the finished step where a council weighs them."""
    row = _step_row(step_id)
    options = steps.options_of(row)
    from .db import connect
    with connect() as con:                              # asked before: the council that is already there
        there = con.execute("select c.id from councils c join tasks t on t.id = c.task_id where t.step_id = ?"
                            " and t.name = 'Choose the next step' and c.state != 'Ended' order by c.id", (step_id,)).fetchone()
    if there:
        return _back(f"/councils/{there[0]}", row["project_id"])
    task_id = steps.add_task(step_id, "Choose the next step", "The owner picks the next step.")
    question = "Which next step should we take? The options:\n" + "\n".join(
        f"- {o['name']}: {o.get('reason', '')} (done when: {o.get('end', '')})" for o in options)
    council_id = await runner.suggest_setup(task_id, question, [])
    return _back(f"/councils/{council_id}", row["project_id"])


@router.post("/projects/{project_id}/complete")
async def complete(project_id: int):
    if not store.get_project(project_id):
        raise HTTPException(404, "There is no such project.")
    steps.finish_project(project_id)
    return _back("/", project_id)


# ---------- a task and its subtasks

def _task_context(task_id: int) -> dict:
    found = work.task(task_id)
    if not found:
        raise HTTPException(404, "There is no such task.")
    project_id = store.project_of("task", task_id)
    context = _frame(project_id, "task", task_id, found["step_id"])
    from . import councils
    step = store._level_row("step", found["step_id"])
    context.update(task=found, takers=work.takers(task_id), ready=work.ready(task_id),
                   parts=work.parts(found["step_id"]) if found["kind"] == "join" else [],
                   whole=work.whole_result(found["step_id"]) if found["kind"] == "whole" else None,
                   success=json.loads(step["success"] or "[]"),
                   task_councils=[councils.get(c["id"]) for c in context["item"]["councils"]],
                   clip=past.clipboard(), files=repo.files_of(project_id, "task", task_id),
                   counts=_past_counts(project_id), step_row=step,
                   step_plan=steps.plan_of(step), step_proposed=steps.proposed_of(step))
    return context


@router.get("/tasks/{task_id}", response_class=HTMLResponse)
async def task_view(request: Request, task_id: int, part: str = ""):
    return _framed(request, "task.html", "_task_live.html", part, _task_context(task_id))


@router.post("/tasks/{task_id}/subtasks")
async def add_subtask(task_id: int, name: str = Form(...), success: str = Form(""), requirements: str = Form(""),
                checks: str = Form("")):
    if not work.task(task_id) or not name.strip():
        raise HTTPException(400, "Give the subtask a name.")
    runner.start_turn(work.add(task_id, name, success, _lines(requirements), _lines(checks)))
    return _back(f"/tasks/{task_id}", store.project_of("task", task_id))


def _sub(subtask_id: int) -> dict:
    found = work.subtask(subtask_id)
    if not found:
        raise HTTPException(404, "There is no such subtask.")
    return found


@router.post("/subtasks/{subtask_id}/{action}")
async def subtask_action(subtask_id: int, action: str, reason: str = Form(""), agent_id: str = Form(""),
                   council_id: str = Form(""), new_agent: str = Form("")):
    """Start the work, check it, accept it, reject it, or change who works on it."""
    sub = _sub(subtask_id)
    project_id = store.project_of("task", sub["task_id"])
    try:
        if action == "start":
            runner.start_turn(work.start(subtask_id))
        elif action == "check":
            runner.start_turn(work.check(subtask_id))
        elif action == "accept":
            work.accept(subtask_id)
            started, for_councils = steps.start_ready_subtasks(sub["task_id"])     # the subtasks that came after it
            runner.start_all(started)
            runner.plan_councils(for_councils)
        elif action == "reject":
            runner.start_turn(work.reject(subtask_id, reason))
        elif action == "change":
            taken = work.change(subtask_id, int(agent_id) if agent_id else None,
                                int(council_id) if council_id else None, new_agent or None)
            if taken:
                runner.start_turn(taken)
        else:
            raise HTTPException(404, "There is no such action.")
    except ValueError as error:
        raise HTTPException(409, str(error))
    return _back(f"/tasks/{sub['task_id']}", project_id)


@router.post("/tasks/{task_id}/confirm")
async def confirm_task(task_id: int):
    project_id = store.project_of("task", task_id)
    try:
        follows = work.confirm(task_id)
    except ValueError as error:
        raise HTTPException(409, str(error))
    step_id = work.task(task_id)["step_id"]
    started, for_councils = steps.start_ready(step_id)      # the tasks that came after this one, if nothing else holds them
    runner.start_all(started)
    runner.plan_councils(for_councils)
    if follows == "join":
        joined = work.kind_task(step_id, "join")
        runner.later(runner.ways(joined["id"]))
    elif follows == "whole":
        runner.start_turn(work.start_whole(step_id))
    return _back(f"/tasks/{task_id}", project_id)


@router.post("/tasks/{task_id}/way")
async def agree_way(task_id: int, way: str = Form(...)):
    try:
        runner.start_turn(work.agree_way(task_id, way))
    except ValueError as error:
        raise HTTPException(409, str(error))
    return _back(f"/tasks/{task_id}", store.project_of("task", task_id))


@router.post("/tasks/{task_id}/whole/{decision}")
async def decide_whole(task_id: int, decision: str, reason: str = Form("")):
    """Accept the whole, or send it back with a reason to the agent that joined it."""
    found = work.task(task_id)
    if not found or found["kind"] != "whole" or not found["subtasks"]:
        raise HTTPException(404, "There is no whole to decide.")
    try:
        if decision == "accept":
            work.accept(found["subtasks"][0]["id"])
            work.confirm(task_id)
        elif decision == "back":
            runner.start_turn(work.send_back_whole(found["step_id"], reason))
        else:
            raise HTTPException(404, "Accept or send back.")
    except ValueError as error:
        raise HTTPException(409, str(error))
    return _back(f"/tasks/{task_id}", store.project_of("task", task_id))


# ---------- an agent's own setup

@router.post("/agents/{agent_id}/prompt")
async def change_prompt(agent_id: int, prompt: str = Form(...)):
    """The owner's version of the agent's instructions, sent to it as a new message."""
    agent = store.get_agent(agent_id)
    if not agent or not prompt.strip():
        raise HTTPException(400, "Write the instructions.")
    from .db import connect
    with connect() as con:
        con.execute("update agents set prompt = ? where id = ?", (prompt.strip(), agent_id))
    if agent["mode"] in ("member", "moderator"):      # it reads its instructions afresh on its next turn
        from . import councils
        councils.changed(agent["council_id"])
        if councils.get(agent["council_id"])["state"] == "Running":
            runner.run_round(agent["council_id"], restart=True)      # the round starts again
        return _back(f"/agents/{agent_id}", agent["project_id"])
    store.add_message(agent_id, "owner", "I changed your instructions. From now on:\n\n" + prompt.strip(), kind="reply")
    store.resume_agent(agent_id)
    runner.start_turn(agent_id)
    return _back(f"/agents/{agent_id}", agent["project_id"])


@router.post("/agents/{agent_id}/path")
async def switch_path(agent_id: int, path_id: int = Form(...)):
    agent = store.get_agent(agent_id)
    if not agent or path_id not in {p["id"] for p in past.conversation_paths(agent_id)}:
        raise HTTPException(404, "There is no such path.")
    past.switch_path(agent_id, path_id)
    return _back(f"/agents/{agent_id}", agent["project_id"])


@router.get("/messages/{message_id}/box", response_class=HTMLResponse)
async def message_box(message_id: int):
    """The message's text in a box, to change it before sending it again."""
    from html import escape
    from .db import connect
    with connect() as con:
        row = con.execute("select text from messages where id = ?", (message_id,)).fetchone()
    if not row:
        raise HTTPException(404, "There is no such message.")
    return HTMLResponse(f'<textarea name="text" rows="4" aria-label="The message, changed">{escape(row[0])}</textarea>')


@router.post("/messages/{message_id}/{action}")
async def message_action(message_id: int, action: str, text: str = Form(""), name: str = Form("")):
    """Edit a message (kept as a new version), go back to before it, or fork from it."""
    from .db import connect
    with connect() as con:
        row = con.execute("select agent_id, sender from messages where id = ?", (message_id,)).fetchone()
    if not row:
        raise HTTPException(404, "There is no such message.")
    agent_id = row["agent_id"]
    if action == "edit":
        if not text.strip():
            raise HTTPException(400, "The changed message is empty.")
        cut = runner.cut(agent_id)                     # an answer under way was for the old words
        past.edit_message(message_id, text)
        if row["sender"] == "owner":
            store.resume_agent(agent_id)
            runner.start_turn(agent_id)
        elif cut:
            store.set_agent(agent_id, "Asks you")
    elif action == "restore":
        runner.cut(agent_id)                           # an answer under way was for a message taken back
        past.go_back_to(message_id)
    elif action == "fork":
        past.fork_from(message_id, name)
    else:
        raise HTTPException(404, "There is no such action.")
    return _back(f"/agents/{agent_id}", store.project_of("agent", agent_id))
