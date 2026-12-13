"""Requirement tests: the Brief and its decision log."""

from pathlib import Path

from helpers import accepted, agora, a_council, confirmed, req  # noqa: F401
from test_6_council import ended


@req("PR-20")
def test_PR20_brief_shows_the_project_top_down_from_the_record(agora):
    from agora import store
    confirmed(agora)
    page = agora.get("/projects/1/brief").text
    assert "<h1>Brief</h1>" in page and "Step 1 of 1: <b>Understanding</b>" in page and "A booking page for my barber shop" in page
    for heading in ("Steps", "Idea", "Decisions", "Saved"):
        assert f"<h2>{heading}" in page, heading
    assert 'href="/projects/1/brief"' in agora.get("/projects/1").text                   # from the project's More card
    calls = len(store.messages(1))
    agora.get("/projects/1/brief")
    assert len(store.messages(1)) == calls                                               # no model is asked


@req("PR-21")
def test_PR21_brief_lists_every_decision_with_who_why_and_where(agora):
    step = accepted(agora)
    council = ended(agora)
    agora.post(f"/councils/{council}/point", data={"index": "1", "decision": "reject"})
    agora.post(f"/councils/{council}/confirm")
    page = agora.get("/projects/1/brief").text
    log = page.split('id="decisions"')[1]
    order = ["You confirmed the understanding.", "You chose the next step: Build it.", "You agreed the plan: ",
             "Start small (kept)", "Which day to launch (rejected)", "You accepted Write the page."]
    places = [log.index(x) for x in order]
    assert places == sorted(places), places                                             # in the order they were made
    assert "Why: all: for, Less risk." in log and 'href="/councils/' in log and "?view=outcome" in log
    assert "Why: It works; It is quick" in log                                          # the plan's success lines as its reason
    assert '<span class="dk">Subtask</span>' in log and f'href="/tasks/{step["tasks"][1]["id"]}"' in log


@req("PR-22")
def test_PR22_brief_is_saved_to_the_repo_at_each_turning_point_and_when_asked(agora):
    from agora import store
    confirmed(agora)
    folder = Path(store.get_project(1)["folder"])
    brief = folder / "docs" / "brief.md"
    assert brief.is_file() and "You confirmed the understanding." in brief.read_text(encoding="utf-8")
    agora.post("/steps/1/finish")
    assert "Step 1 finished." in brief.read_text(encoding="utf-8")                         # a step finished
    brief.unlink()
    r = agora.post("/projects/1/brief/save", follow_redirects=False)
    assert r.headers["location"] == "/projects/1/brief?saved=1" and brief.is_file()        # and when asked
    import subprocess
    log = subprocess.run(["git", "log", "--oneline", "--", "docs/brief.md"], cwd=folder, capture_output=True, text=True).stdout
    assert log.count("Brief") >= 2
    assert 'href="/projects/1/brief"' in agora.get("/projects/1").text and ">Brief</a>" in agora.get("/projects/1").text
