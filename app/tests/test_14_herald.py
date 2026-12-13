"""The Herald: one agent for each project that hands earlier results on, and the
two files every finished item leaves for it to name."""

from pathlib import Path

from helpers import req, agora, confirmed, worked, work_tasks, a_council  # noqa: F401


def _second_step(agora, name="Build it"):
    """Step 1 finished and step 2 started, with handovers left for the owner to approve."""
    from agora import herald
    herald.AUTO = False
    confirmed(agora)
    agora.post("/steps/1/finish")
    agora.quiet()
    agora.post("/steps/1/next", data={"name": name, "end": "It works"})
    agora.quiet()
    return herald.of("step", 2)


@req("H-01")
def test_H01_every_project_has_one_herald_with_one_memory_and_one_session(agora):
    from agora import providers, sessions, store
    first = _second_step(agora)
    herald_id = store.herald_of(1)
    made = store.get_agent(herald_id)
    assert made["mode"] == "herald" and made["name"] == "Herald" and store.herald_of(1) == herald_id     # made with the project, once
    assert herald_id not in [a["id"] for t in store.get_step(1, 1)["tasks"] for a in t["agents"]]        # it sits in the project, not in a task
    agora.post(f"/handovers/{first['id']}/again", data={"note": "Shorter"})
    agora.quiet()
    assert len(sessions.of(herald_id)) == 1                                   # one session
    asked = [m["text"] for m in providers.StandIn.held_last if m["sender"] == "owner"]
    assert len(asked) == 2 and "The person says: Shorter" in asked[1]        # the second handover continued the first's memory
    page = agora.get(f"/agents/{herald_id}").text
    for shown in (">Handovers</a>", ">Full prompt</a>", 'aria-label="Handovers"', "Build it", "<summary>Thinking</summary>", "Project agent"):
        assert shown in page, shown
    assert "You are the Herald of a project" in agora.get(f"/agents/{herald_id}?view=prompt").text
    assert f'href="/agents/{herald_id}"' in agora.get("/projects/1").text    # its row in the tree


@req("H-02")
def test_H02_the_herald_writes_a_handover_onto_the_item_and_the_item_waits_for_approval(agora):
    from agora import herald, store
    made = _second_step(agora)
    assert made["state"] == "Draft" and made["brief"] and made["files"] == ["docs/step-1-result.md"]      # result files only
    planner = store.get_agent(store.planner_of(2))
    assert planner["state"] == "Waits" and len(store.messages(planner["id"])) == 1                        # the step has not started
    step = agora.get("/projects/1/steps/2").text
    assert 'class="slab card handover ask"' in step and ">Approve</button>" in step                       # the card on the item
    agora.post(f"/handovers/{made['id']}/approve", data={"brief": "Customers come first.", "files": "docs/step-1-result.md"})
    agora.quiet()
    assert herald.of("step", 2)["state"] == "Approved" and herald.of("step", 2)["brief"] == "Customers come first."
    assert len(store.messages(planner["id"])) == 2                                                        # now it started


@req("H-02")
def test_H02_the_herald_may_ask_which_earlier_work_to_use(agora):
    from agora import herald, store
    made = _second_step(agora, name="Payments [ask]")
    assert made["state"] == "Asks you" and made["options"] == ["Step 1: Understanding"]
    herald_id = store.herald_of(1)
    page = agora.get(f"/agents/{herald_id}?h={made['id']}").text
    assert "It asks:" in page and 'name="chosen"' in page and ">Write</button>" in page
    agora.post(f"/handovers/{made['id']}/answer", data={"chosen": ["Step 1: Understanding"]})
    agora.quiet()
    made = herald.of("step", 2)
    assert made["state"] == "Draft" and made["chosen"] == ["Step 1: Understanding"]


@req("H-03")
def test_H03_whoever_takes_the_item_gets_its_approved_handover_at_the_top_unchanged(agora):
    from agora import councils, herald, store
    made = _second_step(agora)
    agora.post(f"/handovers/{made['id']}/approve", data={"brief": "Customers come first.", "files": "docs/step-1-result.md"})
    agora.quiet()
    top = herald.MARK + "\nCustomers come first.\n\nFiles, open them if you need more:\n- docs/step-1-result.md" + herald.END
    planner = store.messages(store.planner_of(2))[0]["text"]
    assert planner.startswith(top) and herald.below(planner).startswith("The project, as understood:")    # the Planner
    agora.post("/steps/2/plan/agree", data={"success": "It works", "check": ["0"]})
    agora.quiet()
    step = store.get_step(1, 2)
    workers = [a for t in step["tasks"] if t["kind"] == "work" for a in t["agents"]]
    assert workers and all(store.messages(a["id"])[0]["text"].startswith(top) for a in workers)           # a subtask gets its step's
    council = councils.get(a_council(agora, task_id=work_tasks(step)[0]["id"], files=""))
    assert "docs/step-2/handover.md" in [f["path"] for f in council["files"]]                             # a council's members read it
    folder = store.get_project(1)["folder"]
    assert "Customers come first." in Path(folder, "docs/step-2/handover.md").read_text(encoding="utf-8")


@req("N-03")
def test_N03_each_finished_item_leaves_its_result_and_its_discussion(agora):
    from agora import records, store, work
    step = worked(agora)
    folder = Path(store.get_project(1)["folder"])
    assert (folder / "docs/step-1-result.md").exists() and (folder / "docs/step-1-discussion.md").exists()    # a finished step
    task = work_tasks(step)[0]
    sub = task["subtasks"][0]
    agora.post(f"/subtasks/{sub['id']}/accept")
    for path in records.subtask_paths(work.subtask(sub["id"])):                                            # an accepted subtask
        assert (folder / path).exists(), path
    result = (folder / records.subtask_paths(work.subtask(sub["id"]))[0]).read_text(encoding="utf-8")
    assert "## Report" in result and "Wrote work/" in result and "- Met: " in result
    for other in task["subtasks"][1:]:
        agora.post(f"/subtasks/{other['id']}/accept")
    agora.post(f"/tasks/{task['id']}/confirm")
    agora.quiet()
    for path in records.task_paths(task["id"]):                                                            # a confirmed task
        assert (folder / path).exists(), path
    cid = a_council(agora, task_id=task["id"])
    agora.post(f"/councils/{cid}/start"); agora.quiet()
    agora.post(f"/councils/{cid}/end"); agora.quiet()
    agora.post(f"/councils/{cid}/confirm")
    from agora import councils
    paths = records.council_paths(councils.get(cid))
    assert all((folder / p).exists() for p in paths)                                                       # a council's confirmed result
    assert "Builder" in (folder / paths[1]).read_text(encoding="utf-8")                                    # its members' own words
    assert paths[0] in [r["path"] for r in records.results(1)]                                             # what the Herald can name
