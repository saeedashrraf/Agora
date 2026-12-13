"""Requirement tests: a task, its subtasks, checks and proof, joining and checking the whole."""

from helpers import (a_council, accepted, agora, joined, planned, req, work_tasks, worked)  # noqa: F401


@req("T-01", "T-02")
def test_T01_T02_subtasks_card_lists_name_worker_state_waiting_and_opens_the_worker(agora):
    step = planned(agora)
    task = work_tasks(step)[0]
    page = agora.get(f"/tasks/{task['id']}").text
    sub = task["subtasks"][0]
    assert "Write the page" in page and f'href="/agents/{sub["agent_id"]}"' in page
    assert "Saying back" in page and 'title="1 waits on you"' in page


@req("T-03")
def test_T03_a_subtask_opens_out_to_success_checks_and_ticked_requirements(agora):
    step = worked(agora)
    task = work_tasks(step)[0]
    page = agora.get(f"/tasks/{task['id']}").text
    assert "Success:</b> The page shows the bookings." in page
    assert "Success checks" in page and "Open the page" in page
    assert '<li class="met"><span aria-hidden="true">✓</span> Lists the bookings' in page


@req("T-04")
def test_T04_progress_is_subtasks_and_ticked_requirements(agora):
    from agora import work
    step = worked(agora)
    task = work_tasks(step)[0]
    agora.post(f"/subtasks/{task['subtasks'][0]['id']}/accept")
    assert work.task(task["id"])["progress"] == {"accepted": 1, "subtasks": 2, "met": 3, "requirements": 3}
    assert "<b>1 of 2</b> subtasks accepted, <b>3 of 3</b> requirements met" in agora.get(f"/tasks/{task['id']}").text


@req("T-05")
def test_T05_change_lists_takers_new_agent_new_council_and_the_taker_says_it_back(agora):
    from agora import store, work
    step = planned(agora)
    task = work_tasks(step)[0]
    sub = task["subtasks"][0]
    page = agora.get(f"/tasks/{task['id']}").text
    assert "Who takes over Write the page?" in page and "Worker 2" in page and "New agent" in page and "New council" in page
    agora.post(f"/subtasks/{sub['id']}/change", data={"new_agent": "Fresh"})
    agora.quiet()
    taken = work.subtask(sub["id"])
    fresh = store.get_agent(taken["agent_id"])
    assert fresh["name"] == "Fresh" and taken["state"] == "Saying back" and fresh["state"] == "Asks you"
    assert "You take over this subtask" in store.messages(fresh["id"])[0]["text"]
    council = a_council(agora, task["id"])
    agora.post(f"/subtasks/{sub['id']}/change", data={"council_id": str(council)})
    assert work.subtask(sub["id"])["council_id"] == council


@req("T-06")
def test_T06_plus_adds_a_subtask_and_paste_pastes_a_copied_one(agora):
    from agora import work
    step = planned(agora)
    task = work_tasks(step)[0]
    agora.post(f"/tasks/{task['id']}/subtasks", data={"name": "Add a logo", "success": "It shows",
                                                      "requirements": "Square\nSmall"})
    agora.quiet()
    assert work.task(task["id"])["subtasks"][-1]["requirements"] == [{"text": "Square", "met": False},
                                                                     {"text": "Small", "met": False}]
    agora.post(f"/copy/agent/{task['subtasks'][0]['agent_id']}")
    assert f'action="/paste/task/{task["id"]}"' in agora.get(f"/tasks/{task['id']}").text


@req("T-07")
def test_T07_a_finished_subtask_shows_its_evidence(agora):
    step = worked(agora)
    page = agora.get(f"/tasks/{work_tasks(step)[0]['id']}").text
    assert "Evidence" in page and "Checked against success: The file is there." in page and "Ran or looked at: ls work" in page


@req("T-08")
def test_T08_an_unchecked_finished_subtask_offers_a_second_agents_check(agora):
    from agora import store, work
    step = worked(agora)
    task = work_tasks(step)[0]
    sub = task["subtasks"][0]
    assert ">Second check</button>" in agora.get(f"/tasks/{task['id']}").text
    before = len(store.agents_in("task", task["id"]))
    agora.post(f"/subtasks/{sub['id']}/check")
    agora.quiet()
    assert len(store.agents_in("task", task["id"])) == before + 1
    checker = store.get_agent(work.subtask(sub["id"])["checker_id"])                       # a short name; the role says what it checks
    assert checker["name"] == "Checker 1" and checker["role"] == f"Checks {sub['name']} and changes nothing"
    assert work.subtask(sub["id"])["verdict"]["met"] is True
    assert '<p class="grp">Second check</p>' in agora.get(f"/tasks/{task['id']}").text


@req("T-09")
def test_T09_accept_or_reject_with_a_reason_that_goes_back_to_the_worker(agora):
    from agora import store, work
    step = worked(agora)
    first, second = work_tasks(step)[0]["subtasks"]
    assert agora.post(f"/subtasks/{first['id']}/reject", data={"reason": " "}).status_code == 409
    agora.post(f"/subtasks/{first['id']}/reject", data={"reason": "Show the dates too"})
    assert any(m["text"] == "Sent back: Show the dates too" for m in store.messages(first["agent_id"]))
    agora.quiet()
    assert work.subtask(first["id"])["state"] == "Finished"            # reported again
    agora.post(f"/subtasks/{second['id']}/accept")
    assert work.subtask(second["id"])["state"] == "Accepted"


@req("T-10")
def test_T10_when_every_subtask_is_accepted_agora_asks_to_confirm_the_task(agora):
    from agora import work
    step = worked(agora)
    task = work_tasks(step)[0]
    assert agora.post(f"/tasks/{task['id']}/confirm").status_code == 409
    for sub in task["subtasks"]:
        agora.post(f"/subtasks/{sub['id']}/accept")
    assert "Every subtask is accepted" in agora.get(f"/tasks/{task['id']}").text
    agora.post(f"/tasks/{task['id']}/confirm")
    assert work.task(task["id"])["state"] == "Done"


@req("T-11", "T-12")
def test_T11_T12_ways_with_who_suggested_agreed_first_and_only_accepted_parts_joined(agora):
    from agora import store, work
    step = accepted(agora)
    join = work.kind_task(step["id"], "join")
    page = agora.get(f"/tasks/{join['id']}").text
    assert page.count("Suggested by Worker") == 3 and "Agree this way" in page
    assert page.count("Accepted</span>") == 3 and join["subtasks"] == []        # nothing joined yet
    agora.post(f"/tasks/{join['id']}/way", data={"way": "My own way, changed"})
    agora.quiet()
    join = work.kind_task(step["id"], "join")
    first = store.messages(join["subtasks"][0]["agent_id"])[0]["text"]
    assert "My own way, changed" in first and "Write the page" in first and "Write the guide" in first


@req("T-13", "T-14", "T-15")
def test_T13_T14_T15_check_the_whole_lines_disagreement_accept_or_send_back(agora):
    from agora import store, work
    step = joined(agora)
    whole = work.kind_task(step["id"], "whole")
    page = agora.get(f"/tasks/{whole['id']}").text
    assert "It works" in page and "It is quick" in page and page.count(">Met</span>") == 2
    assert "Looked at the files." in page
    assert "The checking agent:</b> The guide is short." in page and "The agent that did the work:</b> The guide covers" in page
    agora.post(f"/tasks/{whole['id']}/whole/back", data={"reason": "Add the dates"})
    join = work.kind_task(step["id"], "join")
    assert join["state"] == "Running"
    assert any(m["text"] == "Sent back: Add the dates" for m in store.messages(join["subtasks"][0]["agent_id"]))
    agora.quiet()
    agora.post(f"/subtasks/{join['subtasks'][0]['id']}/accept")
    agora.post(f"/tasks/{join['id']}/confirm")
    agora.quiet()
    agora.post(f"/tasks/{whole['id']}/whole/accept")
    assert work.kind_task(step["id"], "whole")["state"] == "Done"


@req("T-16")
def test_T16_the_task_map_shows_before_this_subtasks_met_and_who_opens_them(agora):
    step = worked(agora)
    task = work_tasks(step)[1]
    page = agora.get(f"/visuals/task/{task['id']}").text
    assert "<h2>Task map</h2>" in page and "Build the first version" in page and "Write the guide" in page
    assert "1 of 1 met" in page and f'href="/agents/{task["subtasks"][0]["agent_id"]}"' in page
