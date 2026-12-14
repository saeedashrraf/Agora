"""The first slice, checked end to end with the stand-in agent.

No model is called here. The real call on a Claude plan is not covered.
"""

import asyncio
import importlib
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


# What Claude Code would answer, for the tests only. Agora itself has no list.
def fake_models():
    from agora.providers import Model
    return [Model("claude-opus-5-5", "Opus 5.5", "Best for everyday · $4/$20 per Mtok",
                  ["low", "medium", "high", "xhigh", "max"]),
            Model("claude-old-1", "Old 1", "No effort here", [])]


@pytest.fixture()
def agora(tmp_path, monkeypatch):
    monkeypatch.setenv("AGORA_HOME", str(tmp_path))
    monkeypatch.setenv("AGORA_PROVIDER", "stand-in")
    from agora import herald, providers, runner, web
    monkeypatch.setattr(herald, "AUTO", True)      # a handover is approved by itself, unless a test asks otherwise
    from agora import foundation
    monkeypatch.setattr(foundation, "DRAFTS_ITSELF", False)     # the foundation is drafted when a test asks for it
    calls = []

    async def listed():
        calls.append(1)
        return fake_models()

    monkeypatch.setattr(providers, "list_models", listed)

    async def offline():
        raise providers.ProviderError("offline in the tests")

    monkeypatch.setattr(providers, "published_prices", offline)
    importlib.reload(web)
    runner._turns.clear()
    with TestClient(web.app) as client:
        client.quiet = lambda: client.portal.call(runner.wait_until_quiet)
        client.fetches = calls
        yield client


def start(client, idea="A booking page for my barber shop", effort="medium"):
    client.post("/models/refresh")
    response = client.post("/projects", data={
        "idea": idea, "model": "claude-opus-5-5", "effort": effort, "limit_amount": "20",
        "limit_unit": "money", "name": ""}, follow_redirects=False)
    assert response.status_code == 303
    client.quiet()
    return response.headers["location"]


def test_empty_list_invites_a_first_project(agora):
    page = agora.get("/").text
    assert "No project yet" in page and "New project" in page


def test_new_project_starts_understanding_with_two_tasks(agora):
    where = start(agora)
    assert where == "/projects/1/steps/1"
    page = agora.get(where).text
    assert "Understanding" in page
    assert "Read the material" in page and "Say the idea back" in page
    assert "Listener" in page
    assert "A booking page for my" in agora.get("/").text      # named from the idea


def test_agent_says_the_idea_back_with_assumptions_flags_and_a_question(agora):
    start(agora)
    page = agora.get("/agents/1").text
    assert "You want this: A booking page for my barber shop" in page
    assert "Assumed" in page and "Flag" in page
    assert "Who is it for first?" in page and "Customers" in page


def test_agent_text_is_stored_exactly_as_returned(agora):
    start(agora)
    from agora import providers, store
    expected = asyncio.run(providers.StandIn().complete(
        "", store.messages(1)[:1], "claude-opus-5-5")).text
    assert store.messages(1)[1]["text"] == expected


def test_reply_brings_a_second_say_back(agora):
    start(agora)
    agora.post("/agents/1/messages", data={"text": "Customers"})
    agora.quiet()
    from agora import store
    kinds = [m["sender"] for m in store.messages(1)]
    assert kinds == ["owner", "agent", "owner", "agent"]
    assert "You added: Customers" in agora.get("/agents/1").text


def test_items_that_wait_on_you_are_counted(agora):
    start(agora)
    from agora import store
    assert store.list_projects()[0]["waiting"] == 1
    assert store.get_step(1, 1)["waiting"] == 1


def test_confirm_saves_two_files_and_commits_them(agora):
    start(agora)
    agora.post("/agents/1/messages", data={"text": "Customers"})
    agora.quiet()
    response = agora.post("/projects/1/steps/1/confirm", follow_redirects=False)
    assert response.status_code == 303
    from agora import store
    folder = Path(store.get_project(1)["folder"])
    understanding = (folder / "docs/understanding.md").read_text()
    discussion = (folder / "docs/understanding-discussion.md").read_text()
    assert "You added: Customers" in understanding and "Assumed by the agent" in understanding
    assert discussion.count("### ") == 4 and "## The conversation with Listener" in discussion  # every message
    log = subprocess.run(["git", "log", "--oneline"], cwd=folder,
                         capture_output=True, text=True).stdout
    assert "Confirm the understanding" in log and "Start the project" in log
    assert "The understanding is confirmed" in agora.get("/projects/1/steps/1").text
    assert agora.post("/agents/1/messages", data={"text": "more"}).status_code == 409


def test_confirm_is_refused_before_the_agent_has_answered(agora):
    from agora import store
    store.create_project("An idea", "claude-opus-5-5", 20, "money")   # no turn taken
    assert agora.post("/projects/1/steps/1/confirm").status_code == 409


def test_a_turn_that_was_cut_off_is_taken_up_when_agora_starts(agora, tmp_path):
    from agora import runner, store, web
    store.create_project("An idea", "claude-opus-5-5", 20, "money")   # left 'Thinking'
    assert store.thinking_agents() == [1]
    with TestClient(web.app) as again:                              # Agora starts again
        again.portal.call(runner.wait_until_quiet)
        assert store.get_agent(1)["state"] == "Asks you"
        assert len(store.messages(1)) == 2


def test_a_failing_provider_stops_only_that_agent_and_says_why(agora, monkeypatch):
    from agora import providers, store

    class Broken:
        async def complete(self, system, messages, model, effort=None, **given):
            raise providers.ProviderError("Claude did not answer: not signed in")

    monkeypatch.setattr(providers, "get", lambda *a: Broken())
    start(agora)
    assert store.get_agent(1)["state"] == "Failed"
    assert "not signed in" in agora.get("/agents/1").text
    assert agora.get("/").status_code == 200


def test_text_outside_the_agreed_form_is_shown_unchanged(agora):
    from agora import say_back
    said = say_back.read("I am not sure what you mean.")
    assert not said.readable and said.understood == "I am not sure what you mean."


def test_bad_input_is_refused(agora):
    agora.post("/models/refresh")
    good = {"idea": "x", "model": "claude-opus-5-5", "effort": "medium",
            "limit_amount": "20", "limit_unit": "money"}
    for change in ({"idea": "  "}, {"model": "claude-not-listed"}, {"effort": "huge"},
                   {"limit_amount": "0"}):
        assert agora.post("/projects", data={**good, **change}).status_code == 400


# ---------- the model list

def test_new_project_fetches_the_list_by_itself_the_first_time(agora):
    page = agora.get("/projects/new").text
    assert 'hx-trigger="load"' in page and agora.fetches == []
    boxes = agora.post("/models/refresh").text           # what that trigger calls
    assert "Opus 5.5" in boxes and "Old 1" in boxes and "$4/$20 per Mtok" in boxes
    page = agora.get("/projects/new").text                # kept: no fetch by itself again
    assert 'hx-trigger="load"' not in page and "Refresh models" in page
    assert len(agora.fetches) == 1


def test_effort_lists_only_the_chosen_models_levels_and_starts_on_medium(agora):
    agora.post("/models/refresh")
    boxes = agora.get("/models/fields", params={"model": "claude-opus-5-5"}).text
    assert '<option value="xhigh"' in boxes and '<option value="medium" selected' in boxes
    boxes = agora.get("/models/fields", params={"model": "claude-old-1"}).text
    assert "not offered" in boxes and "xhigh" not in boxes


def test_a_failed_fetch_says_why_and_offers_to_try_again(agora, monkeypatch):
    from agora import providers

    async def broken():
        raise providers.ProviderError("Claude Code did not give its list of models: not found")

    monkeypatch.setattr(providers, "list_models", broken)
    boxes = agora.post("/models/refresh").text
    assert "not found" in boxes and "Refresh models" in boxes


def test_the_project_keeps_the_exact_version_and_sends_the_effort(agora, monkeypatch):
    from agora import providers, store
    seen = {}

    class Watch(providers.StandIn):
        async def complete(self, system, messages, model, effort=None, **given):
            seen.update(model=model, effort=effort)
            return await super().complete(system, messages, model, effort, **given)

    monkeypatch.setattr(providers, "get", lambda *a: Watch())
    start(agora, effort="xhigh")
    assert seen == {"model": "claude-opus-5-5", "effort": "xhigh"}
    assert store.get_project(1)["model"] == "claude-opus-5-5"
    assert "Opus 5.5, xhigh effort" in agora.get("/agents/1").text


def test_a_data_file_from_before_gets_the_effort_columns(tmp_path, monkeypatch):
    import sqlite3
    monkeypatch.setenv("AGORA_HOME", str(tmp_path))
    con = sqlite3.connect(tmp_path / "agora.sqlite")
    con.execute("create table projects (id integer primary key, name text)")
    con.execute("create table agents (id integer primary key, name text)")
    con.commit(); con.close()
    from agora import db
    db.setup()
    con = sqlite3.connect(tmp_path / "agora.sqlite")
    for table in ("projects", "agents"):
        assert "effort" in {r[1] for r in con.execute(f"pragma table_info({table})")}
