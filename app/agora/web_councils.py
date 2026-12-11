"""Screens and actions for councils: setup, discussion and outcome (slices 8 and 9)."""

from fastapi import Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from . import councils, past, prompts, providers, runner, store
from fastapi import APIRouter

from .web import _frame, _framed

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
    context.update(council=found, view=view, conv=conv, talk=talk, ways=prompts.WAYS, setups=councils.setups(),
                   models=store.saved_models()[0], clip=past.clipboard(),
                   layout=_layout(found), spoke=_spent(found), paths=councils.discussion_paths(council_id),
                   full={s["id"]: councils.full_prompt(found, s) for s in found["members"]}, way_means=prompts.WAY_MEANS,
                   draft=store.setting(f"council-draft-{council_id}", None) or {}, names={x["id"]: x["name"] for x in found["seats"]})
    return _framed(request, "council.html", "_council_live.html", part, context)


def _layout(found: dict) -> dict:
    """Where each seat sits on the canvas: in a circle, the moderator in the middle."""
    import math
    seats = found["members"]
    out = {}
    for n, s in enumerate(seats):
        angle = 2 * math.pi * n / max(len(seats), 1) + math.pi
        out[s["id"]] = (round(300 + 210 * math.cos(angle)), round(190 + 100 * math.sin(angle)))
    if found["moderator"]:
        out[found["moderator"]["id"]] = (300, 190)
    return out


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
            runner.run_round(council_id)
            view = "discussion"
        elif action == "round":
            runner.run_round(council_id)
            view = "discussion"
        elif action == "end":
            await runner.end_discussion(council_id)
            view = "outcome"
        elif action == "say":
            store.set_setting(f"council-draft-{council_id}", None)
            said = councils.say(council_id, int(get("conversation_id")), get("text"),
                                int(get("as_agent")) if get("as_agent") else None)
            if said["next"]:
                runner.run_round(council_id, only=said["next"])
            return RedirectResponse(f"/councils/{council_id}?view=discussion&conv={get('conversation_id')}", status_code=303)
        elif action in ("edit", "restore", "fork"):
            talk_id = int(get("talk_id"))
            {"edit": lambda: councils.edit_talk(talk_id, get("text")), "restore": lambda: councils.go_back_talk(talk_id),
             "fork": lambda: councils.fork_talk(talk_id, get("name"))}[action]()
            if action == "edit" and found["state"] == "Running":
                runner.run_round(council_id, again=True)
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
    changes_setup = action in ("seat", "moderator", "file", "file-members", "link", "way", "generate", "seat-prompt", "conversation", "members",
                               "use-setup")
    if changes_setup and councils.get(council_id)["state"] == "Running":
        runner.run_round(council_id)      # the round starts again; one under way restarts itself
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
