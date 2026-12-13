"""A plan with an order, a council's task, and agents named by their job."""

from helpers import req, agora, confirmed  # noqa: F401


def _ordered(agora):
    """Step 2 with the ordered plan agreed: Survey and Pick the model start, Write-up comes after both."""
    from agora import store
    confirmed(agora)
    agora.post("/steps/1/finish"); agora.quiet()
    agora.post("/steps/1/next", data={"name": "Study [ordered]", "end": "One model is named"}); agora.quiet()
    plan = agora.get("/projects/1/steps/2/plan").text
    agora.post("/steps/2/plan/agree", data={"success": "The study names one model."}); agora.quiet()
    return plan, {t["name"]: t for t in store.project_tree(1)["steps"][1]["tasks"]}


@req("S-13")
def test_S13_the_plan_shows_each_task_and_subtask_with_its_end_its_order_and_who_works_on_it(agora):
    plan, tasks = _ordered(agora)
    for shown in ("<small>End: Five models are listed and scored.</small>", "Starts when you agree", "After: Survey, Pick the model",   # tasks
                  '<b class="who council">Council: Model review board</b>', "works on it directly",                          # a task with no subtasks
                  'List the models <b class="who ">Research scientist</b>', "<td>After: List the models. </td><td>Each is scored.</td>",   # subtasks
                  'Write the page <b class="who ">Technical writer</b>'):
        assert shown in plan, shown
    assert "Worker" not in plan
    assert [a["name"] for a in tasks["Survey"]["alone"]] == ["Research scientist"]                       # named by its job, as in a real team
    assert [c["name"] for c in tasks["Pick the model"]["councils"]] == ["Council: Model review board"]
    assert 'class="planlink"' in agora.get("/projects/1/steps/2/plan").text                              # who works on it opens it


@req("S-14")
def test_S14_agreeing_starts_only_what_comes_after_no_other(agora):
    from agora import herald, store, work
    plan, tasks = _ordered(agora)
    assert tasks["Survey"]["state"] == "Running" and tasks["Pick the model"]["state"] == "Running"
    later = work.task(tasks["Write-up"]["id"])
    assert later["state"] == "Not started" and not later["subtasks"] and not tasks["Write-up"]["alone"]   # a task that comes after others
    assert "Starts after Survey, Pick the model" in agora.get("/projects/1/steps/2").text
    first, second = work.task(tasks["Survey"]["id"])["subtasks"]
    assert first["state"] == "Saying back" and second["state"] == "Not started" and not second["agent_id"]   # a subtask that comes after another
    assert "Starts after List the models" in agora.get(f"/tasks/{tasks['Survey']['id']}").text
    agora.post(f"/subtasks/{first['id']}/start"); agora.quiet()
    agora.post(f"/subtasks/{first['id']}/accept"); agora.quiet()
    second = work.subtask(second["id"])
    scorer = store.get_agent(second["agent_id"])
    assert second["state"] == "Saying back" and scorer["name"] == "Research scientist 2"                  # it started once the first was accepted
    assert herald.of("subtask", second["id"])["state"] == "Approved"                                      # with a handover of its own
    assert store.messages(scorer["id"])[0]["text"].startswith(herald.MARK)
    agora.post(f"/subtasks/{second['id']}/start"); agora.quiet()
    agora.post(f"/subtasks/{second['id']}/accept")
    agora.post(f"/tasks/{tasks['Survey']['id']}/confirm"); agora.quiet()
    assert work.task(tasks["Write-up"]["id"])["state"] == "Not started"                                    # one of the two is not enough
    pick = work.task(tasks["Pick the model"]["id"])["subtasks"][0]                                         # worked on directly, by its council
    cid = tasks["Pick the model"]["councils"][0]["id"]
    assert pick["council_id"] == cid and not pick["agent_id"] and pick["state"] == "Working"
    agora.post(f"/councils/{cid}/start"); agora.quiet()
    agora.post(f"/councils/{cid}/end"); agora.quiet()
    agora.post(f"/councils/{cid}/confirm")
    pick = work.subtask(pick["id"])
    assert pick["state"] == "Finished" and pick["report"]["summary"].startswith("The council decided:")   # its result finishes it
    agora.post(f"/subtasks/{pick['id']}/accept")
    agora.post(f"/tasks/{tasks['Pick the model']['id']}/confirm"); agora.quiet()
    started = work.task(tasks["Write-up"]["id"])
    assert started["state"] == "Running" and [s["name"] for s in started["subtasks"]] == ["Write the page"]
    writer = store.get_agent(started["subtasks"][0]["agent_id"])
    assert writer["name"] == "Technical writer"
    made = herald.of("task", started["id"])
    assert made and made["state"] == "Approved" and len(made["files"]) >= 2                                # the Herald wrote its handover from them
    assert store.messages(writer["id"])[0]["text"].startswith(herald.MARK)


@req("S-14")
def test_S14_the_owner_asks_for_a_different_plan_with_thoughts_and_it_waits(agora):
    from agora import steps, store
    confirmed(agora)
    agora.post("/steps/1/finish"); agora.quiet()
    agora.post("/steps/1/next", data={"name": "Build it", "end": "It works"}); agora.quiet()
    page = agora.get("/projects/1/steps/2/plan").text
    assert 'action="/steps/2/plan/again"' in page and 'name="thoughts"' in page and ">Ask again</button>" in page
    agora.post("/steps/2/plan/again", data={"thoughts": "Fewer tasks, and start with the page"}); agora.quiet()
    planner = store.planner_of(2)
    asked = [m["text"] for m in store.messages(planner) if m["sender"] == "owner"]
    assert asked[-1] == "Propose a different plan. My thoughts:\nFewer tasks, and start with the page"
    step = store._level_row("step", 2)
    assert "Changed as asked" in steps.proposed_of(step)["success"][1] and not step["plan"]          # a new plan, and it waits
    assert not [t for t in store.get_step(1, 2)["tasks"] if t["kind"] == "work"]                     # nothing started
