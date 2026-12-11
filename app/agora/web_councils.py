"""Screens and actions for councils: setup, discussion and outcome (slices 8 and 9)."""

from fastapi import Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from . import councils, past, prompts, providers, runner, store
from fastapi import APIRouter

from .web import _frame, _framed, page

router = APIRouter()


def _get(council_id: int) -> dict:
    found = councils.get(council_id)
    if not found:
        raise HTTPException(404, "There is no such council.")
    return found


def _back(council_id: int, view: str = "setup", project_id: int | None = None):
    runner.tell(project_id or store.project_of("council", council_id))
    return RedirectResponse(f"/councils/{council_id}?view={view}", status_code=303)


@router.post("/councils/call")
async def call(task_id: int = Form(...), question: str = Form(...), files: str = Form("")):
    """Call a council: the question and the files that matter. Agora suggests
    the seats and the way of discussing; nothing runs until the owner starts it."""
    if not store._level_row("task", task_id) or not question.strip():
        raise HTTPException(400, "Give the question, in a task.")
    paths = [line.strip() for line in files.splitlines() if line.strip()]
    council_id = await runner.suggest_setup(task_id, question.strip(), paths)
    return _back(council_id)


@router.get("/councils/{council_id}", response_class=HTMLResponse)
async def council_view(request: Request, council_id: int, view: str = "setup", conv: int = 0, part: str = ""):
    found = _get(council_id)
    context = _frame(found["project_id"], "council", council_id, found["step_id"])
    talk = councils.talk(council_id, conv or None)
    members_of = {c["id"]: c["members"] for c in found["conversations"]}
    for t in talk:
        if t["sender"] == "owner":
            t["lonely"] = not [m for m in members_of.get(t["conversation_id"], []) if m != t["as_agent"]]
    context.update(phase=_phase(found), council=found, view=view, conv=conv, talk=talk, ways=prompts.WAYS, setups=councils.setups(),
                   models=store.saved_models()[0], clip=past.clipboard(),
                   spoke=_spent(found), paths=councils.discussion_paths(council_id), asks_by=[[q for q in found["questions"] if q["agent_id"] == s["id"]] for s in found["members"] if s["asks"]],
                   full={s["id"]: councils.full_prompt(found, s) for s in found["members"]}, way_means=prompts.WAY_MEANS,
                   draft=store.setting(f"council-draft-{council_id}", None) or {}, names={x["id"]: x["name"] for x in found["seats"]})
    return _framed(request, "council.html", "_council_live.html", part, context)


def _phase(found: dict) -> str:
    """One line on where the discussion stands."""
    if found["state"] == "Setup":
        return "Not started."
    if found["state"] == "Ended":
        return "Ended. The result is confirmed." if found["confirmed"] else "Ended. The result waits for you to confirm it."
    if found["run"] != "Running":
        return found["run"] + "."
    if found["resting"]:
        return "No member has anything more to add. It waits for you: go on, or end the discussion."
    if found["questions"]:
        n = len(found["questions"])
        return f"Agora waits for your answer to {n} question{'s' if n != 1 else ''}. The members write on once all are answered."
    turns = councils.turn_states(found)
    left = sum(1 for t in turns if t["status"] == "none")
    if left:
        return f"Round {found['round']}: {len(turns) - left} of {len(turns)} turns are written. Nothing is posted until all are in."
    return f"Round {found['round']}: Agora is posting the turns."


def _spent(found: dict) -> list[tuple[str, float, int]]:
    return [(s["name"], s["spent_money"], s["spent_tokens"]) for s in found["seats"]]


@router.post("/councils/{council_id}/{action}")
async def council_action(request: Request, council_id: int, action: str):
    """Every change to a council's setup and every step of its discussion."""
    found = _get(council_id)
    form = await request.form()
    get = lambda k, d="": (form.get(k) or d).strip()
    ids = lambda k: [int(x) for x in form.getlist(k)]
    view = "setup"
    try:
        if action == "seat":
            if not get("name"):
                raise ValueError("Give the seat a name.")
            project = store.get_project(found["project_id"])
            councils.add_seat(council_id, get("name"), get("role"), get("background"), get("why"),
                              get("votes", "yes") == "yes", get("model") or project["model"], get("effort") or project["effort"])
        elif action == "moderator":
            if found["moderator"]:
                raise ValueError("The council has a moderator already.")
            councils.add_moderator(council_id)
        elif action == "order":
            councils.move_seat(int(get("agent_id")), get("move") == "up")
        elif action == "moderator-after":
            councils.moderator_after(council_id, int(get("agent_id")))
        elif action == "file":
            councils.add_file(council_id, get("path"), ids("member") or None)
        elif action == "file-members":
            councils.set_file_members(int(get("file_id")), ids("member"))
        elif action == "link":
            councils.add_link(council_id, get("link"))
        elif action == "way":
            councils.set_way(council_id, get("way"), form.get("shared_prompt"), form.get("definition"))
        elif action == "generate":
            wrote = prompts.parse(await runner.call(found["project_id"], "rules", councils.about(found, idea=get("idea"))))
            if not wrote.get("shared_prompt"):
                raise ValueError("Agora could not write it this time. Try again.")
            councils.set_rules(council_id, str(wrote.get("definition") or ""), str(wrote["shared_prompt"]))
        elif action == "seat-prompt":
            seat = next((s for s in found["seats"] if str(s["id"]) == get("agent_id")), None)
            if not seat:
                raise ValueError("There is no such seat.")
            wrote = prompts.parse(await runner.call(found["project_id"], "seat", councils.about(found, seat, get("idea")),
                                                    seat["id"]))
            if not wrote.get("prompt"):
                raise ValueError("Agora could not write it this time. Try again.")
            councils.set_seat_prompt(seat["id"], str(wrote["prompt"]))
        elif action == "conversation":
            councils.start_conversation(council_id, get("name"), ids("member"))
            view = "discussion"
        elif action == "members":
            councils.set_members(int(get("conversation_id")), ids("member"))
            view = "discussion"
        elif action == "save-setup":
            councils.save_setup(council_id, get("name"))
        elif action == "use-setup":
            councils.use_setup(council_id, int(get("setup_id")))
        elif action == "start":
            if not found["members"]:
                raise ValueError("Add at least one seat first.")
            councils.start(council_id)
            runner.run_round(council_id)
            view = "discussion"
        elif action == "round":
            councils.new_round(council_id)
            runner.run_round(council_id)
            view = "discussion"
        elif action == "end":
            if found["state"] != "Running":
                raise ValueError("The discussion is not running.")
            await runner.end_now(council_id)
            view = "outcome"
        elif action == "say":
            store.set_setting(f"council-draft-{council_id}", None)
            councils.say(council_id, int(get("conversation_id")), get("text"),
                         int(get("as_agent")) if get("as_agent") else None, ids("to"))
            if found["state"] != "Setup":
                runner.run_round(council_id)        # the members it is for take part in the next round
            return RedirectResponse(f"/councils/{council_id}?view=discussion&conv={get('conversation_id')}", status_code=303)
        elif action == "answer":
            asked = councils.answer(int(get("question_id")), get("text") or get("own"), get("mark"), get("why"))
            left = councils.get(council_id)["questions"]
            if not left:
                runner.run_round(council_id)        # every question is answered: the askers write their turns
            runner.tell(found["project_id"])
            more = f"#ask-{asked['agent_id']}" if any(q["agent_id"] == asked["agent_id"] for q in left) else ""
            return RedirectResponse((get("back") or f"/councils/{council_id}?view=discussion") + more, status_code=303)
        elif action == "point-add":
            councils.add_point(council_id, get("text"))
            view = "outcome"
        elif action == "confirm":
            councils.confirm(council_id)
            view = "outcome"
        elif action in ("edit", "restore", "fork"):
            talk_id = int(get("talk_id"))
            {"edit": lambda: councils.edit_talk(talk_id, get("text")), "restore": lambda: councils.go_back_talk(talk_id),
             "fork": lambda: councils.fork_talk(talk_id, get("name"))}[action]()
            if action == "edit" and found["state"] == "Running":
                runner.run_round(council_id, restart=True)
            view = "discussion"
        elif action == "path":
            if int(get("path_id")) not in {p["id"] for p in councils.discussion_paths(council_id)}:
                raise ValueError("There is no such path.")
            councils.switch_path(council_id, int(get("path_id")))
            view = "discussion"
        elif action == "point":
            councils.decide(council_id, int(get("index")), get("decision"), get("text"))
            view = "outcome"
        elif action == "again":
            new_id = councils.call_again(council_id, get("members") == "same", get("outcome") == "yes")
            return _back(new_id, "setup", found["project_id"])
        else:
            raise HTTPException(404, "There is no such action.")
    except (ValueError, providers.ProviderError) as error:
        raise HTTPException(409, str(error))
    changes_setup = action in ("seat", "moderator", "order", "moderator-after", "file", "file-members", "link", "way", "generate", "seat-prompt", "conversation", "members",
                               "use-setup")
    if changes_setup and councils.get(council_id)["state"] == "Running":
        runner.run_round(council_id, restart=True)      # the round starts again
    return _back(council_id, view, found["project_id"])


@router.post("/council-requests/{request_id}")
async def approve_council(request_id: int, decision: str = Form("approve")):
    """An agent's request to call a council waits for the owner: approve or decline."""
    asked = store.get_request(request_id)
    if not asked or asked["state"] != "Waiting" or asked["kind"] != "call council":
        raise HTTPException(404, "There is no such request waiting.")
    asker = store.get_agent(asked["agent_id"])
    if decision == "decline":
        store.decline_request(request_id)
        return RedirectResponse(f"/agents/{asker['id']}", status_code=303)
    council_id = await runner.suggest_setup(asker["task_id"], asked["question"] or asked["job"], [])
    from .db import connect
    with connect() as con:
        con.execute("update requests set state = 'Approved', council_id = ? where id = ?", (council_id, request_id))
    return _back(council_id)


# ---------- the record of every question a member asked, kept for good

@router.get("/questions", response_class=HTMLResponse)
def question_record(request: Request):
    return page(request, "questions.html", questions=councils.question_record())


@router.get("/questions.json")
def question_export():
    from fastapi.responses import JSONResponse
    return JSONResponse(councils.question_record(), headers={"Content-Disposition": "attachment; filename=agora-questions.json"})


@router.post("/questions/{question_id}/mark")
async def mark_question(question_id: int, mark: str = Form(...), why: str = Form(""), back: str = Form("/questions")):
    try:
        councils.mark_question(question_id, mark, why)
    except ValueError as error:
        raise HTTPException(409, str(error))
    return RedirectResponse(back if back.startswith("/") else "/questions", status_code=303)
