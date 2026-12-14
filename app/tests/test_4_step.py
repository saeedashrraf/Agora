"""Requirement tests: a step - Understanding, the plan, finishing a step and the next one."""

import json
from pathlib import Path

from helpers import (a_council, accepted, agora, confirmed, joined, location, planned, req, start,  # noqa: F401
                     step_two, work_tasks)


@req("S-01")
def test_S01_the_first_step_is_understanding_with_the_same_cards(agora):
    planned(agora)
    one, two = agora.get("/projects/1/steps/1").text, agora.get("/projects/1/steps/2").text
    assert "<h1>Understanding</h1>" in one
    for card in ("Plan</h2>", "Tasks <span", "Councils <span", "Files <span", "More</h2>"):
        assert card in one and card in two


@req("S-02")
def test_S02_two_fixed_tasks_and_an_added_task_is_marked(agora):
    from agora import store
    start(agora)
    assert [t["name"] for t in store.get_step(1, 1)["tasks"]] == ["Read the material", "Say the idea back"]
    agora.post("/steps/1/tasks", data={"name": "Ask a lawyer", "goal": "A yes or no"})
    assert "Added by you" in agora.get("/projects/1/steps/1").text
    assert store.get_step(1, 1)["tasks"][2]["added_by"] == "You"


@req("S-04")
def test_S04_replies_bring_new_say_backs_without_a_limit(agora):
    from agora import store
    start(agora)
    for n in range(4):
        agora.post("/agents/1/messages", data={"text": f"Correction {n}"})
        agora.quiet()
    assert sum(m["sender"] == "agent" for m in store.messages(1)) == 5
    assert "Correction 3" in store.latest_say_back(1).understood


@req("S-07")
def test_S07_confirming_does_not_finish_the_step_and_tasks_can_be_added(agora):
    from agora import store
    confirmed(agora)
    assert store.get_step(1, 1)["state"] == "Confirmed"
    assert location(agora.post("/steps/1/tasks", data={"name": "More", "goal": ""}, follow_redirects=False)).startswith("/tasks/")


@req("S-08", "S-09")
def test_S08_S09_tasks_and_councils_cards_with_state_and_waiting_each_opens(agora):
    step = planned(agora)
    task = step["tasks"][1]
    council = a_council(agora, task["id"])
    page = agora.get("/projects/1/steps/2").text
    assert "Build the first version" in page and 'title="2 wait on you"' in page and "Running" in page
    assert f'href="/councils/{council}"' in page and "Setup" in page
    assert agora.get(f"/tasks/{task['id']}").status_code == 200 and agora.get(f"/councils/{council}").status_code == 200


@req("S-10")
def test_S10_the_plus_on_tasks_adds_a_task(agora):
    from agora import store
    planned(agora)
    assert "Add task" in agora.get("/projects/1/steps/2").text
    agora.post(f"/steps/{store.get_step(1, 2)['id']}/tasks", data={"name": "Extra", "goal": "Done when done"})
    assert store.get_step(1, 2)["tasks"][-1]["name"] == "Extra"


@req("S-12", "S-13")
def test_S12_S13_plan_card_counts_tasks_and_the_plan_lists_ends_and_counts(agora):
    step = planned(agora)
    assert "2 tasks, agreed." in agora.get("/projects/1/steps/2").text
    plan = agora.get("/projects/1/steps/2/plan").text
    assert "<small>End: It runs and its tests pass.</small>" in plan
    task = step["tasks"][1]
    assert f'href="/tasks/{task["id"]}"' in plan and "2 agents, 0 councils" in plan
    page = agora.get(f"/tasks/{task['id']}").text
    assert "Write the page" in page and "Store the bookings" in page and "0 of 2 requirements met" in page
    making = agora.get(f"/tasks/{step['tasks'][0]['id']}").text            # Make the plan leads to the plan too
    assert "2 tasks, agreed." in making and 'href="/projects/1/steps/2/plan"' in making


@req("S-14", "N-05")
def test_S14_N05_nothing_starts_before_the_plan_is_agreed_and_a_change_waits(agora):
    from agora import store
    step = step_two(agora)
    assert [t["name"] for t in step["tasks"]] == ["Make the plan"]          # no worker yet
    assert "The plan waits for you" in agora.get("/projects/1/steps/2").text
    agora.post(f"/steps/{step['id']}/plan/agree", data={"success": "It works", "check": ["0"]})
    agora.quiet()
    planner = store.planner_of(step["id"])
    from agora import runner, steps
    store.add_message(planner, "owner", "Add a task for testing", kind="reply")
    agora.portal.call(lambda: runner.start_turn(planner))
    agora.quiet()
    assert "A change to the plan waits for you" in agora.get("/projects/1/steps/2").text
    assert len(store.get_step(1, 2)["tasks"]) == 5                          # unchanged until agreed
    agora.post(f"/steps/{step['id']}/plan/agree", data={"success": "It works", "check": []})
    assert steps.proposed_of(store._level_row("step", step["id"])) is None


@req("S-15")
def test_S15_success_is_stated_the_owner_edits_it_and_an_agents_waits(agora):
    from agora import store
    step = step_two(agora)
    plan = agora.get("/projects/1/steps/2/plan").text
    assert "The first version works end to end." in plan and "wait for you to agree" in plan
    assert json.loads(store._level_row("step", step["id"])["success"] or "[]") == []
    agora.post(f"/steps/{step['id']}/plan/agree", data={"success": "My own line\nAnother", "check": []})
    assert json.loads(store._level_row("step", step["id"])["success"]) == ["My own line", "Another"]


@req("S-16")
def test_S16_recommended_checks_are_chosen_and_only_chosen_ones_run(agora):
    from agora import store, work
    step = joined(agora, checks=("1",))
    plan = json.loads(store._level_row("step", step["id"])["plan"])
    assert [c["chosen"] for c in plan["checks"]] == [False, True]
    whole = work.kind_task(step["id"], "whole")
    first = store.messages(whole["subtasks"][0]["agent_id"])[0]["text"]
    assert "Open it on a phone" in first and "Run the tests" not in first


@req("S-17")
def test_S17_join_and_check_the_whole_only_when_there_are_parts(agora):
    from agora import steps, store
    step = planned(agora)
    assert [t["kind"] for t in step["tasks"]][-2:] == ["join", "whole"]
    start(agora, idea="Small one")
    with __import__("agora.db", fromlist=["connect"]).connect() as con:
        sid = con.execute("insert into steps (project_id, number, name) values (2, 2, 'One task')").lastrowid
        con.execute("update steps set proposed = ? where id = ?",
                    (json.dumps({"success": ["x"], "tasks": [{"name": "Only", "end": "e", "subtasks": []}], "checks": []}), sid))
    steps.agree_plan(sid, ["x"], [])
    assert [t["kind"] for t in store.get_step(2, 2)["tasks"]] == ["work"]


@req("S-18")
def test_S18_when_every_task_is_done_agora_asks_mark_finished_or_not_yet(agora):
    confirmed(agora)
    page = agora.get("/projects/1/steps/1").text
    assert "Every task in this step is done" in page and "Mark finished" in page and "Not yet" in page
    agora.post("/steps/1/not-yet")
    assert "Mark finished" not in agora.get("/projects/1/steps/1").text


@req("S-19")
def test_S19_a_step_cannot_finish_while_a_task_is_open(agora):
    planned(agora)
    r = agora.post("/steps/2/finish")
    assert r.status_code == 409 and "while a task is open" in r.text


@req("S-20", "N-03")
def test_S20_N03_finishing_closes_the_step_and_writes_its_two_files(agora):
    from agora import store
    confirmed(agora)
    agora.post("/steps/1/finish")
    agora.quiet()
    folder = Path(store.get_project(1)["folder"])
    assert (folder / "docs/step-1-result.md").exists() and (folder / "docs/step-1-discussion.md").exists()
    assert store.get_step(1, 1)["state"] == "Finished"
    assert "Customers" in (folder / "docs/step-1-discussion.md").read_text()
    assert agora.post("/agents/1/messages", data={"text": "late"}).status_code == 409


@req("S-21")
def test_S21_at_least_two_options_each_with_a_reason_and_an_end_and_finish_project(agora):
    confirmed(agora)
    agora.post("/steps/1/finish")
    agora.quiet()
    page = agora.get("/projects/1/steps/1").text
    assert page.count("Start this step") >= 2 and "People asked to pay" in page and "<small>End: " in page
    assert "Finish the project" in page


@req("S-22", "S-23")
def test_S22_S23_start_an_option_changed_or_not_send_to_a_council_or_finish(agora):
    from agora import store
    confirmed(agora)
    agora.post("/steps/1/finish")
    agora.quiet()
    assert "Change it first" in agora.get("/projects/1/steps/1").text
    r = agora.post("/steps/1/next", data={"name": "Payments, changed", "end": "Paid"}, follow_redirects=False)
    assert location(r) == "/projects/1/steps/2" and store.get_step(1, 2)["name"] == "Payments, changed"
    r = agora.post("/steps/1/options/council", follow_redirects=False)
    assert location(r).startswith("/councils/")
    again = agora.post("/steps/1/options/council", follow_redirects=False)              # a second click makes no second council
    assert location(again) == location(r) and [t["name"] for t in store.get_step(1, 1)["tasks"]].count("Choose the next step") == 1
    agora.post("/projects/1/complete")
    assert store.get_project(1)["state"] == "Completed" and "Completed" in agora.get("/").text
