"""Requirement tests: a project's screen, its paths, its files and its repo."""

from pathlib import Path

from helpers import a_council, agora, confirmed, location, planned, req, start, worked  # noqa: F401


@req("PR-01", "PR-04", "PR-05")
def test_PR01_PR04_PR05_steps_card_in_order_only_started_steps_each_opens(agora):
    planned(agora)
    page = agora.get("/projects/1").text
    assert page.index("Understanding") < page.index("Build it")
    assert "Step 1, finished" in page and "Step 2, running" in page
    assert "Add payments" not in page.split("Steps")[1].split("</section>")[0]   # an option, not a step
    assert 'href="/projects/1/steps/2"' in page and agora.get("/projects/1/steps/2").status_code == 200


@req("PR-02", "PR-03")
def test_PR02_PR03_current_step_marked_with_agents_and_its_own_waiting_count(agora):
    start(agora)
    page = agora.get("/projects/1").text
    assert 'class="stp cur' in page and "1 agent" in page and "1 waits on you" in page
    assert "Total" not in page and 'class="count"' not in page.split("Steps")[1].split("</section>")[0]


@req("PR-06")
def test_PR06_the_path_menu_lists_and_switches_paths_apart_from_branches(agora):
    from agora import repo, store
    start(agora)
    fork = int(location(agora.post("/projects/1/fork", data={"name": "Try B"}, follow_redirects=False)).split("/")[2])
    bar = agora.get("/projects/1?part=bar").text
    assert "Original path" in bar and "Try B" in bar and f'href="/projects/{fork}"' in bar
    assert repo.state(1)["branch"] == repo.state(fork)["branch"]          # paths are not branches
    assert store.get_project(fork)["folder"] != store.get_project(1)["folder"]


@req("PR-07")
def test_PR07_each_step_has_a_row_menu_and_a_pasted_step_comes_next(agora):
    from agora import store
    planned(agora)
    agora.post("/copy/step/2")
    assert "Paste" in agora.get("/projects/1").text
    r = agora.post("/paste/project/1", data={"as": "setup"}, follow_redirects=False)
    assert location(r) == "/projects/1/steps/3"
    agora.quiet()
    assert store.get_step(1, 3)["name"] == "Build it"


@req("PR-08", "PR-09", "PR-11")
def test_PR08_PR09_PR11_repo_lists_files_toolbar_menu_branch_and_unpushed(agora):
    start(agora)
    page = agora.get("/projects/1/repo").text
    assert "README.md" in page and "Agora" in page                       # who changed it
    assert "Add files" in page and "New file" in page and "Download" in page
    for group in ("Branch", "Repo", "Roll back", "Switch", "New branch", "Push", "Force push", "Fork the repo",
                  "Soft reset", "Hard reset"):
        assert group in page
    assert "On branch <b>" in page and "not pushed" in page


@req("PR-10", "N-20")
def test_PR10_N20_force_push_and_hard_reset_warn_and_need_confirming(agora):
    from agora import store
    start(agora)
    agora.post("/projects/1/new-file", data={"path": "a.md"})
    page = agora.get("/projects/1/repo").text
    assert "The last commit and every change not committed are lost" in page and "Lost:" in page
    assert agora.post("/projects/1/repo/hard-reset").status_code == 400
    assert agora.post("/projects/1/repo/force-push").status_code == 400
    assert Path(store.get_project(1)["folder"], "a.md").exists()
    agora.post("/projects/1/repo/soft-reset")
    assert Path(store.get_project(1)["folder"], "a.md").exists()           # a soft reset keeps the change
    agora.post("/projects/1/new-file", data={"path": "b.md"})
    agora.post("/projects/1/repo/hard-reset", data={"confirm": "yes"})
    assert not Path(store.get_project(1)["folder"], "a.md").exists()


@req("PR-12", "S-03")
def test_PR12_S03_confirming_saves_the_understanding_and_its_discussion_in_the_repo(agora):
    from agora import repo
    confirmed(agora)
    tracked = repo.git(repo._folder(1), "ls-files")
    assert "docs/understanding.md" in tracked and "docs/understanding-discussion.md" in tracked


@req("PR-13", "N-04")
def test_PR13_N04_source_opens_the_discussion_a_file_came_from(agora):
    from agora import repo
    worked(agora)
    made = [f for f in repo.files_of(1) if f["path"].startswith("work/")]
    assert made and all(f["source"].startswith("/agents/") and "#m" in f["source"] for f in made)
    page = agora.get(f"/projects/1/open/{made[0]['path']}").text
    assert made[0]["source"] in page
    assert "Source" in agora.get("/projects/1/repo").text


@req("PR-14")
def test_PR14_open_shows_a_file_to_read_and_edit(agora):
    from agora import store
    start(agora)
    page = agora.get("/projects/1/open/README.md").text
    assert "A booking page" in page and 'name="text"' in page
    agora.post("/projects/1/open/README.md", data={"text": "# Changed"})
    assert store.inside(1, "README.md").read_text() == "# Changed"
    assert store.inside(1, "../../etc/passwd") is None and store.inside(1, ".git/config") is None


@req("PR-15")
def test_PR15_visuals_show_diagrams_made_while_understanding(agora):
    from agora import store
    start(agora)
    store.add_message(1, "agent", "Here is how I see it:\n```mermaid\nflowchart TD\n A --> B\n```")
    page = agora.get("/visuals/project/1").text
    assert "From Understanding" in page and "A --&gt; B" in page
    assert "Understanding, from Listener" in page
    agora.post("/agents/1/messages", data={"text": "Like this:\n\nflowchart LR\n  F[Field] --> P[Papers]\n\nand draw a diagram"})
    agora.quiet()
    page = agora.get("/visuals/project/1").text
    assert "Understanding, from you" in page and "F[Field] --&gt; P[Papers]" in page        # one the owner wrote, without fences
    assert "I[Your idea] --&gt; S[Say-back]" in page                                       # one the Listener gave with its say-back


@req("PR-16", "F-26")
def test_PR16_F26_agora_suggests_diagrams_to_make_as_they_are_or_edited_or_ask_your_own(agora):
    from agora import visuals
    start(agora)
    agora.post("/visuals/project/1/suggest")
    page = agora.get("/visuals/project/1").text
    assert "How the parts fit" in page and "Shows the parts at a glance" in page and "Edit it first" in page
    agora.post("/visuals/project/1/make", data={"title": "Mine", "reason": "r", "diagram": "flowchart LR\n X --> Y"})
    agora.post("/visuals/project/1/ask", data={"text": "the bookings over a week"})
    made = visuals.stored("project", 1)
    assert [m["source"] for m in made] == ["Agora", "You asked"] and "X --> Y" in made[0]["diagram"]
    for level, level_id in (("step", 1), ("task", 1), ("agent", 1)):
        assert "Ask for a diagram" in agora.get(f"/visuals/{level}/{level_id}").text


@req("PR-19")
def test_PR19_project_settings_hold_name_limit_and_starting_model_not_prices(agora):
    from agora import store
    start(agora)
    page = agora.get("/settings/project/1").text
    assert 'name="name"' in page and 'name="limit_amount"' in page and 'name="model"' in page
    assert 'name="price_in"' not in page and "API key" not in page
    agora.post("/settings/project/1", data={"name": "Renamed", "limit_amount": "30", "limit_unit": "money",
                                           "model": "claude-opus-5-5", "effort": "high"})
    assert store.get_project(1)["name"] == "Renamed" and store.get_project(1)["limit_amount"] == 30


@req("F-25")
def test_F25_files_list_who_and_when_with_add_new_download_open(agora):
    worked(agora)
    page = agora.get("/files/project/1").text
    assert "README.md" in page and "Add files" in page and "New file" in page and "Download" in page and "Open" in page
    step_files = agora.get("/files/step/2").text
    assert "work/" in step_files and "README.md" not in step_files     # only what its agents made
    agora.post("/projects/1/upload", data={"folder": "inbox"}, files=[("files", ("n.txt", b"x", "text/plain"))])
    assert "inbox/n.txt" in agora.get("/files/project/1").text
    assert agora.get("/projects/1/download/inbox/n.txt").content == b"x"


@req("F-12")
def test_F12_file_menu_source_copy_delete_and_seat_menu_without_restore_or_fork(agora):
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    repo_page = agora.get("/projects/1/repo").text
    assert "Source" in repo_page and "/copy/file/1" in repo_page and "/projects/1/delete-file" in repo_page
    setup = agora.get(f"/councils/{council}").text.split('class="seats"')[1].split("</article>")[0]
    assert "Pause" in setup and "Stop" in setup and "/copy/agent/" in setup and "/delete/agent/" in setup
    assert "Restore" not in setup and "Fork" not in setup
