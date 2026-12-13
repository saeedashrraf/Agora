"""Slice 1: the frame (tree, top bar, project screen) and Pause, Stop, Resume.

The stand-in agent answers here; a slow stand-in holds a call in flight so
Pause and Stop can be tried on it. No model is called.
"""

import asyncio

import pytest

from test_slice_zero import agora, fake_models, start  # noqa: F401  (the fixture and helpers)


class Slow:
    """A stand-in whose answer takes a while, so a call is in flight."""

    def __init__(self, seconds):
        self.seconds = seconds

    async def complete(self, system, messages, model, effort=None, **given):
        from agora import providers
        await asyncio.sleep(self.seconds)
        return await providers.StandIn().complete(system, messages, model, effort, **given)


def go(client, level, level_id, action, back="/"):
    response = client.post(f"/run/{level}/{level_id}/{action}", data={"back": back},
                           follow_redirects=False)
    assert response.status_code == 303
    return response


def in_flight(client, monkeypatch, seconds):
    """Start a project whose first call is still running."""
    from agora import providers, runner
    monkeypatch.setattr(providers, "get", lambda *a: Slow(seconds))
    client.post("/models/refresh")
    client.post("/projects", data={"idea": "A booking page", "model": "claude-opus-5-5",
                                   "effort": "medium", "limit_amount": "20", "limit_unit": "money"})
    assert any(not t.done() for t in runner._turns.values())


# ---------- the frame

def test_project_screen_shows_the_steps_card(agora):
    start(agora)
    page = agora.get("/projects/1").text
    assert "Steps" in page and "Understanding" in page and "Step 1, running" in page
    assert "1 agent" in page and page.count("1 waits on you") == 1  # the step's own count, written once
    assert 'class="pill"' not in page                              # no total on the card


def test_tree_is_on_project_screens_and_not_on_all_projects(agora):
    start(agora)
    for url in ("/projects/1", "/projects/1/steps/1", "/agents/1"):
        assert 'class="tree"' in agora.get(url).text, url
    for url in ("/", "/projects/new"):
        assert 'class="tree"' not in agora.get(url).text, url


def test_tree_shows_tasks_and_agents_of_the_open_step_with_counts(agora):
    start(agora)
    tree = agora.get("/projects/1/steps/1", params={"part": "tree"}).text
    assert "Read the material" in tree and "Say the idea back" in tree and "Listener" in tree
    assert tree.count('class="n"') >= 3          # project, step, task, agent each show the count
    on_project = agora.get("/projects/1", params={"part": "tree"}).text
    assert "Listener" not in on_project          # no step open on the project screen


def test_top_bar_has_up_path_spend_and_run_buttons(agora):
    start(agora)
    bar = agora.get("/agents/1", params={"part": "bar"}).text
    assert 'href="/projects/1/steps/1"' in bar and 'aria-label="One level up"' in bar
    assert "All projects" in bar and "Step 1" in bar and "Listener" in bar
    assert __import__("re").search(r"\$\d+\.\d\d", bar) and "Pause agent" in bar and "Stop agent" in bar


def test_all_projects_row_has_state_waiting_spend_and_a_run_menu(agora):
    start(agora)
    page = agora.get("/").text
    assert "Running" in page and "of $20" in page and 'class="count"' in page
    assert "/run/project/1/pause" in page and "/run/project/1/stop" in page


def test_rows_of_steps_and_tasks_have_a_run_menu(agora):
    start(agora)
    assert "/run/step/1/pause" in agora.get("/projects/1").text
    step = agora.get("/projects/1/steps/1").text
    assert "/run/task/2/pause" in step and "/run/task/2/stop" in step


def test_a_failed_agent_shows_a_red_mark_in_the_tree(agora, monkeypatch):
    from agora import providers

    class Broken:
        async def complete(self, system, messages, model, effort=None, **given):
            raise providers.ProviderError("not signed in")

    monkeypatch.setattr(providers, "get", lambda *a: Broken())
    start(agora)
    assert 'class="fail"' in agora.get("/projects/1/steps/1", params={"part": "tree"}).text


# ---------- pause, stop, resume

def test_pause_lets_the_call_in_flight_finish_and_keeps_its_answer(agora, monkeypatch):
    from agora import store
    in_flight(agora, monkeypatch, 0.3)
    go(agora, "project", 1, "pause")
    agora.quiet()
    assert [m["sender"] for m in store.messages(1)] == ["owner", "agent"]
    assert store.get_agent(1)["run"] == "Paused"
    assert store.get_project(1)["state"] == "Paused"
    assert "Paused" in agora.get("/").text and "Resume" in agora.get("/").text


def test_stop_throws_the_call_away_and_puts_the_message_back_in_the_send_box(agora, monkeypatch):
    from agora import store
    in_flight(agora, monkeypatch, 30)
    go(agora, "agent", 1, "stop")
    agora.quiet()
    assert store.messages(1) == []                              # no trace in the conversation
    agent = store.get_agent(1)
    assert agent["run"] == "Stopped" and "A booking page" in agent["draft"]
    page = agora.get("/agents/1").text
    assert '>Here is my idea' in page and "cancelled" not in page.lower()
    assert "Stopped" in page


def test_a_reply_to_a_stopped_agent_resumes_it_and_the_levels_above(agora, monkeypatch):
    from agora import providers, store
    in_flight(agora, monkeypatch, 30)
    go(agora, "project", 1, "stop")
    agora.quiet()
    assert store.get_project(1)["state"] == "Stopped"
    monkeypatch.setattr(providers, "get", lambda *a: providers.StandIn())
    agora.post("/agents/1/messages", data={"text": "A booking page for my barber shop"})
    agora.quiet()
    agent = store.get_agent(1)
    assert agent["run"] == "Running" and agent["draft"] is None and agent["state"] == "Asks you"
    assert store.get_project(1)["state"] == "Running"


def test_resume_answers_what_was_left_unanswered(agora, monkeypatch):
    from agora import providers, store
    start(agora)
    go(agora, "step", 1, "pause")
    store.add_message(1, "owner", "Customers")                 # left unanswered while paused
    go(agora, "step", 1, "resume")
    agora.quiet()
    assert store.messages(1)[-1]["sender"] == "agent"
    assert store.get_agent(1)["run"] == "Running"


def test_pause_and_stop_act_on_everything_inside(agora):
    from agora import store
    start(agora)
    go(agora, "project", 1, "pause")
    tree = store.project_tree(1)
    assert all(s["run"] == "Paused" for s in tree["steps"])
    assert all(t["run"] == "Paused" for t in tree["steps"][0]["tasks"])
    assert store.get_agent(1)["run"] == "Paused"
    go(agora, "project", 1, "resume")
    assert store.get_agent(1)["run"] == "Running" and store.get_project(1)["state"] == "Running"


def test_no_new_call_starts_while_paused(agora):
    from agora import runner, store
    start(agora)
    go(agora, "agent", 1, "pause")
    runner.start_turn(1)
    assert store.get_agent(1)["state"] == "Asks you"           # nothing started


def test_after_a_restart_a_paused_agent_waits_for_resume(agora):
    from agora import store
    store.create_project("An idea", "claude-opus-5-5", 20, "money")
    store.set_run("agent", 1, "Paused")                         # cut off mid call, paused
    assert store.thinking_agents() == []
    assert store.get_agent(1)["state"] == "Idle"


def test_bad_run_actions_are_refused(agora):
    start(agora)
    assert agora.post("/run/project/1/explode", data={"back": "/"}).status_code == 404
    assert agora.post("/run/planet/1/pause", data={"back": "/"}).status_code == 404
    assert agora.post("/run/project/99/pause", data={"back": "/"}).status_code == 404
    response = go(agora, "project", 1, "pause", back="https://elsewhere.example")
    assert response.headers["location"] == "/"                # only back to Agora's own pages


def test_picking_a_suggested_answer_resumes_a_paused_or_stopped_agent(agora):
    from agora import store
    for action in ("pause", "stop"):
        agora.post("/agents/1/messages", data={"text": "x"}) if action == "stop" else start(agora)
        agora.quiet()
        go(agora, "agent", 1, action)
        live = agora.get("/agents/1", params={"part": "live"}).text
        assert "picking an answer resumes" in live
        agora.post("/agents/1/messages", data={"text": "Customers"})   # what an option button posts
        agora.quiet()
        assert store.get_agent(1)["run"] == "Running", action
        assert store.messages(1)[-1]["sender"] == "agent", action


def test_the_status_line_and_id_card_follow_the_state(agora):
    start(agora)
    go(agora, "agent", 1, "pause")
    assert "paused" in agora.get("/agents/1", params={"part": "now"}).text
    assert "Paused" in agora.get("/agents/1", params={"part": "card"}).text
    go(agora, "agent", 1, "resume")
    assert "asks you" in agora.get("/agents/1", params={"part": "now"}).text
    assert "Asks you" in agora.get("/agents/1", params={"part": "card"}).text
    assert "Step 1, running" in agora.get("/projects/1/steps/1", params={"part": "now"}).text
    assert "Project, running" in agora.get("/projects/1", params={"part": "now"}).text
