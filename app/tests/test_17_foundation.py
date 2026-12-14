"""The project foundation: drafted in Understanding, confirmed with it, and given to every later agent."""

from pathlib import Path

from helpers import req, agora, work_tasks, a_council  # noqa: F401
from test_slice_zero import start


@req("S-03")
def test_S03_the_foundation_is_drafted_edited_and_saved_with_the_understanding(agora):
    from agora import foundation, store
    start(agora)
    step = agora.get("/projects/1/steps/1").text
    assert "<h2>Project foundation</h2>" in step and 'href="/projects/1/foundation"' in step and "Not drafted" in step
    start_with = foundation.get(1)["parts"][1]["text"]                                  # Language starts with the glossary's rules
    assert start_with.startswith("Rules for every name and text:\n1. Use the shortest ordinary term") and "6. A question put to a member" in start_with
    agora.post("/projects/1/foundation/ask", data={"thoughts": "Follow Calendly"})
    found = foundation.get(1)
    assert found["state"] == "Draft" and [p["name"] for p in found["parts"]] == ["References", "Language", "Style", "Blocks"]
    assert "Follow Calendly" in found["parts"][0]["text"] and "Booking: one customer" in found["parts"][1]["text"]   # drafted by the agent
    assert found["parts"][1]["text"].startswith("Rules for every name and text:") and "\n\nTerms:\n- Booking" in found["parts"][1]["text"]   # the rules stay, the terms go under them
    page = agora.get("/projects/1/foundation").text
    for shown in ("References", "Language", "Style", "Blocks", "Ask Agora", 'name="thoughts"', 'action="/projects/1/foundation/part"'):
        assert shown in page, shown
    agora.post("/projects/1/foundation/part", data={"part": "blocks", "text": "Plain HTML pages. One SQLite file."})   # each one the owner can edit
    assert foundation.get(1)["parts"][3]["text"] == "Plain HTML pages. One SQLite file."
    folder = Path(store.get_project(1)["folder"])
    assert not (folder / "docs/foundation/blocks.md").exists()
    agora.post("/agents/1/messages", data={"text": "Customers"}); agora.quiet()
    agora.post("/projects/1/steps/1/confirm")
    assert foundation.get(1)["state"] == "Confirmed"
    for name in ("understanding.md", "understanding-discussion.md", "foundation/references.md", "foundation/language.md",
                 "foundation/style.md", "foundation/blocks.md"):
        assert (folder / "docs" / name).exists(), name                                    # saved as files with the understanding
    assert "One SQLite file." in (folder / "docs/foundation/blocks.md").read_text(encoding="utf-8")


@req("H-03")
def test_H03_every_later_agent_and_council_gets_the_foundation_and_can_propose_a_change(agora):
    from agora import councils, foundation, herald, prompts, store
    start(agora)
    agora.post("/projects/1/foundation/ask", data={})
    agora.post("/agents/1/messages", data={"text": "Customers"}); agora.quiet()
    agora.post("/projects/1/steps/1/confirm")
    agora.post("/steps/1/finish"); agora.quiet()
    agora.post("/steps/1/next", data={"name": "Build it", "end": "It works"}); agora.quiet()
    planner = herald.below(store.messages(store.planner_of(2))[0]["text"])
    assert "The project foundation, which everything here builds on:" in planner and "## Language\nRules for every name and text:" in planner and "- Booking: one customer" in planner
    agora.post("/steps/2/plan/agree", data={"success": "It works"}); agora.quiet()
    step = store.get_step(1, 2)
    worker = [a for t in step["tasks"] if t["kind"] == "work" for a in t["agents"]][0]
    assert "## References\n- Calendly (suggested)" in store.messages(worker["id"])[0]["text"]
    council = councils.get(a_council(agora, task_id=work_tasks(step)[0]["id"], files=""))
    assert "docs/foundation/language.md" in [f["path"] for f in council["files"]]                        # a council's members read it
    assert '"foundation": {"part":' in prompts.PROMPTS["work"]                                             # an agent is told how to propose a change
    change = foundation.propose(1, store.get_agent(worker["id"]), {"part": "language", "text": "- No-show: a booking nobody came to.", "reason": "It keeps coming up."})
    page = agora.get("/projects/1/foundation").text
    assert "proposes to add to <b>Language</b>" in page and "No-show" in page and ">Approve</button>" in page
    assert "No-show" not in foundation.get(1)["parts"][1]["text"]                                         # it waits for the owner
    agora.post(f"/foundation-changes/{change}", data={"decision": "approve"})
    assert foundation.get(1)["parts"][1]["text"].endswith("- No-show: a booking nobody came to.")
    folder = Path(store.get_project(1)["folder"])
    assert "No-show" in (folder / "docs/foundation/language.md").read_text(encoding="utf-8")
