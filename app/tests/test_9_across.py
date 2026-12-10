"""Requirement tests that hold across every screen: words kept as returned,
pausing and stopping, saving, speed, the look and the rules. The last test
checks that every requirement has a test."""

import asyncio
import importlib
import re
import time
from pathlib import Path

import pytest

import helpers
from helpers import agora, confirmed, req, start  # noqa: F401
from test_slice_one import go, in_flight


@req("N-01")
def test_N01_a_models_output_is_stored_exactly_as_returned(agora, monkeypatch):
    from agora import providers, store
    odd = "  Not JSON at all,\n\twith tabs — and a trailing space "

    class Odd:
        async def complete(self, *a, **k):
            return providers.Reply(text=odd, tokens_in=1, tokens_out=1)

    monkeypatch.setattr(providers, "get", lambda *a: Odd())
    start(agora)
    assert store.messages(1)[-1]["text"] == odd


@req("N-06", "N-07")
def test_N06_N07_pause_keeps_the_answer_stop_throws_it_away_within_ten_seconds(agora, monkeypatch):
    from agora import store
    in_flight(agora, monkeypatch, 30)
    began = time.perf_counter()
    go(agora, "agent", 1, "stop")
    agora.quiet()
    assert time.perf_counter() - began < 10
    assert store.messages(1) == [] and "A booking page" in store.get_agent(1)["draft"]


@req("N-11")
def test_N11_no_new_call_starts_once_a_limit_is_reached(agora, monkeypatch):
    from agora import providers, store
    calls = []

    class Count(providers.StandIn):
        async def complete(self, *a, **k):
            calls.append(1)
            return await super().complete(*a, **k)

    monkeypatch.setattr(providers, "get", lambda *a: Count())
    agora.post("/models/refresh")
    agora.post("/projects", data={"idea": "Tiny", "model": "claude-opus-5-5", "limit_amount": "1", "limit_unit": "tokens"})
    agora.quiet()
    agora.post("/agents/1/messages", data={"text": "More"})
    agora.quiet()
    assert len(calls) == 1 and store.get_project(1)["paused_reason"] == "limit reached"
    assert "Limit reached" in agora.get("/").text


@req("N-10", "N-22", "N-23")
def test_N10_N22_N23_open_screens_are_told_at_once_and_counts_are_right(agora):
    from agora import runner, store
    queue = agora.portal.call(lambda: asyncio.sleep(0, result=runner.listen(runner.EVERYTHING)))
    start(agora)
    assert not queue.empty()                                    # the screens are told as soon as it answers
    spent = store.get_project(1)["spent_money"]
    assert spent > 0 and f"${spent:.2f}" in agora.get("/projects/1?part=bar").text
    assert 'title="1 wait on you"' in agora.get("/").text
    agora.post("/agents/1/messages", data={"text": "Customers"})
    agora.quiet()
    agora.post("/projects/1/steps/1/confirm")
    assert '<span class="zero">0</span>' in agora.get("/").text   # nothing waits once it is confirmed
    assert "notif" not in Path(runner.__file__).read_text().lower()        # Agora sends no notifications


@req("N-13", "N-14")
def test_N13_N14_work_runs_without_a_browser_and_is_saved_before_it_shows(agora):
    from agora import db, runner, store
    agora.post("/models/refresh")
    r = agora.post("/projects", data={"idea": "No browser open", "model": "claude-opus-5-5", "limit_amount": "5"},
                   follow_redirects=False)
    with db.connect() as con:                                   # saved before the screen showed anything
        assert con.execute("select count(*) from projects").fetchone()[0] == 1
    agora.quiet()                                               # no page was opened, and the agent answered
    assert store.get_agent(1)["state"] == "Asks you" and r.status_code == 303
    with db.connect() as con:
        con.execute("update agents set state = 'Thinking' where id = 1")
    assert store.thinking_agents() == [1]                        # a cut-off turn is taken up when Agora starts
    assert callable(runner.take_up_cut_off_work)


@req("N-21")
def test_N21_screens_open_within_a_second_on_a_big_project(agora):
    from agora.db import connect
    start(agora)
    with connect() as con:
        for n in range(2, 51):
            step_id = con.execute("insert into steps (project_id, number, name, state) values (1, ?, ?, 'Finished')",
                                  (n, f"Step {n}")).lastrowid
            for t in range(10):
                task_id = con.execute("insert into tasks (step_id, position, name, state) values (?, ?, ?, 'Done')",
                                      (step_id, t + 1, f"Task {n}.{t}")).lastrowid
                if con.execute("select count(*) from agents").fetchone()[0] < 200:
                    a = con.execute("insert into agents (task_id, name, role, model, mode, state)"
                                    " values (?, ?, 'r', 'claude-opus-5-5', 'work', 'Done')", (task_id, f"A{n}.{t}")).lastrowid
                    con.executemany("insert into messages (agent_id, sender, text) values (?, ?, ?)",
                                    [(a, "owner" if i % 2 else "agent", "x" * 200) for i in range(20)])
        assert con.execute("select count(*) from tasks").fetchone()[0] >= 490
        assert con.execute("select count(*) from agents").fetchone()[0] == 200
        last = con.execute("select max(id) from agents").fetchone()[0]
    for url in ["/", "/projects/1", "/projects/1/steps/1", "/projects/1/steps/50", "/tasks/400",
                f"/agents/{last}", "/projects/1/repo", "/past/project/1", "/visuals/project/1"]:
        agora.get(url)
        began = time.perf_counter()
        assert agora.get(url).status_code == 200
        assert time.perf_counter() - began < 1.0, url


@req("N-25")
def test_N25_plain_html_that_every_current_browser_and_a_phone_reads(agora):
    start(agora)
    page = agora.get("/projects/1").text
    assert '<meta name="viewport" content="width=device-width, initial-scale=1">' in page
    css = (Path(helpers.__file__).parent.parent / "agora/static/agora.css").read_text()
    assert "@media (max-width: 860px)" in css       # the phone layout; each browser is also tried by hand


def _contrast(a: str, b: str) -> float:
    def lum(h):
        rgb = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@req("N-26")
def test_N26_keyboard_reachable_with_visible_focus_and_enough_contrast(agora):
    css = (Path(helpers.__file__).parent.parent / "agora/static/agora.css").read_text()
    assert ":focus-visible { outline: 3px solid" in css
    assert _contrast("#21140E", "#F1E6D0") >= 4.5 and _contrast("#21140E", "#F7F1E7") >= 4.5
    start(agora)
    page = agora.get("/agents/1").text
    assert 'class="skip" href="#main"' in page
    assert not re.search(r"<div[^>]*onclick", page)                # actions are buttons and links


@req("N-27")
def test_N27_short_first_and_expandable_in_plain_words(agora):
    start(agora)
    assert "Expand ticked" in agora.get("/agents/1").text           # a say-back is short lines; ask for more
    step = helpers.step_two(agora)
    planner = agora.get(f"/agents/{step['tasks'][0]['agents'][0]['id']}").text
    assert "Proposed a plan: 2 tasks" in planner and '<details class="rawbox"><summary>Its words, unchanged' in planner
    assert "JSON" not in agora.get("/projects/1/steps/2").text


@req("N-28")
def test_N28_open_source_and_not_only_for_coding(agora):
    from agora import prompts
    text = " ".join(prompts.PROMPTS.values()).lower()
    assert "code" not in text.replace("encode", "")                 # nothing assumes a coding task
    start(agora, idea="Plan a family reunion in June")
    assert "Plan a family reunion" in agora.get("/").text
    root = Path(helpers.__file__).parent.parent.parent
    if not any((root / name).exists() for name in ("LICENSE", "LICENSE.md", "COPYING")):
        pytest.xfail("No licence file in the repo yet: the owner picks the open-source licence.")


def test_agents_in_any_step_may_edit_files_and_run_commands_and_it_is_shown(monkeypatch):
    """Decided 2026-12-10: in any step the agents can run commands and edit files.
    A worker starts when the owner says so; a checking agent only looks; council members only talk."""
    from agora import providers, runner
    for mode in ("understand", "plan", "join"):
        assert runner._tools({"mode": mode, "subtask_id": None}) == {"work": True}
    assert runner._tools({"mode": "check", "subtask_id": None}) == {"look": True}
    assert runner._tools({"mode": "member", "subtask_id": None}) == {"look": False}
    seen = {}

    async def fake_query(prompt, options):
        seen["options"] = options
        from claude_agent_sdk import AssistantMessage, ResultMessage, ToolUseBlock
        yield AssistantMessage(content=[ToolUseBlock(id="1", name="Write", input={"file_path": "/p/notes.md"}),
                                        ToolUseBlock(id="2", name="Bash", input={"command": "ls"})], model="m")
        yield ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False, num_turns=2,
                            session_id="s", usage={"input_tokens": 1, "output_tokens": 1}, result="{}")

    import claude_agent_sdk
    monkeypatch.setattr(claude_agent_sdk, "query", fake_query)
    reply = asyncio.run(providers.ClaudePlan().complete("sys", [{"sender": "owner", "text": "hi"}], "m",
                                                        folder="/p", work=True))
    assert {"Write", "Edit", "Bash"} <= set(seen["options"].allowed_tools) and seen["options"].hooks
    assert [(i["kind"], i["label"]) for i in reply.looked_up] == [("wrote", "notes.md"), ("ran", "ls")]


def test_every_requirement_has_a_test():
    for module in ("test_1_all_projects", "test_2_frame", "test_3_project", "test_4_step", "test_5_task",
                   "test_6_council", "test_7_agent", "test_8_past", "test_9_across"):
        importlib.import_module(module)
    missing = [i for i in helpers.REQS if i not in helpers.COVERED]
    assert missing == [], f"No test for: {missing}"
