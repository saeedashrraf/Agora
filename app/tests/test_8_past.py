"""Requirement tests: copy and paste, delete and restore, going back, forks, and Past."""

from pathlib import Path

from helpers import a_council, agora, confirmed, location, planned, req, start  # noqa: F401


@req("F-13")
def test_F13_cards_that_list_items_have_plus_and_paste(agora):
    step = planned(agora)
    agora.post("/copy/task/3")
    page = agora.get("/projects/1/steps/2").text
    assert "Add task" in page and 'action="/paste/step/' in page
    agora.post(f"/copy/agent/{step['tasks'][1]['agents'][0]['id']}")
    task = agora.get(f"/tasks/{step['tasks'][1]['id']}").text
    assert "Add subtask" in task and "Call a council" in task and 'action="/paste/task/' in task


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
    assert "<h2>Restore points</h2>" in page and "Pick the point to go back to." in page and "Start of step 2" in page
    assert "The work done after this point moves to Deleted." in page and "Fork instead" in page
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
    assert "Path name" in agora.get("/projects/1/fork").text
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
    assert "As it stood" in page and "Setup only" in page
    agora.post(f"/paste/step/{step['id']}", data={"as": "setup"})
    agora.quiet()
    pasted = store.get_step(1, 2)["tasks"][-1]
    agent = store.get_agent(pasted["agents"][0]["id"])
    first = store.messages(agent["id"])
    from agora import herald
    assert herald.below(first[0]["text"]).startswith("You were pasted") and agent["state"] == "Asks you"     # below its step's handover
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
    assert ">Restore</button>" in page and ">New path</button>" in page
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


@req("N-15")
def test_N15_a_deleted_items_id_is_never_given_to_something_newer(agora):
    from agora import councils, past, store
    start(agora, idea="First idea")
    start(agora, idea="Second idea")
    agora.post("/delete/project/2", data={"confirm": "yes"})
    start(agora, idea="Third idea")
    assert [p["id"] for p in store.list_projects()] == [3, 1] or sorted(p["id"] for p in store.list_projects()) == [1, 3]
    agora.post(f"/trash/{past.deleted(kind='project')[0]['id']}/restore")
    names = {p["id"]: p["idea"] for p in (store.get_project(i) for i in (1, 2, 3))}
    assert names == {1: "First idea", 2: "Second idea", 3: "Third idea"}          # the newer project was not overwritten
    task = store.get_step(1, 1)["tasks"][1]["id"]
    first = a_council(agora, task, "Open on Sundays? [ask Builder]")
    agora.post(f"/councils/{first}/start")
    agora.quiet()
    assert councils.get(first)["questions"]
    agora.post(f"/delete/council/{first}", data={"confirm": "yes"})
    second = a_council(agora, task, "Which colour?")
    assert second != first and not councils.get(second)["questions"]              # no question of the deleted council shows here


@req("N-15")
def test_N15_an_older_data_file_is_built_again_once_and_keeps_every_row(tmp_path, monkeypatch):
    import json, sqlite3
    monkeypatch.setenv("AGORA_HOME", str(tmp_path))
    from agora import config, db
    file = str(config.database_file())
    old = sqlite3.connect(file)
    old.executescript(db.SCHEMA.replace(" autoincrement", ""))                   # as Agora made it before
    old.execute("insert into projects (id, name, idea, model, limit_amount, limit_unit, folder, owner, effort)"
                " values (1, 'Kept', 'An idea', 'm', 20, 'money', 'f', 'You', 'low')")
    old.execute("insert into steps (id, project_id, number, name) values (4, 1, 1, 'Understanding')")
    old.execute("insert into tasks (id, step_id, position, name) values (7, 4, 1, 'Say the idea back')")
    old.execute("insert into agents (id, task_id, name, role, model) values (2, 7, 'Listener', 'Listens', 'm')")
    gone = {"projects": [{"id": 5, "name": "Deleted one"}], "agents": [{"id": 11}], "hide": [3, 4]}
    old.execute("insert into trash (kind, item_id, label, place, data) values ('project', 5, 'Deleted one', 'All projects', ?)",
                (json.dumps(gone),))
    old.execute("insert into calls (agent_id, conversation_id, message_id) values (15, 9, 40)")
    old.commit()
    seen = {"projects": "id, name, idea, effort, folder", "steps": "id, project_id, number, name", "tasks": "id, step_id, name",
            "agents": "id, task_id, name, role", "trash": "id, kind, item_id, data", "calls": "id, agent_id, message_id"}
    before = {t: old.execute(f"select {cols} from {t}").fetchall() for t, cols in seen.items()}
    old.close()
    db.setup()
    db.setup()                                                                   # a second start changes nothing
    now = sqlite3.connect(file)
    assert before == {t: now.execute(f"select {cols} from {t}").fetchall() for t, cols in seen.items()}
    assert "paused_reason" in {r[1] for r in now.execute("pragma table_info(projects)")}      # columns added later are kept
    made = {r[0] for r in now.execute("select name from sqlite_master where type = 'table' and lower(sql) like '%autoincrement%'")}
    assert set(db.KEPT_IDS) <= made and not now.execute("pragma foreign_key_check").fetchall()
    assert Path(file + ".before-ids").exists()                                    # a copy was made first
    with db.connect() as con:
        new_project = con.execute("insert into projects (name, idea, model, limit_amount, limit_unit, folder, owner)"
                                  " values ('New', 'i', 'm', 1, 'money', 'f', 'You')").lastrowid
        new_agent = con.execute("insert into agents (task_id, name, role, model) values (7, 'Scout', 'Looks', 'm')").lastrowid
        new_message = con.execute("insert into messages (agent_id, sender, text) values (2, 'owner', 'Hello')").lastrowid
    assert new_project == 6 and new_agent == 16 and new_message == 41            # above every id in Deleted or in a kept record


@req("N-15")
def test_N15_restoring_onto_an_id_already_taken_overwrites_nothing(agora):
    """What a data file from before ids were kept apart can still hold."""
    from agora import past, store
    from agora.db import connect
    step = planned(agora)
    task = step["tasks"][1]["id"]
    agora.post(f"/delete/task/{task}", data={"confirm": "yes"})
    with connect() as con:                                                       # as before: a newer task got the deleted one's id
        con.execute("insert into tasks (id, step_id, position, name) values (?, ?, 9, 'Newer task')", (task, step["id"]))
    trash = next(d for d in past.deleted(1) if d["kind"] == "task")
    r = agora.post(f"/trash/{trash['id']}/restore", data={"how": "override"})
    assert r.status_code == 409 and "Use New path instead." in r.text
    assert store._level_row("task", task)["name"] == "Newer task" and past.deleted(1)
    start(agora, idea="Second idea")
    folder = store.get_project(2)["folder"]
    agora.post("/delete/project/2", data={"confirm": "yes"})
    with connect() as con:
        con.execute("insert into projects (id, name, idea, model, limit_amount, limit_unit, folder, owner)"
                    " values (2, 'Newer project', 'Newer idea', 'claude-opus-5-5', 5, 'money', ?, 'You')", (folder,))
    r = agora.post(f"/trash/{past.deleted(kind='project')[0]['id']}/restore", follow_redirects=False)
    back = int(location(r).split("/")[2])
    assert back != 2 and store.get_project(2)["name"] == "Newer project"         # the newer one is untouched
    assert store.get_project(back)["idea"] == "Second idea" and store.get_step(back, 1)["tasks"]
    assert Path(store.get_project(back)["folder"]).is_dir() and not past.deleted(kind="project")


@req("F-23", "N-15")
def test_F23_restore_asks_to_replace_what_was_made_in_its_place_since_or_to_fork(agora):
    from agora import past, store
    step = planned(agora)
    task = step["tasks"][1]["id"]                                              # Build the first version
    before = [t["id"] for t in store.get_step(1, 2)["tasks"]]
    agora.post(f"/delete/task/{task}", data={"confirm": "yes"})
    agora.post(f"/steps/{step['id']}/tasks", data={"name": "Build it again", "goal": "It works"})
    agora.post(f"/steps/{step['id']}/tasks", data={"name": "Write a note", "goal": ""})
    new = [t["id"] for t in store.get_step(1, 2)["tasks"] if t["id"] not in before]
    trash = next(d for d in past.deleted(1) if d["kind"] == "task")
    assert [t["name"] for t in past.in_its_place(trash["id"])] == ["Build it again", "Write a note"]
    page = agora.get("/past/project/1?show=deleted").text
    window = page.split(f'id="rs-{trash["id"]}"')[1].split("</dialog>")[0]
    assert "It goes back to where it was" in window and "Made in its place since, and moved to Deleted:" in window
    assert "<li>Build it again</li>" in window and "<li>Write a note</li>" in window and ">Replace</button>" in window
    assert "A new path of the project holds what you restore." in window and ">New path</button>" in window and ">Cancel</button>" in window
    r = agora.post(f"/trash/{trash['id']}/restore", data={"how": "override"}, follow_redirects=False)
    assert location(r) == f"/tasks/{task}" and store._level_row("task", task)["name"] == "Build the first version"
    assert not store._level_row("task", new[0]) and not store._level_row("task", new[1])          # they moved to Deleted,
    gone = {d["label"]: d for d in past.deleted(1) if d["kind"] == "task"}
    assert set(gone) == {"Build it again", "Write a note"}                                        # where they can be restored
    assert [t["name"] for t in past.in_its_place(gone["Build it again"]["id"])] == ["Build the first version"]
    agora.post(f"/trash/{gone['Build it again']['id']}/restore", data={"how": "override"})         # it replaces what replaced it
    assert store._level_row("task", new[0]) and not store._level_row("task", task)
    assert "Build the first version" in [d["label"] for d in past.deleted(1)]


@req("F-23")
def test_F23_a_restored_file_and_a_restored_worker_take_their_place_back(agora):
    from agora import past, store, work
    from agora.db import connect
    step = planned(agora)
    task = work.task(step["tasks"][1]["id"])
    sub = task["subtasks"][0]
    worker = sub["agent_id"]
    agora.post(f"/delete/agent/{worker}", data={"confirm": "yes"})
    agora.post(f"/subtasks/{sub['id']}/change", data={"new_agent": "Helper"})
    agora.quiet()
    helper = work.subtask(sub["id"])["agent_id"]
    trash = next(d for d in past.deleted(1) if d["kind"] == "agent")
    assert helper != worker and [t["name"] for t in past.in_its_place(trash["id"])] == ["Helper"]
    agora.post(f"/trash/{trash['id']}/restore", data={"how": "override"})
    assert work.subtask(sub["id"])["agent_id"] == worker and not store.get_agent(helper)          # the subtask is its own again
    assert "Helper" in [d["label"] for d in past.deleted(1)]
    agora.post("/projects/1/new-file", data={"path": "notes/a.md"})
    agora.post("/projects/1/open/notes/a.md", data={"text": "the first words"})
    agora.post("/projects/1/delete-file", data={"path": "notes/a.md", "confirm": "yes"})
    agora.post("/projects/1/new-file", data={"path": "notes/a.md"})
    agora.post("/projects/1/open/notes/a.md", data={"text": "newer words"})
    old = next(d for d in past.deleted(1) if d["kind"] == "file" and d["label"] == "notes/a.md")
    assert [t["name"] for t in past.in_its_place(old["id"])] == ["notes/a.md"]
    agora.post(f"/trash/{old['id']}/restore", data={"how": "override"})
    assert store.inside(1, "notes/a.md").read_text(encoding="utf-8") == "the first words"
    newer = next(d for d in past.deleted(1) if d["kind"] == "file" and d["label"] == "notes/a.md")
    assert (past._trash_dir(newer["id"]) / "a.md").read_text(encoding="utf-8") == "newer words"     # kept in Deleted
    agora.post(f"/delete/task/{step['tasks'][2]['id']}", data={"confirm": "yes"})                  # one deleted before Agora kept track
    entry = next(d for d in past.deleted(1) if d["kind"] == "task")
    with connect() as con:
        import json
        data = json.loads(con.execute("select data from trash where id = ?", (entry["id"],)).fetchone()[0])
        data.pop("since")
        con.execute("update trash set data = ? where id = ?", (json.dumps(data), entry["id"]))
    agora.post(f"/steps/{step['id']}/tasks", data={"name": "Made after", "goal": ""})
    assert past.in_its_place(entry["id"]) == []
    window = agora.get("/past/project/1?show=deleted").text.split(f'id="rs-{entry["id"]}"')[1].split("</dialog>")[0]
    assert "before Agora kept track of what was made after" in window and ">Restore</button>" in window
