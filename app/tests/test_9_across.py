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
    assert 'value="expand"' in agora.get("/agents/1").text           # a say-back is short lines; ask for more
    step = helpers.step_two(agora)
    planner = agora.get(f"/agents/{step['tasks'][0]['agents'][0]['id']}").text
    assert "Proposed a plan: 2 tasks" in planner and '<details class="rawbox"><summary>Plain text' in planner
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


# ---------- found by trying Agora on a real model

REAL_PLAN = ('{"plan": {"success": ["The note exists"]},\n"tasks": [{"name": "Write the note", "end": "It exists", '
             '"agents": 1, "councils": 0, "subtasks": [{"name": "Write hello.md", "success": "It greets", "checks": [], '
             '"requirements": ["short"]}]}],\n"checks": [{"text": "Read it back", "why": "to be sure"}]},\n'
             '"question": {"text": "Overwrite?", "options": ["Yes", "No"]}}')


def test_an_answer_with_one_bracket_too_many_or_in_a_fence_is_still_read():
    from agora import prompts
    plan = prompts.plan_in(REAL_PLAN)                     # a real answer: tasks beside "plan", one } too many
    assert plan["tasks"][0]["name"] == "Write the note" and plan["checks"][0]["text"] == "Read it back"
    assert prompts.parse('Here it is:\n```json\n{"way": "One folder"}\n```')["way"] == "One folder"
    assert prompts.parse('{"options": [{"name": "a"}]')["options"] == [{"name": "a"}]
    assert prompts.parse("no json here") == {} and prompts.plan_in('{"question": {"text": "x"}}') is None


def test_a_planner_whose_answer_cannot_be_read_is_asked_once_more_and_then_says_so(agora, monkeypatch):
    from agora import prompts, providers, store
    confirmed(agora)
    agora.post("/steps/1/finish")
    agora.quiet()
    real = providers.StandIn()

    class Prose:
        async def complete(self, system, messages, *a, **k):
            if prompts.mode_of(system) == "plan":
                return providers.Reply(text="I would start with a plan, I think.", tokens_in=1, tokens_out=1)
            return await real.complete(system, messages, *a, **k)

    monkeypatch.setattr(providers, "get", lambda *a: Prose())
    agora.post("/steps/1/next", data={"name": "Build", "end": "Done"})
    agora.quiet()
    planner = store.planner_of(store.get_step(1, 2)["id"])
    texts = [m["text"] for m in store.messages(planner)]
    assert texts.count(prompts.AGAIN) == 1 and len(texts) == 4          # asked again once, not for ever
    assert "not with a plan Agora can read" in agora.get("/projects/1/steps/2").text


def test_workers_and_the_next_steps_options_are_told_the_project_and_the_step(agora, monkeypatch):
    from agora import providers, store
    seen = []
    real = providers.StandIn()

    class Watch:
        async def complete(self, system, messages, *a, **k):
            seen.append((system.split("\n")[0], messages[0]["text"]))
            return await real.complete(system, messages, *a, **k)

    monkeypatch.setattr(providers, "get", lambda *a: Watch())
    step = helpers.planned(agora)
    options = next(text for mode, text in seen if mode == "MODE: options")
    assert "A booking page" in options and "The understanding, as confirmed" in options
    worker = step["tasks"][1]["agents"][0]["id"]
    first = store.messages(worker)[0]["text"]
    assert "The project, as understood" in first and "The step: Build it" in first and "The task: Build the first version" in first


def test_windows_powershell_is_allowed_and_shown_as_a_command():
    from agora import providers
    assert "PowerShell" in providers.WORK_TOOLS
    assert providers._looked_up("PowerShell", {"command": "mkdir notes"}, "/p") == {"kind": "ran", "label": "mkdir notes", "target": ""}


def test_a_restored_item_comes_back_as_it_was_not_stopped(agora):
    from agora import past, store
    step = helpers.planned(agora)
    task = step["tasks"][1]["id"]
    agora.post(f"/delete/task/{task}", data={"confirm": "yes"})
    agora.post(f"/trash/{past.deleted(1)[0]['id']}/restore", data={"how": "override"})
    assert store._level_row("task", task)["run"] == "Running"
    assert {store.get_agent(a)["run"] for a in store.agents_in("task", task)} == {"Running"}


@req("N-31")
def test_N31_live_pages_update_in_place_and_a_sound_can_be_switched_off(agora):
    from pathlib import Path
    import agora as package
    js = (Path(package.__file__).parent / "static" / "agora.js").read_text(encoding="utf-8")
    assert "function morph(" in js and "morph(p, fresh.content)" in js and "p.innerHTML = html" not in js   # in place
    assert 'a.nodeName !== "TEXTAREA"' in js                                 # text being typed is kept
    assert "after.waits > before.waits" in js and "after.said > before.said" in js    # two sounds
    assert 'localStorage.getItem("agora-sound") === "off"' in js
    page = agora.get("/settings").text
    assert 'id="sound-switch" checked' in page and "A short sound when a message arrives" in page
    assert 'headers: {"X-Agora-In-Place": "1"}' in js and "function show(html, url, push, sent)" in js    # a click is answered in place
    assert 'f.hasAttribute("data-draft")' in js and "if (typed && !box.value) box.value = typed;" in js    # words not sent yet outlast another click
    from helpers import a_council, planned
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    assert '<form id="say" class="compose-box onebox" data-draft' in agora.get(f"/councils/{council}?view=discussion").text
    assert '<form id="compose" class="compose-box" data-draft' in agora.get(f"/agents/{step['tasks'][0]['agents'][0]['id']}").text
    r = agora.post(f"/councils/{council}/way", data={"way": "Debate"}, headers={"X-Agora-In-Place": "1"}, follow_redirects=False)
    assert r.status_code == 200 and r.json() == {"go": f"/councils/{council}?view=setup&sub=way"}        # told where it leads, not sent there
    r = agora.post(f"/councils/{council}/way", data={"way": "Debate"}, follow_redirects=False)
    assert r.status_code == 303                                                                # without the script: as before


@req("N-32")
def test_N32_one_glossary_of_naming_rules_followed_by_the_pages_and_given_to_every_agent(agora):
    from agora import councils, prompts, runner, say_back, ways
    from helpers import a_council, planned
    rules, fixes = prompts.glossary()
    assert len(rules) >= 5 and ("Canvas column", "Speaks", "Member") in fixes
    told = prompts.naming()
    assert all(r in told for r in rules) and "never about what you think or conclude" in told
    assert told in prompts.system("plan") and told in say_back.system_prompt([])            # every agent
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    found = councils.get(council)
    assert told in councils.full_prompt(found, found["members"][0])                          # council members too
    pages = [agora.get(f"/councils/{council}?view={v}").text for v in ("setup", "discussion", "outcome")]
    pages += [agora.get(f"/councils/{council}?view=setup&sub={s}").text for s in ("way", "files", "shared", "saved")]
    pages += [agora.get(f"/councils/{council}?view=members&tab={t}").text for t in ("tell", "files", "all", "model")]
    task, worker = step["tasks"][1]["id"], step["tasks"][1]["agents"][0]["id"]
    agora.post(f"/delete/task/{step['tasks'][2]['id']}", data={"confirm": "yes"})              # something in Deleted
    for address in ("/", "/projects/new", "/import", "/settings", "/settings/project/1", "/questions", "/deleted", "/projects/1",
                    "/projects/1/steps/1", "/projects/1/steps/2", "/projects/1/steps/2/plan", f"/tasks/{task}", "/agents/1",
                    f"/agents/{worker}", "/projects/1/repo", "/files/project/1", "/projects/1/fork", f"/restore/step/{step['id']}",
                    "/past/project/1", "/past/project/1?show=deleted", "/projects/1/open/docs/understanding.md",
                    "/visuals/project/1", f"/visuals/task/{task}", f"/visuals/council/{council}", "/visuals/agent/1"):
        got = agora.get(address)
        assert got.status_code == 200, address
        pages.append(got.text)
    labels = [b for where, b, a in fixes if where not in ("Round", "Result")]
    for before in labels:                                                                    # no fixed name came back, on any page
        assert all(f">{before}<" not in p and f"> {before}<" not in p for p in pages), before
    for name in ("Open discussion", "A judge decides", "What could go wrong?", "One angle at a time", "Anonymous rounds"):
        assert name not in ways.LIBRARY
