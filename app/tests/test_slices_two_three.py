"""Slices 2 and 3: settings and spend, and Understanding complete.

The stand-in agent answers; nothing here calls a model or the web.
"""

import asyncio
import json
import subprocess
from pathlib import Path

import pytest

from test_slice_zero import agora, fake_models, start  # noqa: F401  (the fixture and helpers)


def settle(client):
    client.quiet()


# ---------- prices and spend

def test_prices_come_from_the_fetched_list_and_an_edit_stays(agora):
    from agora import store
    agora.post("/models/refresh")
    assert store.price_of("claude-opus-5-5") == (4.0, 20.0)
    assert store.price_of("claude-old-1") == (0.0, 0.0)         # no price given: nothing counted
    agora.post("/settings/prices", data={"in-claude-opus-5-5": "5", "out-claude-opus-5-5": "25"})
    agora.post("/models/refresh")                                   # a refresh leaves the owner's price
    assert store.price_of("claude-opus-5-5") == (5.0, 25.0)
    assert "set by you" in agora.get("/settings").text


def test_spend_is_tokens_times_the_price_table(agora):
    from agora import store
    start(agora)
    agent = store.get_agent(1)
    assert agent["spent_tokens"] > 0
    project = store.get_project(1)
    assert project["spent_tokens"] == agent["spent_tokens"]
    assert 0 < project["spent_money"] < 0.05                          # stand-in tokens at $4/$20 per million


def test_the_money_of_a_reply_prices_the_cache_as_anthropic_does():
    from agora.providers import Reply
    reply = Reply(text="", tokens_in=1_000_000, tokens_out=1_000_000, cache_write=1_000_000, cache_read=1_000_000)
    assert reply.tokens == 4_000_000
    assert reply.money(4, 20) == pytest.approx(4 + 20 + 5 + 0.4)


# ---------- limits

def test_an_agents_own_limit_holds_it_after_the_call_that_reached_it(agora):
    from agora import store
    agora.post("/models/refresh")
    made = store.create_project("A returns portal", "claude-opus-5-5", 20, "money")
    store.save_settings("agent", made["agent_id"], 1, "tokens", "claude-opus-5-5", "medium")
    from agora import runner
    agora.portal.call(lambda: asyncio.sleep(0))
    agora.portal.call(_start, runner, made["agent_id"])
    settle(agora)
    agent = store.get_agent(1)
    assert agent["run"] == "Paused" and agent["paused_reason"] == "limit reached"
    page = agora.get("/agents/1").text
    assert "Limit reached" in page and "/agents/1" in page
    # a reply resumes it, but the limit holds it again before any call starts
    before = len(store.messages(1))
    agora.post("/agents/1/messages", data={"text": "Customers"})
    settle(agora)
    assert len(store.messages(1)) == before + 1                    # only the reply, no answer
    assert store.get_agent(1)["paused_reason"] == "limit reached"
    # raise the limit, resume: it answers
    agora.post("/agents/1/settings", data={"model": "claude-opus-5-5", "effort": "medium",
                                           "limit_amount": "1000000", "limit_unit": "tokens"})
    agora.post("/run/agent/1/resume", data={"back": "/"})
    settle(agora)
    assert store.messages(1)[-1]["sender"] == "agent"


async def _start(runner, agent_id):
    runner.start_turn(agent_id)


def test_a_step_limit_pauses_the_step_and_shows_why(agora):
    from agora import store
    start(agora)
    agora.post("/settings/step/1", data={"limit_amount": "1", "limit_unit": "tokens"})
    agora.post("/agents/1/messages", data={"text": "Customers"})
    settle(agora)
    step = store.project_tree(1)["steps"][0]
    assert step["run"] == "Paused" and step["paused_reason"] == "limit reached"
    assert "limit reached" in agora.get("/projects/1/steps/1", params={"part": "now"}).text
    assert "of 1 token<" in agora.get("/projects/1/steps/1", params={"part": "bar"}).text
    assert "Step 1, limit reached" in agora.get("/projects/1", params={"part": "live"}).text


def test_a_project_limit_counts_everything_below_it(agora):
    from agora import store
    start(agora)
    agora.post("/settings/project/1", data={"name": "Returns", "limit_amount": "1", "limit_unit": "tokens",
                                            "model": "claude-opus-5-5", "effort": "medium"})
    agora.post("/agents/1/messages", data={"text": "Customers"})
    settle(agora)
    project = store.get_project(1)
    assert project["state"] == "Paused" and project["paused_reason"] == "limit reached"
    assert project["name"] == "Returns"
    assert "Limit reached" in agora.get("/").text


# ---------- settings

def test_settings_pages_open_from_the_three_dot_button_and_row_menus(agora):
    start(agora)
    assert "/settings/project/1" in agora.get("/projects/1", params={"part": "bar"}).text
    assert "/settings/step/1" in agora.get("/projects/1").text                 # step row menu
    assert "/settings/task/2" in agora.get("/projects/1/steps/1").text         # task row menu
    for url in ("/settings/project/1", "/settings/step/1", "/settings/task/2"):
        page = agora.get(url)
        assert page.status_code == 200 and "Save settings" in page.text, url
    assert "As step 1" in agora.get("/settings/task/2").text or "As the project" in agora.get("/settings/task/2").text


def test_settings_refuse_what_cannot_be(agora):
    start(agora)
    bad = [("/settings/project/1", {"limit_amount": "", "model": "claude-opus-5-5"}),
           ("/settings/project/1", {"limit_amount": "5", "model": ""}),
           ("/settings/step/1", {"model": "claude-opus-5-5", "effort": "huge"}),
           ("/settings/step/1", {"model": "claude-not-listed"}),
           ("/settings/task/2", {"limit_amount": "-3"}),
           ("/settings/task/2", {"limit_unit": "yen", "limit_amount": "3"})]
    for url, data in bad:
        assert agora.post(url, data=data).status_code == 400, (url, data)
    assert agora.get("/settings/agent/1").status_code == 404           # an agent's settings are on its ID card


def test_new_agents_start_with_the_nearest_model_set(agora):
    from agora import store
    start(agora)
    assert store.starting_model(2) == ("claude-opus-5-5", "medium")
    agora.post("/settings/step/1", data={"model": "claude-old-1"})
    assert store.starting_model(2) == ("claude-old-1", None)
    agora.post("/settings/task/2", data={"model": "claude-opus-5-5", "effort": "max"})
    assert store.starting_model(2) == ("claude-opus-5-5", "max")


def test_effort_box_offers_only_the_models_levels(agora):
    agora.post("/models/refresh")
    box = agora.get("/settings/fields", params={"model": "claude-opus-5-5", "effort": "high"}).text
    assert '<option value="high" selected' in box and "xhigh" in box
    box = agora.get("/settings/fields", params={"model": "claude-old-1"}).text
    assert "not offered" in box


def test_a_changed_model_is_used_from_the_next_answer(agora, monkeypatch):
    from agora import providers, store
    start(agora)
    used = []

    class Watch(providers.StandIn):
        async def complete(self, system, messages, model, effort=None, **given):
            used.append((model, effort))
            return await super().complete(system, messages, model, effort, **given)

    monkeypatch.setattr(providers, "get", lambda: Watch())
    agora.post("/agents/1/settings", data={"model": "claude-old-1", "effort": ""})
    agora.post("/agents/1/messages", data={"text": "Customers"})
    settle(agora)
    assert used[-1] == ("claude-old-1", None)
    assert "Old 1" in agora.get("/agents/1", params={"part": "card"}).text


# ---------- your Claude plan's usage

def test_plan_usage_rows_are_read_from_either_shape():
    from agora.providers import read_plan_usage
    new = read_plan_usage({"rate_limits_available": True, "subscription_type": "max", "rate_limits": {"limits": [
        {"kind": "session", "group": "session", "percent": 41, "resets_at": "2026-12-09T22:00:00Z", "severity": "normal", "is_active": True},
        {"kind": "weekly_all", "group": "weekly", "percent": 12, "resets_at": None, "severity": "normal", "is_active": False},
        {"kind": "weekly_scoped", "group": "weekly", "percent": 88, "resets_at": None, "severity": "warning",
         "scope": {"model": {"display_name": "Fable"}}, "is_active": False}]}})
    assert [r["label"] for r in new["rows"]] == ["5-hour window", "Weekly, all models", "Weekly, Fable"]
    assert new["available"] and new["plan"] == "max"
    old = read_plan_usage({"rate_limits_available": True, "rate_limits": {
        "five_hour": {"utilization": 30, "resets_at": "x"}, "seven_day_fable": {"utilization": 5, "resets_at": "y"}}})
    assert [r["label"] for r in old["rows"]] == ["5-hour window", "Weekly, Fable"]
    assert not read_plan_usage({"rate_limits_available": False, "rate_limits": None})["available"]


def test_settings_for_all_projects_shows_the_plan_usage(agora, monkeypatch):
    from agora import providers

    async def usage():
        return providers.read_plan_usage({"rate_limits_available": True, "rate_limits": {"limits": [
            {"kind": "weekly_scoped", "percent": 64, "resets_at": "2026-12-12T08:00:00Z", "severity": "normal",
             "scope": {"model": {"display_name": "Fable"}}}]}})

    monkeypatch.setattr(providers, "plan_usage", usage)
    assert "Your Claude plan" in agora.get("/settings").text
    rows = agora.post("/settings/usage").text
    assert "Weekly, Fable" in rows and "64%" in rows and "resets 2026-12-12 08:00" in rows


# ---------- material, and what the agent looked up

def start_with_material(client, idea="A returns portal", files=None, links="https://example.com/policy"):
    client.post("/models/refresh")
    files = files or [("files", ("rules.txt", b"Returns within 30 days.", "text/plain"))]
    response = client.post("/projects", data={"idea": idea, "model": "claude-opus-5-5", "effort": "medium",
                                              "limit_amount": "20", "limit_unit": "money", "links": links},
                           files=files, follow_redirects=False)
    assert response.status_code == 303
    client.quiet()


def test_attached_material_is_saved_committed_and_given_to_the_agent(agora):
    from agora import store
    start_with_material(agora)
    folder = Path(store.get_project(1)["folder"])
    assert (folder / "material/rules.txt").read_text() == "Returns within 30 days."
    log = subprocess.run(["git", "log", "--oneline"], cwd=folder, capture_output=True, text=True).stdout
    assert "Attach the material" in log
    first = store.messages(1)[0]["text"]
    assert "- material/rules.txt" in first and "- https://example.com/policy" in first
    assert [m["kind"] for m in store.material(1)] == ["file", "link"]


def test_what_the_agent_looked_up_is_linked_and_opens(agora):
    from agora import store
    start_with_material(agora)
    assert store.messages(1)[1]["looked_up"] == [{"kind": "file", "label": "material/rules.txt",
                                                  "target": "material/rules.txt"}]
    page = agora.get("/agents/1").text
    assert "Looked up:" in page and 'href="/projects/1/files/material/rules.txt"' in page
    assert agora.get("/projects/1/files/material/rules.txt").text == "Returns within 30 days."
    for sneaky in (".git/config", "material/none.txt", "%2E%2E/%2E%2E/agora.sqlite"):
        assert agora.get(f"/projects/1/files/{sneaky}").status_code == 404, sneaky
    assert store.material_file(1, "../../agora.sqlite") is None
    assert store.material_file(1, "/etc/passwd") is None


def test_material_can_be_attached_later_from_the_send_box(agora):
    from agora import store
    start(agora)
    agora.post("/agents/1/messages", data={"text": "Here is more.", "links": "https://example.com/faq\nnot a link"},
               files=[("files", ("faq.md", b"# FAQ", "text/markdown"))])
    settle(agora)
    sent = [m for m in store.messages(1) if m["sender"] == "owner"][-1]["text"]
    assert sent.startswith("Here is more.") and "- material/faq.md" in sent
    assert "- https://example.com/faq" in sent and "not a link" not in sent


def test_the_agent_may_look_but_never_change(monkeypatch):
    from agora import providers
    seen = {}

    async def fake_query(prompt, options):
        seen["options"] = options
        from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock, ToolUseBlock
        yield AssistantMessage(content=[ToolUseBlock(id="1", name="Read", input={"file_path": "/p/material/a.txt"}),
                                        ToolUseBlock(id="2", name="Read", input={"file_path": "/etc/passwd"}),
                                        ToolUseBlock(id="3", name="WebSearch", input={"query": "return rules"}),
                                        ToolUseBlock(id="4", name="WebFetch", input={"url": "https://x.test/a"})],
                               model="m")
        yield ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False, num_turns=2,
                            session_id="s", usage={"input_tokens": 10, "output_tokens": 5,
                                                   "cache_read_input_tokens": 100}, result='{"understood": "x"}')

    import claude_agent_sdk
    monkeypatch.setattr(claude_agent_sdk, "query", fake_query)
    reply = asyncio.run(providers.ClaudePlan().complete("sys", [{"sender": "owner", "text": "hi"}], "m",
                                                        folder="/p", look=True))
    options = seen["options"]
    assert set(options.allowed_tools) == {"Read", "Glob", "Grep", "WebSearch", "WebFetch"}
    assert {"Bash", "Write", "Edit"} <= set(options.disallowed_tools) and options.cwd == "/p"
    assert [i["label"] for i in reply.looked_up] == ["material/a.txt", "return rules", "https://x.test/a"]
    assert reply.text == '{"understood": "x"}' and reply.tokens == 115


# ---------- Comment, Expand, Suggest an answer

def test_comment_on_one_line_brings_a_new_say_back(agora):
    from agora import say_back, store
    start(agora)
    agora.post("/agents/1/messages", data={"kind": "comment", "line": "A first version is wanted soon.",
                                           "text": "No rush; quality first."})
    settle(agora)
    sent = store.messages(1)[-2]
    assert sent["kind"] == "comment" and sent["text"].startswith(f"{say_back.COMMENT} “A first version")
    assert store.latest_say_back(1).understood.startswith("You want this")
    assert "commented on one line" in agora.get("/agents/1").text


def test_expand_explains_one_line_and_keeps_the_say_back(agora):
    from agora import store
    start(agora)
    agora.post("/agents/1/messages", data={"kind": "expand", "line": "A first version is wanted soon."})
    settle(agora)
    last = store.messages(1)[-1]
    assert last["kind"] == "expand"
    assert store.latest_say_back(1).question == "Who is it for first?"      # the say-back still stands
    page = agora.get("/agents/1").text
    assert "explains one line" in page and "More on this" in page


def test_each_line_of_the_latest_say_back_has_comment_and_expand(agora):
    start(agora)
    page = agora.get("/agents/1", params={"part": "live"}).text
    assert page.count("<summary>Comment</summary>") == 4               # understood, 2 assumed, 1 flag
    assert page.count(">Expand</button>") == 4


def test_suggest_an_answer_fills_the_send_box_and_adds_nothing_to_the_conversation(agora):
    from agora import store
    start(agora)
    before, spent = len(store.messages(1)), store.get_agent(1)["spent_tokens"]
    box = agora.post("/agents/1/suggest").text
    assert "Customers first, then my own team." in box and "A suggested answer" in box
    assert len(store.messages(1)) == before and store.get_agent(1)["spent_tokens"] > spent
    assert "Suggest an answer" in agora.get("/agents/1").text


def test_bad_messages_are_refused(agora):
    start(agora)
    assert agora.post("/agents/1/messages", data={"kind": "comment", "line": "x"}).status_code == 400
    assert agora.post("/agents/1/messages", data={"kind": "expand"}).status_code == 400
    assert agora.post("/agents/1/messages", data={"kind": "shout", "text": "x"}).status_code == 400


# ---------- an agent asks to add an agent

def start_asking(client):
    start(client, idea="A returns portal [ask for an agent]")


def test_a_request_shows_job_reason_and_an_editable_setup(agora):
    from agora import store
    start_asking(agora)
    asked = store.requests_for(1)
    assert len(asked) == 1 and list(asked.values())[0]["state"] == "Waiting"
    page = agora.get("/agents/1").text
    assert "asks to add an agent" in page and "Check what other shops do for returns" in page
    assert 'value="Scout"' in page and "/requests/1/approve" in page and "/requests/1/decline" in page


def test_approving_creates_a_council_of_the_two_in_the_task(agora):
    from agora import store
    start_asking(agora)
    response = agora.post("/requests/1/approve", data={"name": "Scout", "role": "Looks at other shops",
                                                       "background": "Ran support", "model": "claude-old-1",
                                                       "effort": ""}, follow_redirects=False)
    assert response.status_code == 303
    settle(agora)
    scout = store.get_agent(2)
    assert scout["name"] == "Scout" and scout["model"] == "claude-old-1" and scout["task_id"] == 2
    assert scout["council_id"] == store.get_agent(1)["council_id"] == 1
    assert "You join to help with this: Check what other shops do" in store.messages(2)[0]["text"]
    assert store.latest_say_back(2) is not None                         # it said the idea back first
    council = store.council(1)
    assert council["comparison"] == {"shared": ["It is a returns portal for customers."],
                                     "differ": ["Whether a photo is needed for every return."]}
    step = agora.get("/projects/1/steps/1").text
    assert "Listener and Scout" in step and "1</b> shared" in step and "1</b> differ" in step
    assert "Listener and Scout" in agora.get("/agents/2", params={"part": "tree"}).text
    assert "Approved: Scout joined" in agora.get("/agents/1").text


def test_declining_lets_the_agent_go_on_alone(agora):
    from agora import store
    start_asking(agora)
    agora.post("/requests/1/decline", data={})
    assert store.get_request(1)["state"] == "Declined"
    assert len(store.project_tree(1)["steps"][0]["agents"]) == 1
    assert "goes on alone" in agora.get("/agents/1").text
    assert agora.post("/requests/1/approve", data={"name": "x", "role": "y", "model": "claude-opus-5-5"}).status_code == 404


def test_approving_refuses_a_setup_that_cannot_be(agora):
    start_asking(agora)
    base = {"name": "Scout", "role": "r", "model": "claude-opus-5-5", "effort": "medium"}
    for change in ({"model": "nope"}, {"effort": "huge"}, {"name": " "}):
        assert agora.post("/requests/1/approve", data={**base, **change}).status_code == 400, change


def test_confirming_with_a_council_saves_both_conversations_and_the_comparison(agora):
    from agora import store
    start_asking(agora)
    agora.post("/requests/1/approve", data={"name": "Scout", "role": "r", "model": "claude-opus-5-5", "effort": ""})
    settle(agora)
    agora.post("/projects/1/steps/1/confirm")
    discussion = (Path(store.get_project(1)["folder"]) / "docs/understanding-discussion.md").read_text()
    assert "## The conversation with Listener" in discussion and "## The conversation with Scout" in discussion
    assert "what they share and where they differ" in discussion
    assert "Whether a photo is needed" in discussion
