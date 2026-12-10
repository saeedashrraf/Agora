"""Requirement tests: the frame every screen in a project shares - the tree,
the top bar, row menus, and settings on each level."""

from helpers import a_council, agora, confirmed, planned, req, start  # noqa: F401


@req("F-01")
def test_F01_the_tree_shows_all_projects_the_project_and_its_steps(agora):
    planned(agora)
    tree = agora.get("/projects/1?part=tree").text
    assert "All projects" in tree and "A booking page" in tree
    assert "1 Understanding" in tree and "2 Build it" in tree


@req("F-02")
def test_F02_an_open_step_shows_its_tasks_councils_and_their_agents(agora):
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    tree = agora.get("/projects/1/steps/2?part=tree").text
    assert "Build the first version" in tree and "Worker 1" in tree
    assert f'href="/councils/{council}"' in tree and "Builder" in tree
    assert "Build the first version" not in agora.get("/projects/1/steps/1?part=tree").text


@req("F-03")
def test_F03_each_item_has_its_icon_state_and_waiting_count_summed_up(agora):
    start(agora)
    tree = agora.get("/projects/1/steps/1?part=tree").text
    assert "#i-project" in tree and "#i-step" in tree and "#i-task" in tree and "#i-agent" in tree
    assert tree.count('title="1 wait on you"') >= 4               # agent, task, step and project


@req("F-04", "N-12")
def test_F04_N12_a_provider_error_marks_only_that_agent_in_red(agora, monkeypatch):
    from agora import providers, store
    confirmed(agora)
    agora.post("/projects/1/understanding/agents", data={})  # refused: Understanding is confirmed
    start(agora, idea="Second project")

    class Broken:
        async def complete(self, *a, **k):
            raise providers.ProviderError("The model is down.")

    monkeypatch.setattr(providers, "get", lambda *a: Broken())
    agora.post("/agents/2/messages", data={"text": "go"})
    agora.quiet()
    assert store.get_agent(2)["state"] == "Failed" and store.get_agent(1)["state"] != "Failed"
    assert 'class="fail" title="Failed"' in agora.get("/projects/2/steps/1?part=tree").text


@req("F-05")
def test_F05_choosing_an_item_in_the_tree_opens_its_screen(agora):
    step = planned(agora)
    tree = agora.get("/projects/1/steps/2?part=tree").text
    task_id = step["tasks"][1]["id"]
    for url in ("/projects/1", "/projects/1/steps/2", f"/tasks/{task_id}", "/agents/2"):
        assert f'href="{url}"' in tree
        assert agora.get(url).status_code == 200


@req("F-07")
def test_F07_the_bar_has_up_the_path_and_spend_against_the_limit(agora):
    start(agora)
    bar = agora.get("/agents/1?part=bar").text
    assert 'aria-label="One level up"' in bar and "All projects" in bar and "Step 1" in bar and "Listener" in bar
    assert "of $20" in agora.get("/projects/1?part=bar").text


@req("F-08")
def test_F08_the_bar_offers_pause_stop_delete_and_resume_once_paused(agora):
    start(agora)
    bar = agora.get("/projects/1/steps/1?part=bar").text
    assert "Pause step" in bar and "Stop step" in bar and "/delete/step/" in bar
    agora.post("/run/step/1/pause")
    assert "Resume step" in agora.get("/projects/1/steps/1?part=bar").text


@req("F-09")
def test_F09_pausing_a_level_acts_on_everything_inside_it(agora):
    from agora import store
    step = planned(agora)
    agora.post(f"/run/step/{step['id']}/pause")
    assert {store.get_agent(a["id"])["run"] for t in store.get_step(1, 2)["tasks"] for a in t["agents"]} == {"Paused"}


@req("F-10")
def test_F10_three_dots_lead_to_the_levels_other_views(agora):
    step = planned(agora)
    project = agora.get("/projects/1?part=bar").text
    assert "/projects/1/repo" in project and "/visuals/project/1" in project and "/past/project/1" in project \
        and "/settings/project/1" in project
    task = agora.get(f"/tasks/{step['tasks'][1]['id']}?part=bar").text
    assert "/files/task/" in task and "/visuals/task/" in task and "/past/task/" in task and "/settings/task/" in task
    agent = agora.get("/agents/2?part=bar").text
    assert "/visuals/agent/2" in agent and "/past/agent/2" in agent
    assert "/settings/agent" not in agent and "/files/agent" not in agent


@req("F-11")
def test_F11_rows_of_steps_tasks_councils_subtasks_have_run_copy_delete(agora):
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    project = agora.get("/projects/1").text
    assert "/copy/step/2" in project and "/delete/step/2" in project and "/run/step/2/pause" in project
    page = agora.get("/projects/1/steps/2").text
    t = step["tasks"][1]["id"]
    assert f"/copy/task/{t}" in page and f"/delete/task/{t}" in page and f"/run/task/{t}/pause" in page
    assert f"/copy/council/{council}" in page and f"/delete/council/{council}" in page
    task = agora.get(f"/tasks/{t}").text
    assert "/delete/subtask/" in task and "/copy/agent/" in task and "/run/agent/" in task


@req("F-27")
def test_F27_each_level_has_a_limit_and_a_starting_model_the_lower_wins(agora):
    from agora import store
    step = planned(agora)
    task = step["tasks"][1]
    council = a_council(agora, task["id"])
    for level, level_id in (("step", step["id"]), ("task", task["id"]), ("council", council)):
        page = agora.get(f"/settings/{level}/{level_id}").text
        assert 'name="limit_amount"' in page and 'name="model"' in page and 'name="effort"' in page
    agora.post(f"/settings/step/{step['id']}", data={"limit_amount": "", "limit_unit": "money",
                                                    "model": "claude-old-1", "effort": ""})
    assert store.starting_model(task["id"])[0] == "claude-old-1"
    agora.post(f"/settings/task/{task['id']}", data={"limit_amount": "", "limit_unit": "money",
                                                    "model": "claude-opus-5-5", "effort": "high"})
    assert store.starting_model(task["id"]) == ("claude-opus-5-5", "high")
    agora.post(f"/settings/council/{council}", data={"limit_amount": "100", "limit_unit": "tokens",
                                                    "model": "", "effort": ""})
    member = store.get_agent(store.agents_in("council", council)[0])
    assert ("council", council) in store.chain(member["id"])


@req("F-28")
def test_F28_effort_offers_only_the_chosen_models_levels(agora):
    agora.post("/models/refresh")
    box = agora.get("/settings/fields", params={"model": "claude-opus-5-5"}).text
    assert "xhigh" in box and "max" in box
    assert "<option" not in agora.get("/settings/fields", params={"model": "claude-old-1"}).text.replace(
        '<option value="">', "")
