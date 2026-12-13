"""Requirement tests: an agent's screen - its conversation, ID card, setup and what it made."""

import asyncio

from helpers import a_council, agora, planned, req, start, work_tasks, worked  # noqa: F401


@req("G-01")
def test_G01_an_agent_opens_on_its_full_conversation_with_what_others_sent_it(agora):
    from agora import councils
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    agora.post(f"/councils/{council}/start")
    agora.quiet()
    builder, customer = councils.get(council)["members"]
    r = agora.get(f"/agents/{customer['id']}", follow_redirects=False)          # a council's member opens in its council
    assert r.headers["location"] == f"/councils/{council}?view=members&seat={customer['id']}"
    page = agora.get(f"/agents/{customer['id']}").text
    assert "Full prompt" in page and ">Model</a>" in page and "Customer" in page


@req("G-02")
def test_G02_the_id_card_shows_name_role_background_model_state_spend_waiting_and_kind(agora):
    step = planned(agora)
    card = agora.get(f"/agents/{step['tasks'][1]['agents'][0]['id']}?part=card").text
    for shown in ("Worker 1", "Works on Write the page", "Opus 5.5, medium effort", "Asks you", "$0.0", "Task agent"):
        assert shown in card
    assert 'title="1 waits on you"' in card


@req("G-03")
def test_G03_an_agent_that_starts_work_says_its_task_back_first(agora):
    from agora import store
    step = planned(agora)
    worker = step["tasks"][1]["agents"][0]
    said = store.latest_say_back(worker["id"])
    assert said.understood.startswith("I will do this: Write the page") and said.assumptions
    page = agora.get(f"/agents/{worker['id']}").text
    assert "said its part back" in page and "Assumed" in page and "Start the work" in page
    listener = agora.get("/agents/1").text
    assert "Flag" in listener


@req("G-04")
def test_G04_lines_of_the_latest_say_back_are_ticked_to_expand_or_comment(agora):
    start(agora)
    page = agora.get("/agents/1?part=live").text
    assert page.count('name="pick"') == 4 and "Expand ticked" in page and "Send comments" in page


@req("G-05")
def test_G05_a_question_shows_options_own_answer_and_suggest(agora):
    start(agora)
    page = agora.get("/agents/1").text
    assert "Who is it for first?" in page and "Customers" in page and "Or type your own answer" in page
    assert "Suggest an answer" in page
    assert "Customers first" in agora.post("/agents/1/suggest").text


@req("G-06")
def test_G06_a_request_to_add_an_agent_is_editable_and_waits(agora):
    from agora import store
    start(agora, idea="Returns portal [ask for an agent]")
    page = agora.get("/agents/1").text
    for shown in ("asks to add an agent", "Check what other shops do", 'name="name"', 'name="role"', 'name="model"',
                  "Provider: Claude", "Approve", "Decline"):
        assert shown in page
    request = list(store.requests_for(1).values())[0]
    agora.post(f"/requests/{request['id']}/approve", data={"name": "Scout", "role": "Looks around",
                                                          "background": "b", "model": "claude-opus-5-5"})
    assert store.get_agent(1)["council_id"] and store.get_agent(2)["council_id"] == store.get_agent(1)["council_id"]


@req("G-08")
def test_G08_the_send_box_writes_as_attaches_and_asks_for_a_diagram(agora):
    from agora import store, visuals
    start(agora)
    agora.post("/projects/1/understanding/agents", data={"name-0": "Lawyer", "role-0": "Checks the rules"})
    agora.quiet()
    page = agora.get("/agents/1").text
    assert "Write as" in page and "Attach material" in page and "Ask for a diagram" in page and "A suggested kind" in page
    agora.post("/agents/1/messages", data={"text": "We open at nine", "as_member": "2"})
    assert store.messages(1)[-2]["text"].startswith("(Written by the person, as Lawyer)")
    agora.post("/visuals/agent/1/ask", data={"text": "A flowchart of the booking"})
    assert visuals.stored("agent", 1)[0]["source"] == "You asked"


@req("G-09", "G-10", "G-11")
def test_G09_G10_G11_edit_restore_fork_change_one_agent_and_the_path_menu(agora):
    from agora import store
    start(agora)
    start(agora, idea="Another")
    other = len(store.messages(2))
    agora.post("/agents/1/messages", data={"text": "Customers"})
    agora.quiet()
    msgs = store.messages(1)
    page = agora.get("/agents/1").text
    assert page.count('<button class="mi">Edit</button>') == len(msgs) and page.count('<button class="mi">Fork</button>') == len(msgs)
    assert page.count('<button class="mi">Restore</button>') == len(msgs)                      # Edit, Restore and Fork, by those names
    agora.post(f"/messages/{msgs[2]['id']}/restore")
    assert store.get_agent(1)["draft"] == "Customers" and len(store.messages(1)) == 2
    assert len(store.messages(2)) == other                                    # the other agent is untouched
    agora.post(f"/messages/{msgs[1]['id']}/fork", data={"name": "Second try"})
    assert "Second try" in agora.get("/agents/1").text and "Main" in agora.get("/agents/1").text


@req("G-12")
def test_G12_pause_stop_resume_and_delete_one_agent_alone(agora):
    from agora import store
    step = planned(agora)
    one, two = step["tasks"][1]["agents"]
    agora.post(f"/run/agent/{one['id']}/pause")
    assert store.get_agent(one["id"])["run"] == "Paused" and store.get_agent(two["id"])["run"] == "Running"
    agora.post(f"/run/agent/{one['id']}/resume")
    agora.post(f"/run/agent/{one['id']}/stop")
    assert store.get_agent(two["id"])["run"] == "Running"
    agora.post(f"/delete/agent/{one['id']}", data={"confirm": "yes"})
    assert store.get_agent(one["id"]) is None and store.get_agent(two["id"])


@req("G-13")
def test_G13_setup_shows_the_prompt_and_a_change_goes_as_a_message(agora):
    from agora import store
    start(agora)
    page = agora.get("/agents/1").text
    assert ">Instructions</label>" in page and "You are an agent in the first step" in page
    agora.post("/agents/1/prompt", data={"prompt": "Be very brief."})
    agora.quiet()
    assert store.get_agent(1)["prompt"] == "Be very brief."
    assert "I changed your instructions. From now on:\n\nBe very brief." in [m["text"] for m in store.messages(1)]


@req("G-14")
def test_G14_setup_holds_model_effort_limit_and_the_model_changes_mid_conversation(agora):
    from agora import store
    start(agora)
    page = agora.get("/agents/1").text
    assert "</svg>Model</summary>" in page and ">Spend limit</label>" in page and "Provider" not in page.split("</svg>Model</summary>")[0][-50:]
    agora.post("/agents/1/settings", data={"model": "claude-old-1", "effort": "", "limit_amount": "", "limit_unit": "money"})
    assert store.get_agent(1)["model"] == "claude-old-1"


@req("G-15")
def test_G15_setup_lists_what_it_is_given_and_more_can_be_given(agora):
    start(agora)
    assert '<p class="grp">Material</p>' in agora.get("/agents/1").text
    agora.post("/agents/1/messages", data={"text": "See this", "links": "https://example.com/rules"},
               files=[("files", ("rules.txt", b"Be kind", "text/plain"))])
    page = agora.get("/agents/1").text
    assert "rules.txt" in page.split('<p class="grp">Material</p>')[1] and "https://example.com/rules" in page


@req("G-16")
def test_G16_what_it_made_shows_outputs_and_files_with_when_each_opens(agora):
    step = worked(agora)
    worker = work_tasks(step)[0]["subtasks"][0]["agent_id"]
    page = agora.get(f"/agents/{worker}").text
    made = page.split("What it made")[1].split("</details>")[0]
    assert "Wrote work/write-the-page.md." in made and 'href="/projects/1/open/work/write-the-page.md"' in made
    assert "20" in made                                                         # when
    assert "Wrote</span>" in page and "Ran</span> <code>ls work</code>" in page


@req("G-17")
def test_G17_the_conversation_as_a_tree_points_open_it_forks_are_lines(agora):
    from agora import store
    start(agora)
    agora.post("/agents/1/messages", data={"text": "Customers"})
    agora.quiet()
    agora.post(f"/messages/{store.messages(1)[0]['id']}/fork", data={"name": "Other"})
    page = agora.get("/visuals/agent/1").text
    assert "<h2>Conversation tree</h2>" in page and "Main" in page and "Other" in page
    assert 'href="/agents/1#m' in page


@req("N-08")
def test_N08_an_agent_cannot_steer_another_only_the_owner_writes_as_a_member(agora):
    from agora import councils, prompts
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    found = councils.get(council)
    assert "tell another member what to say" in councils.brief(found, found["members"][0])
    assert "Nobody tells you what to say" in prompts.system("member")
    agora.post(f"/councils/{council}/start")
    agora.quiet()
    assert all(t["sender"] in ("agent", "moderator", "agora") and t["as_agent"] is None for t in councils.talk(council))
    assert agora.post("/agents/2/messages", data={"text": "x", "as_member": "1"}).status_code == 400


@req("N-24")
def test_N24_a_limit_on_agents_at_once_is_shown_and_the_rest_queue(agora, monkeypatch):
    from agora import providers, runner, store
    store.set_setting("agents_at_once", 1)

    class Slow(providers.StandIn):
        async def complete(self, *a, **k):
            await asyncio.sleep(1)
            return await super().complete(*a, **k)

    monkeypatch.setattr(providers, "get", lambda *a: Slow())
    agora.post("/models/refresh")
    for idea in ("One", "Two"):
        agora.post("/projects", data={"idea": idea, "model": "claude-opus-5-5", "limit_amount": "5"})
    states = agora.portal.call(lambda: asyncio.sleep(0.1, result=[store.get_agent(1)["state"], store.get_agent(2)["state"]]))
    assert "Queued" in states
    assert "At most 1 agent may work at once" in agora.get(f"/agents/{2 if states[1] == 'Queued' else 1}").text
    assert "At most <b>1</b>" in agora.get("/settings").text
    agora.quiet()
    assert {store.get_agent(1)["state"], store.get_agent(2)["state"]} == {"Asks you"}


@req("N-34", "G-06")
def test_N34_G06_the_agent_page_keeps_its_two_columns_and_every_id_once(agora):
    """What a turn cost sits inside the message's body: the message is a picture and a body side by side,
    and a third piece between them squeezed the words into the picture's column."""
    import re
    start(agora, idea="Returns portal [ask for an agent]")
    page = agora.get("/agents/1").text
    turn = page.split('<div class="turn ')[2]                                  # the agent's first message
    assert turn.index('class="rm msgm"') < turn.index('class="av"') < turn.index('<div class="body">') < turn.index('class="rm cost"')
    for one in re.findall(r'<div class="turn [^>]*>(.*?)<div class="body">', page, flags=re.S):
        assert "cost" not in one                                               # nothing but the menu and the picture before the body
    ids = re.findall(r'\sid="([^"]+)"', page)
    twice = sorted({i for i in ids if ids.count(i) > 1})
    assert not twice, twice                                                    # the request's effort box has an id of its own
    request = list(__import__("agora").store.requests_for(1).values())[0]
    box = agora.get(f"/settings/fields?model=claude-opus-5-5&eid=rq-eff-{request['id']}").text
    assert f'id="rq-eff-{request["id"]}"' in box and f'for="rq-eff-{request["id"]}"' in box
    assert 'id="effort"' in agora.get("/settings/fields?model=claude-opus-5-5").text
