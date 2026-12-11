"""Requirement tests: copy and paste, delete and restore, going back, forks, and Past."""

from helpers import a_council, agora, confirmed, location, planned, req, start  # noqa: F401


@req("F-13")
def test_F13_cards_that_list_items_have_plus_and_paste(agora):
    step = planned(agora)
    agora.post("/copy/task/3")
    page = agora.get("/projects/1/steps/2").text
    assert "Add a task" in page and 'action="/paste/step/' in page
    agora.post(f"/copy/agent/{step['tasks'][1]['agents'][0]['id']}")
    task = agora.get(f"/tasks/{step['tasks'][1]['id']}").text
    assert "Add a subtask" in task and "Call a council" in task and 'action="/paste/task/' in task


@req("F-14")
def test_F14_copy_works_on_every_kind_and_pastes_in_this_or_another_project(agora):
    from agora import past, store
    step = planned(agora)
    start(agora, idea="Other project")
    other_step = store.get_step(2, 1)["id"]
    council = a_council(agora, step["tasks"][1]["id"])
    for kind, item in (("project", 1), ("step", step["id"]), ("task", step["tasks"][1]["id"]), ("council", council),
                       ("agent", step["tasks"][1]["agents"][0]["id"])):
        agora.post(f"/copy/{kind}/{item}")
        assert past.clipboard() == {"kind": kind, "id": item}
    agora.post(f"/copy/task/{step['tasks'][1]['id']}")
    r = agora.post(f"/paste/step/{other_step}", data={"as": "setup"}, follow_redirects=False)
    assert r.status_code == 303 and store.get_step(2, 1)["tasks"][-1]["name"] == "Build the first version"
    agora.post("/copy/file/1", data={"path": "README.md"})
    agora.post("/paste/project/2", data={"as": "stood"})
    assert store.inside(2, "README-2.md").exists()


@req("F-15", "N-15")
def test_F15_N15_delete_warns_and_the_item_stays_restorable_in_deleted(agora):
    from agora import past, store
    step = planned(agora)
    page = agora.get("/projects/1/steps/2").text
    assert "Everything inside it goes too." in page and "It moves to Deleted, where you can restore it." in page
    task = step["tasks"][1]["id"]
    agora.post(f"/delete/task/{task}", data={"confirm": "yes"})
    found = past.deleted(1)[0]
    assert found["kind"] == "task" and found["place"] == "Step 2"
    agora.post(f"/trash/{found['id']}/restore", data={"how": "override"})
    assert store._level_row("task", task)["name"] == "Build the first version"


@req("F-16")
def test_F16_restore_asks_which_point_warns_and_offers_fork(agora):
    from agora import past, store
    step = planned(agora)
    page = agora.get(f"/restore/step/{step['id']}").text
    assert "Which point do you go back to?" in page and "Start of step 2" in page
    assert "The work done after this point moves to Deleted." in page and "Fork a new path instead" in page
    for task in [t for t in step["tasks"] if t["kind"] == "work"][:1]:
        from agora import work
        for sub in work.task(task["id"])["subtasks"]:
            agora.post(f"/subtasks/{sub['id']}/start")
        agora.quiet()
        for sub in work.task(task["id"])["subtasks"]:
            agora.post(f"/subtasks/{sub['id']}/accept")
        agora.post(f"/tasks/{task['id']}/confirm")
    assert "End of task Build the first version" in agora.get(f"/restore/step/{step['id']}").text
    point = past.points(step["id"])[0]["id"]
    agora.post(f"/snapshots/{point}/go-back", data={"confirm": "yes"})
    assert [t["name"] for t in store.get_step(1, 2)["tasks"]] == ["Make the plan"]


@req("F-17")
def test_F17_fork_asks_a_name_and_leaves_the_original_untouched(agora):
    from agora import store
    confirmed(agora)
    assert "Name of the new path" in agora.get("/projects/1/fork").text
    before = len(store.messages(1))
    new = int(location(agora.post("/projects/1/fork", data={"name": "Try B"}, follow_redirects=False)).split("/")[2])
    agora.post(f"/delete/step/{store.get_step(new, 1)['id']}", data={"confirm": "yes"})
    assert len(store.messages(1)) == before and store.get_step(1, 1)


@req("F-18")
def test_F18_paste_as_it_stood_or_setup_only_and_pasted_agents_say_back(agora):
    from agora import store
    step = planned(agora)
    page = agora.get("/projects/1/steps/2").text
    agora.post(f"/copy/task/{step['tasks'][1]['id']}")
    page = agora.get("/projects/1/steps/2").text
    assert "As it stood" in page and "Its setup only" in page
    agora.post(f"/paste/step/{step['id']}", data={"as": "setup"})
    agora.quiet()
    pasted = store.get_step(1, 2)["tasks"][-1]
    agent = store.get_agent(pasted["agents"][0]["id"])
    first = store.messages(agent["id"])
    assert first[0]["text"].startswith("You were pasted") and agent["state"] == "Asks you"
    agora.post(f"/paste/step/{step['id']}", data={"as": "stood"})
    agora.quiet()
    kept = store.get_step(1, 2)["tasks"][-1]["agents"][0]["id"]
    assert len(store.messages(kept)) > 3


@req("F-19")
def test_F19_a_cancelled_window_changes_nothing(agora):
    from agora import store
    start(agora)
    page = agora.get("/projects/1").text
    assert 'formmethod="dialog" formnovalidate>Cancel</button>' in page
    assert agora.post("/delete/project/1").status_code == 400 and store.get_project(1)


@req("F-20", "F-21", "F-22")
def test_F20_F21_F22_past_has_history_and_deleted_with_counts_and_details(agora):
    from agora import past
    step = planned(agora)
    agora.post(f"/delete/task/{step['tasks'][1]['id']}", data={"confirm": "yes"})
    page = agora.get("/past/project/1").text
    assert f"History</h2><p><b>{len(past.history(1))}</b> finished" in page and "Deleted</h2><p><b>1</b> items" in page
    assert "Step, ended 20" in page and 'href="/projects/1/steps/1"' in page
    assert "Task, ended" in page
    deleted = agora.get("/past/project/1?show=deleted").text
    assert "Task, deleted 20" in deleted and "was in Step 2" in deleted and "Restoring it also restores: 2 agents" in deleted
    assert past.history(1)[0]["url"] in agora.get("/past/project/1").text


@req("F-23")
def test_F23_restoring_puts_it_back_with_what_it_depends_on_or_as_a_fork(agora):
    from agora import past, store
    step = planned(agora)
    task = step["tasks"][1]["id"]
    agora.post(f"/delete/task/{task}", data={"confirm": "yes"})
    agora.post(f"/delete/step/{step['id']}", data={"confirm": "yes"})
    task_trash = next(d for d in past.deleted(1) if d["kind"] == "task")
    page = agora.get("/past/project/1?show=deleted").text
    assert "Restore where it was" in page and "Restore as a new path" in page
    agora.post(f"/trash/{task_trash['id']}/restore", data={"how": "override"})
    assert store._level_row("step", step["id"]) and store._level_row("task", task)          # the step came back first
    agora.post(f"/delete/task/{task}", data={"confirm": "yes"})
    again = next(d for d in past.deleted(1) if d["kind"] == "task")
    r = agora.post(f"/trash/{again['id']}/restore", data={"how": "fork"}, follow_redirects=False)
    fork = int(location(r).split("/")[2])
    assert store.get_project(fork)["path_of"] == 1 and not store._level_row("task", task)
    assert "Build the first version" in [t["name"] for t in store.get_step(fork, 2)["tasks"]]


@req("F-24", "N-20")
def test_F24_remove_for_good_warns_and_needs_confirming(agora):
    from agora import past
    start(agora)
    agora.post("/delete/project/1", data={"confirm": "yes"})
    item = past.deleted(kind="project")[0]["id"]
    page = agora.get("/deleted").text
    assert "Its conversations and its folder are removed too." in page and "This cannot be undone." in page
    assert agora.post(f"/trash/{item}/remove").status_code == 400 and past.deleted(kind="project")
    agora.post(f"/trash/{item}/remove", data={"confirm": "yes"})
    assert past.deleted(kind="project") == []


@req("N-02")
def test_N02_an_owners_edit_is_a_new_version_and_the_original_stays(agora):
    from agora import store
    from agora.db import connect
    start(agora)
    first = store.messages(1)[0]
    agora.post(f"/messages/{first['id']}/edit", data={"text": "A booking page, edited"})
    agora.quiet()
    now = store.messages(1)[0]
    assert now["text"] == "A booking page, edited" and now["edited_from"] == first["id"]
    with connect() as con:
        assert con.execute("select text from messages where id = ?", (first["id"],)).fetchone()[0] == first["text"]


def test_a_folder_in_use_or_read_only_never_leaves_a_half_deleted_project(agora, monkeypatch):
    """Windows keeps git's object files read-only and will not move a folder in use.
    A delete that cannot move the folder changes nothing; Restore mends a half-moved folder."""
    import os
    import stat
    from pathlib import Path
    from agora import past, store
    start(agora)
    folder = Path(store.get_project(1)["folder"])
    obj = next(p for p in (folder / ".git" / "objects").rglob("*") if p.is_file())
    os.chmod(obj, stat.S_IREAD)

    def no_rename(*a):
        raise OSError("in use")

    monkeypatch.setattr(os, "replace", no_rename)
    real = past.remove_tree
    calls = []

    def stuck_once(path):
        calls.append(path)
        if len(calls) == 1:
            raise PermissionError(13, "Access is denied", str(obj))
        real(path)

    monkeypatch.setattr(past, "remove_tree", stuck_once)
    r = agora.post("/delete/project/1", data={"confirm": "yes"})
    assert r.status_code == 409 and "nothing was deleted" in r.text
    assert store.get_project(1) and (folder / "README.md").exists() and past.deleted(kind="project") == []
    monkeypatch.setattr(past, "remove_tree", real)
    agora.post("/delete/project/1", data={"confirm": "yes"})                 # read-only files go too
    assert store.get_project(1) is None and not folder.exists()
    folder.mkdir(parents=True)                                               # a folder left half-moved,
    (folder / "leftover.txt").write_text("x")                                # with a read-only file in it
    os.chmod(folder / "leftover.txt", stat.S_IREAD)
    agora.post(f"/trash/{past.deleted(kind='project')[0]['id']}/restore")
    assert (folder / "README.md").exists() and (folder / ".git").exists() and store.get_project(1)
    assert not (folder / "leftover.txt").exists() and past.deleted(kind="project") == []
