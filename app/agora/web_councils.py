"""Screens and actions for councils: setup, discussion and outcome (slices 8 and 9)."""

from pathlib import Path

from fastapi import Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from . import councils, past, prompts, providers, runner, store, ways
from fastapi import APIRouter

from .web import _frame, _framed, page

router = APIRouter()


def _get(council_id: int) -> dict:
    found = councils.get(council_id)
    if not found:
        raise HTTPException(404, "There is no such council.")
    return found


def _draft(council_id: int, conv: int) -> dict:
    """A message waiting in the send box after a Restore: shown only in its own conversation."""
    draft = store.setting(f"council-draft-{council_id}", None) or {}
    return draft if not conv or draft.get("conversation") in (None, conv) else {}


SUBS = {"way": ("way", "table", "own-way", "save-way", "generate", "use-proposed", "drop-proposed"),
        "files": ("file", "file-remove", "file-members", "link"), "shared": ("shared", "shared-write", "shared-drop"),
        "saved": ("save-setup", "use-setup", "setup-write", "setup-use", "setup-drop")}


def _back(council_id: int, view: str = "setup", project_id: int | None = None, action: str = ""):
    """Back to the council, on the part of the setup the action belongs to."""
    runner.tell(project_id or store.project_of("council", council_id))
    part = next((key for key, actions in SUBS.items() if action in actions), "")
    return RedirectResponse(f"/councils/{council_id}?view={view}" + (f"&sub={part}" if part and view == "setup" else ""), status_code=303)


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
async def council_view(request: Request, council_id: int, view: str = "setup", conv: int = 0, part: str = "", seat: int = 0, tab: str = "tell", sub: str = "members"):
    found = _get(council_id)
    if conv not in [c["id"] for c in found["conversations"]]:
        conv = 0                                        # a conversation that is gone, or another council's: all messages
    context = _frame(found["project_id"], "council", council_id, found["step_id"])
    talk = councils.talk(council_id, conv or None)
    members_of = {c["id"]: c["members"] for c in found["conversations"]}
    for t in talk:
        if t["sender"] == "owner":
            t["lonely"] = not [m for m in members_of.get(t["conversation_id"], []) if m != t["as_agent"]]
    sel = councils.conversation(found, conv)
    for c in found["conversations"]:                    # each conversation's own state, for the panel and the cards
        c["label"], c["look"] = _state(found, c)
        c["note"] = _phase(found, c)
    one = sel if sel and (conv or len(found["conversations"]) == 1) else None       # the conversation the panel is about
    from .web import shown
    here = councils.states_in(found, one) if one else {}
    seats = [s for s in found["seats"] if not one or s["id"] in one["members"] or (s["mode"] == "moderator" and not one.get("moderator_off"))]
    member_rows = [(s, *shown("agent", dict(s, state=here.get(s["id"], s["state"]))),
                    sum(1 for q in found["questions"] if q["agent_id"] == s["id"] and (not one or q["conversation_id"] == one["id"])))
                   for s in seats]
    seat_now = next((s for s in found["seats"] if s["id"] == seat), found["members"][0] if found["members"] else None)
    is_mod = bool(seat_now) and seat_now["mode"] == "moderator"
    usual = prompts.PROMPTS["moderator" if is_mod else "member"]
    for c in found["conversations"]:                    # the summarizer's last summary of the whole conversation
        c["summary"] = next((t["text"] for t in reversed(talk if not conv else councils.talk(council_id, c["id"]))
                             if t["conversation_id"] == c["id"] and t["whole"]), "") if (c["resting"] or c["ended"]) else ""
    tree = store.project_tree(found["project_id"]) if view == "setup" and sub == "shared" else None
    pconv = councils.conversation(found, conv, seat_now["id"]) if seat_now else None
    from . import context as full
    perms = lambda tools: full.permissions(tools)
    seat_tools = councils.tools_of(found, seat_now) if seat_now else ([], "usual")
    council_tools = councils.tools_of(found, {"tools": None})
    context.update(seat_perms=perms(seat_tools[0]), seat_perms_from=seat_tools[1],
                   council_perms=perms(council_tools[0]), council_perms_from=council_tools[1])
    context.update(costs=store.costs(council_id=council_id), sub=sub if view == 'setup' and sub in SUBS else 'members', one=one, member_rows=member_rows, phase=_phase(found, sel if conv else None), shown_convs=[c for c in found['conversations'] if not conv or c['id'] == conv], council=found, sel=sel, grid=_grid(found, sel) if sel else [], pconv=pconv, view=view, conv=conv, talk=talk, ways=prompts.WAYS, setups=councils.setups(),
                   models=store.saved_models()[0], clip=past.clipboard(),
                   spoke=_spent(found), paths=councils.discussion_paths(council_id), asks_by=[[q for q in found["questions"] if q["agent_id"] == s["id"]] for s in found["members"] if s["asks"]],
                   full={s["id"]: councils.full_prompt(found, s, councils.conversation(found, conv, s["id"])) if s["mode"] != "moderator" else
                         (s.get("prompt") or prompts.system("moderator")) + f"\n\nQuestion: {councils.question_of(found)}" for s in found["seats"]},
                   earlier=[(step, task) for step in tree["steps"] for task in step["tasks"]] if tree else [], library=ways.everything(), proposed=councils.proposed(council_id), setup_draft=councils.setup_draft(council_id) if sub == "saved" else None, file_paths=list(dict.fromkeys(f["path"] for f in found["files"])), row_line=ways.line,
                   who_words=ways.who_words, after=ways.after(found["table"]), parts=lambda c, st: [{"label": "Question", "text": f"Question: {councils.question_of(c)}", "long": False}] if st["mode"] == "moderator"
                   else councils.brief_parts(c, st, pconv),
                   tab=tab if tab in ("tell", "all", "model", "profile", "permissions") or (tab == "files" and not is_mod) else "tell", member_prompt=usual,
                   seat=seat_now,
                   round_note={t["round"]: ways.note(found["table"], t["round"]) for t in talk if t["round"]},
                   draft=_draft(council_id, conv), names={x["id"]: x["name"] for x in found["seats"]},
                   live={k: v for k, v in runner._live.items() if isinstance(k, tuple)},
                   ballot=councils.ballot(council_id, one["id"]) if one else [])
    return _framed(request, "council.html", "_council_live.html", part, context)


def _grid(found: dict, sel: dict) -> list[dict]:
    """The canvas: the selected conversation's members in its speaking order,
    then the other members by alphabet; each with its dots, files and state there."""
    from .web import shown
    states = councils.states_in(found, sel)
    order = councils.order_in(found, sel)
    rest = sorted([s for s in found["members"] if s["id"] not in sel["members"]], key=lambda s: s["name"].lower())
    inside = [s for s in order if s["mode"] != "moderator"]
    rows, n = [], 0
    before = {b["id"]: a["id"] for a, b in zip(order, order[1:])}        # who speaks just before whom
    away = [found["moderator"]] if found["moderator"] and sel.get("moderator_off") else []
    for s in order + rest + away:
        mod = s["mode"] == "moderator"
        here = s["id"] in sel["members"] or (mod and not away)
        n += 1 if here and not mod else 0
        state = dict(s, state=states.get(s["id"], s["state"])) if here else None
        rows.append({"seat": s, "here": here, "after": before.get(s["id"]) if mod else None, "moderator": mod, "number": "M" if mod and here else n if here and not mod else "",
                     "first": here and s["id"] == inside[0]["id"], "last": here and s["id"] == inside[-1]["id"],
                     "dots": {c["id"]: not c.get("moderator_off") if mod else s["id"] in c["members"] for c in found["conversations"]},
                     "files": "" if mod or not here else sum(1 for f in found["files"] if f["conversation_id"] == sel["id"] and s["id"] in f["members"]),
                     "state": shown("agent", state) if state and not mod else shown("agent", s) if mod and here else None})
    return rows


def _phase(found: dict, conv: dict | None = None) -> str:
    """One line on where the discussion stands: one conversation's, or each one's."""
    if found["state"] == "Setup":
        return "Not started."
    if found["state"] == "Ended":
        return "Ended. The result is confirmed." if found["confirmed"] else "Ended. The result waits for you to confirm it."
    if found["run"] != "Running":
        return found["run"] + "."
    if not conv:
        each = [(c["name"], _phase(found, c)) for c in found["conversations"]]
        return each[0][1] if len(each) == 1 else " ".join(f"{name}: {line}" for name, line in each)
    if conv["ended"]:
        return "Ended, with its own result."
    if conv["resting"]:
        return "No member has anything more to add. Go on, or end it."
    mine = councils.view(found, conv)
    if mine["questions"]:
        n = len(mine["questions"])
        return f"Agora waits for your answer to {n} question{'s' if n != 1 else ''}. The members write on once all are answered."
    turns = councils.turn_states(mine)
    left = sum(1 for t in turns if t["status"] == "none")
    if left:
        return f"Round {conv['round']}: {len(turns) - left} of {len(turns)} turns are written. Nothing is posted until all are in."
    return f"Round {conv['round']}: Agora is posting the turns."


def _state(found: dict, conv: dict) -> tuple[str, str]:
    """A conversation's state as a short label and its look."""
    if found["state"] == "Setup":
        return "Not started", "off"
    if conv["ended"]:
        return "Ended", "end"
    if found["run"] != "Running":
        return found["run"], "pause" if found["run"] == "Paused" else "stop"
    if conv["resting"]:
        return "Waits for you", "you"
    if any(q["conversation_id"] == conv["id"] for q in found["questions"]):
        return "Has a question", "you"
    return "Running", "go"


def _spent(found: dict) -> list[tuple[str, float, int]]:
    return [(s["name"], s["spent_money"], s["spent_tokens"]) for s in found["seats"]]


@router.post("/councils/{council_id}/{action}")
async def council_action(request: Request, council_id: int, action: str):
    """Every change to a council's setup and every step of its discussion."""
    found = _get(council_id)
    form = await request.form()
    get = lambda k, d="": (form.get(k) or d).strip()
    ids = lambda k: [int(x) for x in form.getlist(k)]
    view, go = "setup", ""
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
        elif action in ("order", "moderator-after", "dot", "reorder"):
            conv_id, agent_id = int(get("conversation_id")), int(get("agent_id", "0"))
            if conv_id not in [c["id"] for c in found["conversations"]]:
                raise ValueError("There is no such conversation.")
            if action == "reorder":
                councils.reorder(conv_id, [i for i in get("order").split(",") if i])
            elif action == "order":
                councils.move_seat(agent_id, get("move") == "up", conv_id)
            elif action == "moderator-after":
                councils.moderator_after(conv_id, agent_id)
            else:
                councils.toggle_member(conv_id, agent_id)
            if councils.get(council_id)["state"] == "Running":
                runner.run_round(council_id, restart=True)
            runner.tell(found["project_id"])
            return RedirectResponse(f"/councils/{council_id}?view=setup&conv={conv_id}#canvas", status_code=303)
        elif action == "file":
            sent = [(u.filename, await u.read()) for u in form.getlist("files") if getattr(u, "filename", "")]
            paths = store.add_material(found["project_id"], sent, [], "Add files for a council") + ([get("path")] if get("path") else [])
            if not paths:
                raise ValueError("Pick a file from your computer, or give a file's path in the project.")
            for path in paths:
                if not (store.inside(found["project_id"], path) or Path()).is_file():
                    raise ValueError(f"There is no file {path} in the project.")
                councils.add_file(council_id, path, ids("member") or None, int(get("conversation_id")) if get("conversation_id") else None)
        elif action == "file-remove":
            councils.remove_file(int(get("file_id")), int(get("member")) if get("member") else None)
        elif action == "file-members":
            councils.set_file_members(int(get("file_id")), ids("member"))
        elif action == "link":
            councils.add_link(council_id, get("link"))
        elif action == "way":
            councils.set_way(council_id, get("way"))
        elif action == "table":
            rows, i = [], 0
            while f"told-{i}" in form:
                if form.get(f"drop-{i}"):
                    i += 1
                    continue
                rows.append({"who": get(f"who-{i}", "all"), "told": get(f"told-{i}"), "sees": get(f"sees-{i}"),
                             "names": get(f"names-{i}", "shown") == "shown"})
                i += 1
            repeat = get("repeat", "yes")                # no, yes (the last round), or from:N (rounds N to the last)
            councils.set_table(council_id, {"rounds": rows, "repeat": repeat != "no", "result": get("result"),
                                            "from": repeat.split(":", 1)[1] if repeat.startswith("from:") else None},
                               get("name"), form.get("shared_prompt"))
        elif action == "own-way":
            councils.set_table(council_id, {"rounds": [{"told": "What do you think, and why?"}]}, "New way")
        elif action == "shared":
            councils.set_table(council_id, found["table"], shared_prompt=get("shared_prompt"))
            councils.set_shared_draft(council_id, None)
        elif action in ("seat-profile", "seat-write", "seat-tools"):
            seat = next((s for s in found["seats"] if str(s["id"]) == get("agent_id")), None)
            if not seat:
                raise ValueError("There is no such seat.")
            tab = "profile"
            if action == "seat-profile":                 # the owner's own words for its name, role and background
                if not get("name") or not get("role"):
                    raise ValueError("A member keeps a name and a role.")
                councils.set_profile(seat["id"], get("name"), get("role"), form.get("background") or " ")
            elif action == "seat-tools":                 # what this member can do; Reset leaves it to the council and the project
                councils.set_tools("member", seat["id"], None if get("reset") else form.getlist("perm"))
                councils.changed(council_id)
                tab = "permissions"
            else:                                        # Agora writes one field, or all four, from the owner's sentences
                asked = ["name", "role", "background", "instructions"] if get("field") in ("", "all") else [get("field")]
                if not set(asked) <= {"name", "role", "background", "instructions"}:
                    raise ValueError("Agora writes a name, a role, a background or instructions.")
                wrote = prompts.parse(await runner.call(found["project_id"], "persona",
                                                        councils.about_member(found, seat, asked, get("idea")), seat["id"]))
                wrote = {k: str(wrote[k]).strip() for k in asked if str(wrote.get(k) or "").strip()}
                if not wrote:
                    raise ValueError("Agora could not write it this time. Try again.")
                councils.set_profile(seat["id"], wrote.get("name"), wrote.get("role"), wrote.get("background"))
                if wrote.get("instructions"):
                    councils.set_seat_prompt(seat["id"], wrote["instructions"])
                tab = "tell" if asked == ["instructions"] else "profile"
            go = f"/councils/{council_id}?view=members&seat={seat['id']}&tab={tab}"
        elif action == "member-tools":                   # what every member of this council can do, unless its own says otherwise
            councils.set_tools("council", council_id, None if get("reset") else form.getlist("perm"))
            councils.changed(council_id)
            go = f"/councils/{council_id}?view=setup&sub=members#perms"
        elif action == "seat-own":
            if get("agent_id") not in [str(s["id"]) for s in found["seats"]]:
                raise ValueError("There is no such seat.")
            councils.set_seat_prompt(int(get("agent_id")), "" if get("prompt") in (prompts.PROMPTS["member"], prompts.PROMPTS["moderator"])
                                     else get("prompt"))
            go = f"/councils/{council_id}?view=members&seat={get('agent_id')}&tab=tell"
        elif action == "shared-write":                   # Agora writes a shared prompt; the owner edits it before saving
            tree = store.project_tree(found["project_id"])
            picked = [(step, task) for step in tree["steps"] for task in step["tasks"] if task["id"] in ids("task")]
            work = "\n\n".join(f"Step {step['number']} {step['name']}, task {task['name']}:\n{councils.task_output(task) or 'nothing written yet'}"
                               for step, task in picked)
            wrote = prompts.parse(await runner.call(found["project_id"], "shared", councils.about(found) +
                                                    f"\nThe person's ideas: {' '.join(get('idea').split())}" +
                                                    (f"\nEarlier work:\n{work}" if work else "")))
            if not wrote.get("shared_prompt"):
                raise ValueError("Agora could not write it this time. Try again.")
            councils.set_shared_draft(council_id, wrote["shared_prompt"])
        elif action == "shared-drop":
            councils.set_shared_draft(council_id, None)
        elif action == "save-way":
            ways.save(get("name"), found["table"])
        elif action == "generate":
            wrote = prompts.parse(await runner.call(found["project_id"], "rules", councils.about(found, idea=get("idea"))))
            if not wrote.get("rounds"):
                raise ValueError("Agora could not turn that into rounds this time. Try again.")
            councils.propose(council_id, wrote)
        elif action in ("use-proposed", "drop-proposed"):
            found_p = councils.proposed(council_id)
            if found_p and action == "use-proposed":
                councils.set_table(council_id, found_p, get("name"), found_p["shared_prompt"] or None)
            councils.propose(council_id, None)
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
            made = councils.start_conversation(council_id, get("name"), ids("member"))
            if get("from") == "canvas":
                if councils.get(council_id)["state"] == "Running":
                    runner.run_round(council_id, restart=True)
                runner.tell(found["project_id"])
                return RedirectResponse(f"/councils/{council_id}?view=setup&conv={made}#canvas", status_code=303)
            view = "discussion"
        elif action in ("conversation-rename", "conversation-delete"):
            conv_id = int(get("conversation_id"))
            if conv_id not in [c["id"] for c in found["conversations"]]:
                raise ValueError("There is no such conversation.")
            if action == "conversation-rename":
                councils.rename_conversation(conv_id, get("name"))
            else:
                runner._drop(council_id, conv_id)
                councils.delete_conversation(conv_id)
            runner.tell(found["project_id"])
            keep = f"&conv={conv_id}" if action == "conversation-rename" else ""
            return RedirectResponse(f"/councils/{council_id}?view=setup{keep}#canvas", status_code=303)
        elif action == "conversation-reset":
            conv_id = int(get("conversation_id"))
            if conv_id not in [c["id"] for c in found["conversations"]]:
                raise ValueError("There is no such conversation.")
            runner._drop(council_id, conv_id)            # a turn under way would land after the reset
            councils.reset_conversation(council_id, conv_id)
            runner.tell(found["project_id"])
            return RedirectResponse(f"/councils/{council_id}?view=discussion&conv={conv_id}", status_code=303)
        elif action == "members":
            councils.set_members(int(get("conversation_id")), ids("member"))
            view = "discussion"
        elif action == "save-setup":
            councils.save_setup(council_id, get("name"))
        elif action == "use-setup":
            councils.use_setup(council_id, int(get("setup_id")))
        elif action == "setup-write":                    # Agora writes a new setup; nothing changes until the owner uses it
            if not get("idea"):
                raise ValueError("Say what the council should be.")
            paths = form.getlist("file") + [p.strip() for p in get("path").splitlines() if p.strip()]
            for path in paths:
                if not (store.inside(found["project_id"], path) or Path()).is_file():
                    raise ValueError(f"There is no file {path} in the project.")
            keep = get("from") != "scratch"
            text = councils.setup_again_text(found, get("idea"), list(dict.fromkeys(paths)), keep, keep and bool(get("discussion")))
            wrote = prompts.parse(await runner.call(found["project_id"], "setup", text))
            if not wrote.get("seats"):
                raise ValueError("Agora could not write a setup this time. Try again.")
            councils.set_setup_draft(council_id, {"wrote": wrote, "keep": keep, "files": list(dict.fromkeys(paths)),
                                                  "idea": get("idea"), "discussion": bool(get("discussion"))})
        elif action == "setup-use":
            for c in found["conversations"]:
                runner._drop(council_id, c["id"])        # a turn under way would land in the new setup
            councils.use_setup_draft(council_id)
        elif action == "setup-drop":
            councils.set_setup_draft(council_id, None)
        elif action == "start":
            if not found["members"]:
                raise ValueError("Add at least one seat first.")
            if not any(c["members"] for c in found["conversations"]):
                raise ValueError("Add a conversation with its members first: no member hears another yet.")
            councils.start(council_id)
            runner.run_round(council_id)
            view = "discussion"
        elif action in ("round", "end"):                 # for one conversation, or for all when none is named
            conv_id = int(get("conversation_id") or 0) or None
            if conv_id and conv_id not in [c["id"] for c in found["conversations"]]:
                raise ValueError("There is no such conversation.")
            if action == "round":
                councils.new_round(council_id, conv_id)
                runner.run_round(council_id)
            elif found["state"] != "Running":
                raise ValueError("The discussion is not running.")
            else:
                await runner.end_now(council_id, conv_id)
            if action == "round" or councils.get(council_id)["state"] != "Ended":
                return RedirectResponse(f"/councils/{council_id}?view=discussion" + (f"&conv={conv_id}" if conv_id else ""), status_code=303)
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
            if not any(q["conversation_id"] == asked["conversation_id"] for q in left):
                runner.run_round(council_id)        # every question of that conversation is answered: its askers write their turns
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
            elif action == "restore":                    # the round under way stops: it waits for the message to be sent again
                runner._drop(council_id, councils._talk_row(talk_id)["conversation_id"])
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
    if get("back").startswith("/councils/"):
        view = None
    changes_setup = action in ("file-remove", "seat", "moderator", "file", "file-members", "link", "way", "table", "own-way", "shared", "seat-own", "seat-profile", "seat-write", "seat-tools", "member-tools", "use-proposed", "seat-prompt", "conversation", "members",        # a new conversation starts; the others go on
                               "use-setup", "setup-use")
    if changes_setup and councils.get(council_id)["state"] == "Running":
        runner.run_round(council_id, restart=True)      # the round starts again
    if go or view is None:
        runner.tell(found["project_id"])
        return RedirectResponse(go or get("back"), status_code=303)
    return _back(council_id, view, found["project_id"], action)


@router.post("/council-requests/{request_id}")
async def approve_council(request_id: int, decision: str = Form("approve")):
    """An agent's request to call a council waits for the owner: approve or decline."""
    asked = store.get_request(request_id)
    if not asked or asked["state"] != "Waiting" or asked["kind"] != "call council":
        raise HTTPException(404, "There is no such request waiting.")
    asker = store.get_agent(asked["agent_id"])
    if not asker:
        raise HTTPException(404, "The agent that asked is no longer there.")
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
    from .web import inside
    return RedirectResponse(inside(back, "/questions"), status_code=303)
