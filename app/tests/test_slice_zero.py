"""The first slice, checked end to end with the stand-in agent.

No model is called here. The real call on a Claude plan is not covered.
"""

import asyncio
import importlib
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def agora(tmp_path, monkeypatch):
    monkeypatch.setenv("AGORA_HOME", str(tmp_path))
    monkeypatch.setenv("AGORA_PROVIDER", "stand-in")
    from agora import runner, web
    importlib.reload(web)
    runner._turns.clear()
    with TestClient(web.app) as client:
        client.quiet = lambda: client.portal.call(runner.wait_until_quiet)
        yield client


def start(client, idea="A booking page for my barber shop"):
    response = client.post("/projects", data={
        "idea": idea, "model": "Claude Sonnet", "limit_amount": "20",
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
        "", store.messages(1)[:1], "Claude Sonnet")).text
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
    assert discussion.count("## ") == 4                       # every message is there
    log = subprocess.run(["git", "log", "--oneline"], cwd=folder,
                         capture_output=True, text=True).stdout
    assert "Confirm the understanding" in log and "Start the project" in log
    assert "The understanding is confirmed" in agora.get("/projects/1/steps/1").text
    assert agora.post("/agents/1/messages", data={"text": "more"}).status_code == 409


def test_confirm_is_refused_before_the_agent_has_answered(agora):
    from agora import store
    store.create_project("An idea", "Claude Sonnet", 20, "money")   # no turn taken
    assert agora.post("/projects/1/steps/1/confirm").status_code == 409


def test_a_turn_that_was_cut_off_is_taken_up_when_agora_starts(agora, tmp_path):
    from agora import runner, store, web
    store.create_project("An idea", "Claude Sonnet", 20, "money")   # left 'Thinking'
    assert store.thinking_agents() == [1]
    with TestClient(web.app) as again:                              # Agora starts again
        again.portal.call(runner.wait_until_quiet)
        assert store.get_agent(1)["state"] == "Asks you"
        assert len(store.messages(1)) == 2


def test_a_failing_provider_stops_only_that_agent_and_says_why(agora, monkeypatch):
    from agora import providers, store

    class Broken:
        async def complete(self, system, messages, model):
            raise providers.ProviderError("Claude did not answer: not signed in")

    monkeypatch.setattr(providers, "get", lambda: Broken())
    start(agora)
    assert store.get_agent(1)["state"] == "Failed"
    assert "not signed in" in agora.get("/agents/1").text
    assert agora.get("/").status_code == 200


def test_text_outside_the_agreed_form_is_shown_unchanged(agora):
    from agora import say_back
    said = say_back.read("I am not sure what you mean.")
    assert not said.readable and said.understood == "I am not sure what you mean."


def test_bad_input_is_refused(agora):
    bad = {"idea": "  ", "model": "Claude Sonnet", "limit_amount": "20", "limit_unit": "money"}
    assert agora.post("/projects", data=bad).status_code == 400
    bad = {"idea": "x", "model": "Other", "limit_amount": "20", "limit_unit": "money"}
    assert agora.post("/projects", data=bad).status_code == 400
    bad = {"idea": "x", "model": "Claude Sonnet", "limit_amount": "0", "limit_unit": "money"}
    assert agora.post("/projects", data=bad).status_code == 400
