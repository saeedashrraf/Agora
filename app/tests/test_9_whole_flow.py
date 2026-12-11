from test_slice_zero import agora, start  # noqa: F401


def test_whole_flow(agora):
    from agora import store, work
    start(agora)
    agora.post("/agents/1/messages", data={"text": "Customers"}); agora.quiet()
    agora.post("/projects/1/steps/1/confirm")
    page = agora.get("/projects/1/steps/1").text
    assert "Mark finished" in page, page[-3000:]
    r = agora.post(f"/steps/1/finish", follow_redirects=False); assert r.status_code == 303, r.text
    agora.quiet()
    page = agora.get("/projects/1/steps/1").text
    assert "Add payments" in page and "Finish the project" in page
    r = agora.post("/steps/1/next", data={"name": "Build it", "end": "It works"}, follow_redirects=False)
    assert r.headers["location"] == "/projects/1/steps/2", r.text
    agora.quiet()
    page = agora.get("/projects/1/steps/2").text
    assert "The plan waits for you" in page, page[-2000:]
    plan = agora.get("/projects/1/steps/2/plan").text
    assert "Run the tests" in plan and "Build the first version" in plan
    r = agora.post("/steps/2/plan/agree", data={"success": "It works\nIt is fast", "check": ["0"]}, follow_redirects=False)
    assert r.status_code == 303, r.text
    agora.quiet()
    step = store.get_step(1, 2)
    names = [t["name"] for t in step["tasks"]]
    assert names == ["Make the plan", "Build the first version", "Write the guide", "Join the parts", "Check the whole"], names
    task = step["tasks"][1]
    t = work.task(task["id"])
    assert len(t["subtasks"]) == 2 and all(s["state"] == "Saying back" for s in t["subtasks"])
    assert agora.get(f"/tasks/{task['id']}").status_code == 200
    for tk in step["tasks"][1:3]:
        for s in work.task(tk["id"])["subtasks"]:
            a = store.get_agent(s["agent_id"])
            assert a["state"] == "Asks you", a
            assert "Start the work" in agora.get(f"/agents/{a['id']}").text
            assert agora.post(f"/subtasks/{s['id']}/start", follow_redirects=False).status_code == 303
    agora.quiet()
    t = work.task(task["id"])
    assert all(s["state"] == "Finished" for s in t["subtasks"]), [s["state"] for s in t["subtasks"]]
    folder = store.get_project(1)["folder"]
    from pathlib import Path
    assert list(Path(folder, "work").glob("*.md"))
    from agora import repo
    files = repo.files_of(1)
    made = [f for f in files if f["path"].startswith("work/")]
    assert made and made[0]["who"].startswith("Worker") and made[0]["source"], made
    agent_page = agora.get(f"/agents/{t['subtasks'][0]['agent_id']}").text
    assert "Wrote" in agent_page and "Ran" in agent_page and "What it made" in agent_page
    s0 = t["subtasks"][0]
    assert agora.post(f"/subtasks/{s0['id']}/check", follow_redirects=False).status_code == 303
    agora.quiet()
    assert work.subtask(s0["id"])["verdict"]["met"] is True
    agora.post(f"/subtasks/{s0['id']}/reject", data={"reason": "Add a test"}); agora.quiet()
    assert work.subtask(s0["id"])["state"] == "Finished"
    for tk in step["tasks"][1:3]:
        for s in work.task(tk["id"])["subtasks"]:
            assert agora.post(f"/subtasks/{s['id']}/accept", follow_redirects=False).status_code == 303
        assert "Confirm the task" in agora.get(f"/tasks/{tk['id']}").text
        agora.post(f"/tasks/{tk['id']}/confirm"); agora.quiet()
    join = work.kind_task(step["id"], "join")
    assert join["ways"], join
    page = agora.get(f"/tasks/{join['id']}").text
    assert "Suggested by" in page
    agora.post(f"/tasks/{join['id']}/way", data={"way": "One folder"}); agora.quiet()
    join = work.kind_task(step["id"], "join")
    assert join["subtasks"][0]["state"] == "Finished", join["subtasks"]
    agora.post(f"/subtasks/{join['subtasks'][0]['id']}/accept")
    agora.post(f"/tasks/{join['id']}/confirm"); agora.quiet()
    whole = work.kind_task(step["id"], "whole")
    assert work.whole_result(step["id"])["lines"][0]["result"] == "Met", whole
    page = agora.get(f"/tasks/{whole['id']}").text
    assert "Accept the whole" in page and "The agent that did the work" in page
    agora.post(f"/tasks/{whole['id']}/whole/accept"); agora.quiet()
    page = agora.get("/projects/1/steps/2").text
    assert "Mark finished" in page
    agora.post("/steps/2/finish"); agora.quiet()
    assert Path(folder, "docs/step-2-result.md").exists()
    # councils
    r = agora.post("/councils/call", data={"task_id": task["id"], "question": "Which day to launch?", "files": "docs/understanding.md"}, follow_redirects=False)
    cid = int(r.headers["location"].split("/")[2].split("?")[0])
    page = agora.get(f"/councils/{cid}").text
    assert "Builder" in page and "Open discussion" in page and "Speaking order" in page
    agora.post(f"/councils/{cid}/start"); agora.quiet()
    page = agora.get(f"/councils/{cid}?view=discussion").text
    assert "written without seeing each other" in page and "Vote cast here" in page, page[-3000:]
    assert "No member has anything more to add" in page          # it ran until no member had more to add, and waits
    agora.post(f"/councils/{cid}/say", data={"conversation_id": "1", "text": "What about Mondays?"}); agora.quiet()
    agora.post(f"/councils/{cid}/round"); agora.quiet()
    agora.post(f"/councils/{cid}/end")
    page = agora.get(f"/councils/{cid}?view=outcome").text
    assert "Start small" in page
    agora.post(f"/councils/{cid}/point", data={"index": "0", "decision": "accept"})
    agora.post(f"/councils/{cid}/confirm")
    assert "Confirmed" in agora.get(f"/councils/{cid}?view=outcome").text
    r = agora.post(f"/councils/{cid}/again", data={"members": "same", "outcome": "yes"}, follow_redirects=False)
    assert r.status_code == 303
    for url in ["/visuals/council/%d" % cid, "/visuals/task/%d" % task["id"], "/visuals/project/1", "/visuals/agent/1",
                "/past/project/1", "/past/project/1?show=deleted", "/projects/1/repo", "/files/project/1", "/settings",
                "/import", "/deleted", "/questions", "/projects/1", "/", "/restore/step/2", "/projects/1/fork",
                "/projects/1/open/README.md"]:
        rr = agora.get(url)
        assert rr.status_code == 200, (url, rr.text[-2000:])
