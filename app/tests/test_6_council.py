"""Requirement tests: councils - calling one, its setup, its discussion and its outcome."""

import json

from helpers import a_council, agora, location, planned, req, start  # noqa: F401


def running(agora):
    """A council in step 2 that ran until no member had anything to add (two
    turns in round 1, two passes in round 2) and now waits for the owner. Returns its id."""
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    agora.post(f"/councils/{council}/start")
    agora.quiet()
    return council


def ended(agora):
    """A council the owner ended once no member had anything to add. Returns its id."""
    council = running(agora)
    agora.post(f"/councils/{council}/end")
    return council


def asking(agora, moderator=False):
    """A council whose first round waits on the owner: Builder asked a question,
    Customer's turn is written but not posted. Returns its id."""
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"], question="Which day to launch? [ask Builder]")
    if moderator:
        agora.post(f"/councils/{council}/moderator")
    agora.post(f"/councils/{council}/start")
    agora.quiet()
    return council


@req("S-05")
def test_S05_the_owner_adds_one_or_more_agents_to_understanding(agora):
    from agora import store
    start(agora)
    assert "Add agents" in agora.get("/projects/1/steps/1").text
    agora.post("/projects/1/understanding/agents", data={"name-0": "Lawyer", "role-0": "Checks the rules",
                                                         "name-1": "Coach", "role-1": "Thinks of the staff"})
    agora.quiet()
    names = [a["name"] for t in store.get_step(1, 1)["tasks"] for a in t["agents"]]
    assert {"Listener", "Lawyer", "Coach"} <= set(names)
    assert store.latest_say_back(store.get_step(1, 1)["tasks"][1]["agents"][1]["id"]) is not None


@req("S-06")
def test_S06_joining_agents_form_a_council_showing_say_backs_and_shared_and_differ(agora):
    from agora import store
    start(agora)
    agora.post("/projects/1/understanding/agents", data={"name-0": "Lawyer", "role-0": "Checks the rules"})
    agora.quiet()
    page = agora.get("/projects/1/steps/1").text
    assert "Listener and Lawyer" in page and "1</b> shared" in page and "1</b> differ" in page
    assert store.get_agent(1)["council_id"] == store.get_agent(2)["council_id"]


@req("S-06", "G-06")
def test_S06_G06_a_council_of_agents_that_joined_shows_what_they_share_and_cannot_start_without_a_conversation(agora):
    from agora import councils, store
    start(agora)
    agora.post("/projects/1/understanding/agents", data={"name-0": "Lawyer", "role-0": "Checks the rules"})
    agora.quiet()
    council = store.get_agent(1)["council_id"]
    page = agora.get(f"/councils/{council}").text
    assert "<h2>Comparison</h2>" in page and 'id="compare"' in page
    assert "No conversation yet, so no member hears another." in page and "Add conversation" in page
    assert "Add a seat first" not in page and "hears no one" not in page and ">None<" not in page      # no way named "None"
    assert councils.get(council)["way"] == "Discussion"
    r = agora.post(f"/councils/{council}/start")
    assert r.status_code == 409 and "Add a conversation with its members first" in r.text
    assert councils.get(council)["state"] == "Setup"                          # it did not start with no one to hear
    step = agora.get("/projects/1/steps/1").text
    assert f'href="/councils/{council}">Listener and Lawyer<small>' in step     # the row names it;
    assert "Listener and Lawyer</a></h2>" not in step and "1</b> shared" in step   # the card under it does not name it again
    assert "Question: None was set. Go by what the person writes" in councils.full_prompt(councils.get(council), store.get_agent(1))


@req("F-02", "S-11")
def test_F02_a_councils_seats_and_its_lead_in_are_not_repeated_in_lists(agora):
    step = planned(agora)
    task = step["tasks"][1]
    a_council(agora, task["id"], question="Which day to launch?")
    a_council(agora, task["id"], question="Which colour?")
    page = agora.get("/projects/1/steps/2").text
    row = page.split(f'class="name" href="/tasks/{task["id"]}">')[1].split("</a>")[0]
    assert "Worker 1, Worker 2, 2 councils" in " ".join(row.split()) and "Builder" not in row     # a council's seats count with it
    assert ">Which day to launch?<small>2 members" in page and ">Council: Which day to launch?<small>" not in page
    tree = agora.get("/projects/1/steps/2?part=tree").text
    assert "<span>Which day to launch?</span>" in tree and "Council: " not in tree
    assert "<h1>Council: Which day to launch?</h1>" in agora.get("/councils/1").text              # its own page keeps the full name


@req("S-11")
def test_S11_call_a_council_asks_the_question_and_files_then_suggests_seats_and_way(agora):
    step = planned(agora)
    page = agora.get("/projects/1/steps/2").text
    assert "Call a council" in page and 'name="question"' in page and 'name="files"' in page
    council = a_council(agora, step["tasks"][1]["id"])
    setup = agora.get(f"/councils/{council}").text
    assert "Builder" in setup and "Customer" in setup and "Discussion" in setup
    assert "Agora recommends it" in agora.get(f"/councils/{council}?view=setup&sub=way").text


@req("G-07", "CL-31")
def test_G07_CL31_an_agents_request_to_call_a_council_waits_for_approval(agora):
    from agora import councils, say_back, store
    step = planned(agora)
    worker = step["tasks"][1]["agents"][0]
    message = store.add_message(worker["id"], "agent", '{"understood": "x"}')
    asked = store.create_request(worker["id"], message, say_back.Request(job="Which database?", reason="Two are fine"),
                                 kind="call council")
    page = agora.get(f"/agents/{worker['id']}").text
    assert "asks to call a council" in page and "Which database?" in page and "Two are fine" in page
    assert store.councils_in("task", step["tasks"][1]["id"]) == []
    r = agora.post(f"/council-requests/{asked}", data={"decision": "approve"}, follow_redirects=False)
    council = int(location(r).split("/")[2].split("?")[0])
    assert councils.get(council)["question"] == "Which database?" and councils.get(council)["state"] == "Setup"


@req("CL-01", "CL-02")
def test_CL01_CL02_three_tabs_setup_discussion_outcome_and_setup_shows_one_part_at_a_time(agora):
    council = asking(agora)
    page = agora.get(f"/councils/{council}").text
    tabs = page.split('class="ctabs"')[1].split("</nav>")[0]
    assert "?view=setup" in tabs and "?view=discussion" in tabs and "?view=outcome" in tabs
    assert [t in tabs for t in (">Setup</a>", ">Discussion<", ">Result</a>", "Outcome")] == [True, True, True, False]   # one term: Result
    assert '<span class="count" title="1 wait on you">1</span>' in tabs               # what waits on the owner
    parts = page.split('class="subtabs"')[1].split("</nav>")[0]
    for name in ("Members", "Way of discussion", "Files", "Shared prompt", "Saved setups"):
        assert name in parts
    assert 'id="canvas"' in page and 'id="way"' not in page and 'id="files"' not in page          # it opens on Members, alone
    way = agora.get(f"/councils/{council}?view=setup&sub=way").text
    assert 'id="way"' in way and 'id="canvas"' not in way
    assert "view=setup&sub=way&" in way.split('data-refresh="')[-1].split('"')[0].replace("&amp;", "&")     # a live update stays on this part
    assert 'id="files"' in agora.get(f"/councils/{council}?view=setup&sub=files").text
    state = agora.get(f"/councils/{council}?view=discussion").text.split('id="state"')[1].split("</section>")[0]
    assert "round 1" in state and "Has a question" in state                             # the conversation's round and state
    assert "result is not there yet" in agora.get(f"/councils/{council}?view=outcome").text


@req("CL-03")
def test_CL03_a_council_pauses_on_its_own_and_with_its_task(agora):
    from agora import councils, store
    council = running(agora)
    agora.post(f"/run/council/{council}/pause")
    assert councils.get(council)["run"] == "Paused"
    assert store._level_row("task", councils.get(council)["task_id"])["run"] == "Running"
    agora.post(f"/run/council/{council}/resume")
    agora.post(f"/run/task/{councils.get(council)['task_id']}/pause")
    assert councils.get(council)["run"] == "Paused"


@req("CL-04", "CL-08")
def test_CL04_CL08_the_canvas_is_a_grid_of_members_and_conversations_with_order_files_and_state(agora):
    from agora import councils
    council = asking(agora)
    found = councils.get(council)
    builder, customer = found["members"]
    everyone = found["conversations"][0]["id"]
    agora.post(f"/councils/{council}/conversation", data={"name": "Builder alone", "member": [str(builder["id"])], "from": "canvas"})
    agora.quiet()
    alone = councils.get(council)["conversations"][1]["id"]
    page = agora.get(f"/councils/{council}?view=setup&conv={everyone}").text
    canvas = page.split('id="canvas"')[1].split("</section>")[0]
    for head in (">Member</th>", ">Files</th>", ">State</th>", ">Everyone</a>", ">Builder alone</a>"):
        assert head in canvas
    assert "<line" not in canvas and canvas.count('class="dot on"') == 3 and canvas.count('class="dot "') == 1   # who is in which
    assert canvas.index(">Builder</a>") < canvas.index(">Customer</a>") and ">Has a question<" in canvas      # order and state there
    assert "Order, files and state are those of <b>Everyone</b>" in canvas and "There is no shared prompt yet." in canvas
    other = agora.get(f"/councils/{council}?view=setup&conv={alone}").text.split('id="canvas"')[1].split("</section>")[0]
    assert 'class="out"' in other and "those of <b>Builder alone</b>" in other          # Customer is not in it: listed below
    r = agora.post(f"/councils/{council}/dot", data={"conversation_id": str(alone), "agent_id": str(customer["id"])}, follow_redirects=False)
    assert location(r) == f"/councils/{council}?view=setup&conv={alone}#canvas"
    assert councils.get(council)["conversations"][1]["members"] == [builder["id"], customer["id"]]
    agora.post(f"/councils/{council}/dot", data={"conversation_id": str(alone), "agent_id": str(customer["id"])})
    assert councils.get(council)["conversations"][1]["members"] == [builder["id"]]
    canvas = agora.get(f"/councils/{council}?view=setup&conv={alone}").text.split('id="canvas"')[1].split("</section>")[0]
    assert "Remove from Builder alone" in canvas and "Add to Builder alone" in canvas          # each line's own menu
    assert f'action="/delete/agent/{customer["id"]}"' in canvas and "Delete Customer?" in canvas
    assert canvas.count('name="member"') == 2 and "Add conversation" in canvas               # pick its members when adding one
    r = agora.post(f"/councils/{council}/conversation", data={"name": "Pair", "member": [str(builder["id"]), str(customer["id"])],
                                                              "from": "canvas"}, follow_redirects=False)
    pair = councils.get(council)["conversations"][-1]
    assert pair["members"] == [builder["id"], customer["id"]] and location(r) == f"/councils/{council}?view=setup&conv={pair['id']}#canvas"
    agora.post(f"/councils/{council}/file", data={"path": "README.md", "conversation_id": str(pair["id"])})
    agora.quiet()
    agora.post(f"/councils/{council}/say", data={"conversation_id": str(pair["id"]), "text": "Just us two."})
    agora.quiet()
    agora.post(f"/councils/{council}/conversation-rename", data={"conversation_id": str(pair["id"]), "name": "The two of us"})
    assert councils.get(council)["conversations"][-1]["name"] == "The two of us"            # renamed
    canvas = agora.get(f"/councils/{council}?view=setup&conv={pair['id']}").text.split('id="canvas"')[1].split("</section>")[0]
    assert "conversation-rename" in canvas and "Delete the conversation The two of us?" in canvas
    r = agora.post(f"/councils/{council}/conversation-delete", data={"conversation_id": str(pair["id"]), "confirm": "yes"}, follow_redirects=False)
    found = councils.get(council)                                                           # deleted, with its messages and files
    assert location(r) == f"/councils/{council}?view=setup#canvas" and pair["id"] not in [c["id"] for c in found["conversations"]]
    assert all(t["text"] != "Just us two." for t in councils.talk(council)) and all(f["conversation_id"] != pair["id"] for f in found["files"])
    from agora.db import connect
    from agora import past
    with connect() as con:
        trash = con.execute("select id, label from trash where kind = 'talk' order by id desc").fetchone()
    assert trash["label"] == "The two of us"
    assert "<small>Conversation, deleted" in agora.get("/past/project/1?show=deleted").text          # named as the pages name it
    past.restore_messages(trash["id"])                                                      # and brought back from Deleted
    found = councils.get(council)
    assert found["conversations"][-1]["name"] == "The two of us" and any(t["text"] == "Just us two." for t in councils.talk(council))
    assert any(f["conversation_id"] == pair["id"] for f in found["files"])
    only = councils.get(council)["conversations"]
    for c in only[1:]:
        agora.post(f"/councils/{council}/conversation-delete", data={"conversation_id": str(c["id"]), "confirm": "yes"})
    assert agora.post(f"/councils/{council}/conversation-delete", data={"conversation_id": str(only[0]["id"]), "confirm": "yes"}).status_code == 409
    agora.post(f"/councils/{council}/dot", data={"conversation_id": str(only[0]["id"]), "agent_id": str(customer["id"])}) if customer["id"] not in councils.get(council)["conversations"][0]["members"] else None
    agora.post(f"/delete/agent/{customer['id']}", data={"confirm": "yes"})                  # deleted from the canvas
    canvas = agora.get(f"/councils/{council}?view=setup").text.split('id="canvas"')[1].split("</section>")[0]
    assert ">Customer</a>" not in canvas
    assert "Agora recommends it" in agora.get(f"/councils/{council}?view=setup&sub=way").text       # the recommended setup


@req("CL-05", "CL-06")
def test_CL05_CL06_each_seat_is_an_id_card_and_the_moderator_speaks_after_the_member_chosen(agora):
    from agora import councils
    council = asking(agora, moderator=True)
    page = agora.get(f"/councils/{council}").text
    for shown in ("Builder", "Builds things", "Has built many small sites.", "Reason:", "Opus 5.5", "Votes", "$0.0"):
        assert shown in page
    assert ">Has a question<" in page and ">Ready<" in page                # accurate states
    assert "Does not vote" in page and "it sums up the round" in page and ">Instructions</a>" in page
    found = councils.get(council)
    conv = found["conversations"][0]
    assert found["moderator"]["votes"] == 0 and [s["name"] for s in councils.order_in(found, conv)] == ["Builder", "Customer", "Summarizer"]
    assert 'data-id="M"' in page and 'class="grab"' in page                 # the moderator's row can be dragged too
    agora.post(f"/councils/{council}/moderator-after", data={"conversation_id": str(conv["id"]), "agent_id": str(found["members"][0]["id"])})
    agora.quiet()
    agora.post(f"/councils/{council}/answer", data={"question_id": str(councils.get(council)["questions"][0]["id"]), "text": "Yes"})
    agora.quiet()
    first = [t["speaker"] for t in councils.talk(council) if t["round"] == 1 and t["sender"] != "agora"]
    assert first == ["Builder", "Summarizer", "Customer"]                    # it spoke where it was put
    assert councils.talk(council)[1]["text"] == "Let us hear where you differ."
    agora.post(f"/councils/{council}/conversation", data={"name": "Side talk", "member": [str(m["id"]) for m in found["members"]], "from": "canvas"})
    agora.quiet()
    found = councils.get(council)
    side = found["conversations"][-1]
    assert councils.order_in(found, side)[-1]["name"] == "Summarizer"        # a new conversation has the moderator's dot
    r = agora.post(f"/councils/{council}/dot", data={"conversation_id": str(side["id"]), "agent_id": str(found["moderator"]["id"])}, follow_redirects=False)
    agora.quiet()
    found = councils.get(council)
    assert r.status_code == 303 and "Summarizer" not in [s["name"] for s in councils.order_in(found, found["conversations"][-1])]
    assert "Summarizer" in [s["name"] for s in councils.order_in(found, found["conversations"][0])]      # the other conversation keeps it
    canvas = agora.get(f"/councils/{council}?view=setup&conv={side['id']}").text.split('id="canvas"')[1].split("</section>")[0]
    assert 'data-id="M"' not in canvas and "Add to Side talk" in canvas     # shown below, out of the order
    agora.post(f"/councils/{council}/round", data={})
    agora.quiet()
    assert not [t for t in councils.talk(council, side["id"]) if t["sender"] == "moderator"]            # it does not speak there
    agora.post(f"/councils/{council}/dot", data={"conversation_id": str(side["id"]), "agent_id": str(found["moderator"]["id"])})
    agora.quiet()
    found = councils.get(council)
    assert "Summarizer" in [s["name"] for s in councils.order_in(found, found["conversations"][-1])]     # and back
    from agora.web import shown
    assert shown("agent", {"mode": "member", "state": "Nothing to add"})[0] == "Nothing to add"
    assert shown("agent", {"mode": "member", "state": "Thinking"})[0] == "Thinking"


@req("CL-07")
def test_CL07_add_seat_moderator_file_link_and_change_seats_before_and_while_running(agora):
    from agora import councils
    council = asking(agora)
    agora.post(f"/councils/{council}/seat", data={"name": "Critic", "role": "Doubts", "votes": "no"})
    agora.post(f"/councils/{council}/moderator")
    agora.post(f"/councils/{council}/file", data={"path": "README.md"})
    agora.post(f"/councils/{council}/link", data={"link": "https://example.com"})
    found = councils.get(council)
    assert [s["name"] for s in found["seats"]][-2:] == ["Critic", "Summarizer"]
    assert any(f["path"] == "README.md" for f in found["files"]) and found["links"] == ["https://example.com"]
    critic = found["seats"][2]["id"]
    agora.post(f"/run/agent/{critic}/stop")
    agora.post(f"/copy/agent/{critic}")
    agora.post(f"/delete/agent/{critic}", data={"confirm": "yes"})
    assert "Critic" not in [s["name"] for s in councils.get(council)["seats"]]
    customer = councils.get(council)["members"][1]["id"]
    found = councils.get(council)                                          # the speaking order, per conversation
    first = found["conversations"][0]
    agora.post(f"/councils/{council}/conversation", data={"name": "Second", "member": [str(m["id"]) for m in found["members"]]})
    agora.post(f"/councils/{council}/order", data={"conversation_id": str(first["id"]), "agent_id": str(customer), "move": "up"})
    found = councils.get(council)
    assert [s["name"] for s in councils.order_in(found, found["conversations"][0]) if s["mode"] != "moderator"] == ["Customer", "Builder"]
    assert [s["name"] for s in councils.order_in(found, found["conversations"][1]) if s["mode"] != "moderator"] == ["Builder", "Customer"]
    page = agora.get(f"/councils/{council}").text                         # dragging saves the whole order at once
    assert 'aria-label="Move Customer: drag it, or use the up and down arrow keys"' in page and "data-reorder=" in page
    ids = [str(m["id"]) for m in found["members"]]
    agora.post(f"/councils/{council}/reorder", data={"conversation_id": str(first["id"]), "order": ",".join([ids[0], "M", ids[1]])})
    found = councils.get(council)
    assert [s["name"] for s in councils.order_in(found, found["conversations"][0])] == ["Builder", "Summarizer", "Customer"]
    assert agora.post(f"/councils/{council}/reorder", data={"conversation_id": str(first["id"]), "order": ids[0]}).status_code == 409


@req("CL-09", "CL-10", "N-17", "CL-35")
def test_CL09_CL10_N17_CL35_each_member_gets_four_things_and_only_its_files(agora):
    from agora import councils, store
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"], files="")
    found = councils.get(council)
    builder, customer = found["members"]
    store.inside(1, "secret.md").write_text("Only for the builder")
    agora.post(f"/councils/{council}/file", data={"path": "secret.md", "member": [str(builder["id"])]})
    agora.post(f"/councils/{council}/shared", data={"shared_prompt": "Be brief."})
    found = councils.get(council)
    mine, theirs = councils.brief(found, builder), councils.brief(found, customer)
    assert "Only for the builder" in mine and "Only for the builder" not in theirs
    assert "Be brief." in mine and "Agora runs the rounds and tells you" in mine and "Turns are posted in this order: Builder, Customer." in mine
    for part in ("Your background", "Rules that matter", "Who else is present", "What you can do", "What you cannot do"):
        assert part in theirs
    page = agora.get(f"/councils/{council}?view=setup&sub=files").text
    assert "secret.md" in page and "Given to: Builder" in page
    first = found["conversations"][0]["id"]
    agora.post(f"/councils/{council}/conversation", data={"name": "Prices", "member": [str(builder["id"]), str(customer["id"])]})
    prices = councils.get(council)["conversations"][1]
    r = agora.post(f"/councils/{council}/file", data={"member": [str(customer["id"])], "conversation_id": str(prices["id"]),
                   "back": f"/councils/{council}?view=members&seat={customer['id']}&tab=files"},      # an extra file from the computer,
                   files={"files": ("prices.txt", b"A cut costs 20 euros.", "text/plain")}, follow_redirects=False)   # for one member, in one conversation
    assert location(r) == f"/councils/{council}?view=members&seat={customer['id']}&tab=files"
    found = councils.get(council)
    prices, everyone = found["conversations"][1], found["conversations"][0]
    assert "A cut costs 20 euros." in councils.brief(found, customer, prices)             # it reads it only there
    assert "A cut costs 20 euros." not in councils.brief(found, customer, everyone)
    assert "A cut costs 20 euros." not in councils.brief(found, builder, prices)
    assert store.inside(1, "material/prices.txt").is_file()
    members = agora.get(f"/councils/{council}?view=members&seat={customer['id']}&tab=files").text
    assert ">Files <small>" in members and "material/<wbr>prices.txt" in members and "Add file" in members and ">Prices</h4>" in members
    grid = agora.get(f"/councils/{council}?view=setup&conv={prices['id']}").text.split('id="canvas"')[1].split("</section>")[0]
    assert grid.split(">Customer</a>")[1].split("</tr>")[0].count("<td>1</td>") == 1       # its file count in that conversation
    extra = next(f for f in found["files"] if f["path"] == "material/prices.txt")
    assert extra["conversation_id"] == prices["id"]
    agora.post(f"/councils/{council}/file-members", data={"file_id": str(extra["id"]), "member": [str(builder["id"]), str(customer["id"])]})
    assert "A cut costs 20 euros." in councils.brief(councils.get(council), builder, prices)
    agora.post(f"/councils/{council}/file-remove", data={"file_id": str(extra["id"]), "member": str(customer["id"])})
    found = councils.get(council)
    assert "A cut costs 20 euros." not in councils.brief(found, customer, prices) and "A cut costs 20 euros." in councils.brief(found, builder, prices)
    agora.post(f"/councils/{council}/file-remove", data={"file_id": str(extra["id"])})
    assert all(f["path"] != "material/prices.txt" for f in councils.get(council)["files"])
    assert agora.post(f"/councils/{council}/file", data={"path": "no/such.md"}).status_code == 409
    agora.post(f"/councils/{council}/file", data={"path": "README.md"})                    # no conversation named: in every one
    assert sorted(f["conversation_id"] for f in councils.get(council)["files"] if f["path"] == "README.md") == [first, prices["id"]]


@req("CL-11")
def test_CL11_rounds_two_to_three_repeat_together(agora):
    from agora import councils, ways
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    agora.post(f"/councils/{council}/table", data={
        "told-0": "Make your case.", "told-1": "Attack the others.", "told-2": "Vote on each open point.",
        "repeat": "from:2", "result": "tally", "name": "Debate"})
    table = councils.get(council)["table"]
    assert table["from"] == 2 and table["repeat"]
    assert [ways.row_for(table, n)["told"] for n in range(1, 7)] == [
        "Make your case.", "Attack the others.", "Vote on each open point.",
        "Attack the others.", "Vote on each open point.", "Attack the others."]
    page = agora.get(f"/councils/{council}?view=setup&sub=way").text
    assert '<option value="from:2" selected>Repeat rounds 2–3</option>' in page
    assert "Rounds 2 to 3 repeat until no one has more to say" in page
    assert "Rounds 2 to 3 repeat, in order, until no member" in councils.get(council)["definition"]
    assert ways.row_for({"rounds": table["rounds"]}, 5)["told"] == "Vote on each open point."   # none chosen: the last round


@req("CL-11")
def test_CL11_a_library_of_ways_each_a_table_of_rounds_changed_described_in_words_and_kept(agora):
    from agora import councils, prompts, ways
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    page = agora.get(f"/councils/{council}?view=setup&sub=way").text
    assert "Agora recommends it: Each view is heard in turn." in page and "Combining ways is not drawn yet" in page
    for name in ("Discussion", "Debate", "Vote", "Blind round", "Devil&#39;s advocate", "Judge", "Risks", "Angles"):
        assert f'name="way" value="{name}"' in page                              # the library, in plain names
    assert list(ways.LIBRARY) == prompts.WAYS
    for label in ("Ways of discussion", "Who answers", "+ Add round", "Describe a way", "Save as new",
                  "After the last round", ">Result</label>"):
        assert label in page
    assert "What do you think, and why?" in page and "Everyone, all at once" in page         # a round: its question, who answers
    assert "Use it when you want to hear everyone out." in page
    assert "Round 2 repeats until no one has more to say; then it waits for you. You end up with a list of points." in page
    agora.post(f"/councils/{council}/way", data={"way": "Judge"})                # pick another: its table and its seat come
    found = councils.get(council)
    assert found["way"] == "Judge" and found["table"]["rounds"][2]["who"] == "only:Judge" and not found["table"]["repeat"]
    assert [s["name"] for s in found["members"]] == ["Builder", "Customer", "Judge"] and not found["members"][2]["votes"]
    page = agora.get(f"/councils/{council}?view=setup&sub=way").text
    assert "Agora recommended Discussion, not this:" in page and "Only Judge" in page
    assert agora.post(f"/councils/{council}/way", data={"way": "Shouting"}).status_code == 409
    agora.post(f"/councils/{council}/table", data={                              # change the table by hand
        "who-0": "all", "told-0": "Say what you fear most.", "sees-0": "turn", "names-0": "hidden",
        "who-1": "only:Judge", "told-1": "Drop me.", "drop-1": "on", "who-2": "but:Judge", "told-2": "Answer the fears.",
        "repeat": "no", "result": "ranking", "name": "Fears first", "shared_prompt": "Be kind."})
    found = councils.get(council)
    assert found["way"] == "Fears first" and found["shared_prompt"] == "Be kind."
    assert found["table"]["rounds"] == [{"who": "all", "told": "Say what you fear most.", "sees": "turn", "names": False},
                                        {"who": "but:Judge", "told": "Answer the fears.", "sees": "earlier", "names": True}]
    assert found["definition"] == ('Round 1: all members write one after the other, each seeing the turns before it, without names. '
                                   'They are told: "Say what you fear most." Round 2: all members but Judge write at the same time, '
                                   "without seeing each other's turns of that round. They are told: \"Answer the fears.\" "
                                   "It stops after the last round; then the person goes on or ends it. The result is a ranking of the options.")
    assert ways.describe(found["table"]) == found["definition"]                  # written by code: the same table, the same words
    agora.post(f"/councils/{council}/save-way", data={"name": "Fears first"})    # kept for all projects
    assert "Fears first" in ways.everything() and ways.everything()["Fears first"]["tag"] == "yours"
    assert agora.post(f"/councils/{council}/save-way", data={"name": "Debate"}).status_code == 409
    agora.post(f"/councils/{council}/generate", data={"idea": "keep it short"})  # described in words: only proposed
    assert councils.get(council)["way"] == "Fears first" and councils.get(council)["table"]["rounds"][0]["told"] == "Say what you fear most."
    page = agora.get(f"/councils/{council}?view=setup&sub=way").text
    assert "Agora understood:" in page and "Give your view. keep it short" in page and ">Use</button>" in page
    agora.post(f"/councils/{council}/use-proposed", data={"name": "Fears first"})
    found = councils.get(council)
    assert found["table"]["rounds"][0] == {"who": "all", "told": "Give your view. keep it short", "sees": "earlier", "names": False}
    assert found["shared_prompt"] == "A stand-in shared prompt. keep it short" and councils.proposed(council) is None
    seat = found["members"][0]
    agora.post(f"/councils/{council}/seat-prompt", data={"agent_id": str(seat["id"]), "idea": "be the sceptic"})
    found = councils.get(council)
    sent = councils.full_prompt(found, found["members"][0])
    assert "be the sceptic" in sent and "Who else is present" in sent and found["definition"] in sent   # its brief stays
    agora.post(f"/councils/{council}/start")
    agora.quiet()
    for view in ("setup", "discussion", "outcome"):                              # during and after
        page = agora.get(f"/councils/{council}?view={view}").text
        assert f'href="/councils/{council}?view=setup&sub=way"' in page and ">Fears first</a>" in page
    setup = agora.get(f"/councils/{council}?view=setup").text
    assert "A stand-in shared prompt. keep it short" in agora.get(f"/councils/{council}?view=setup&sub=shared").text
    assert f"?view=members&seat={seat['id']}" in setup
    assert "Instructions <small>yours</small></a>" in setup
    told = agora.get(f"/councils/{council}?view=members&seat={seat['id']}").text
    assert "be the sceptic" in told and "<summary>Ask Agora</summary>" in told
    r = agora.get(f"/agents/{seat['id']}", follow_redirects=False)              # a member is looked at in its council
    assert location(r) == f"/councils/{council}?view=members&seat={seat['id']}"
    members = agora.get(f"/councils/{council}?view=members&seat={seat['id']}").text      # every member's instructions, to read and change
    assert "<h2>Members' instructions</h2>" in members and "These were written for Builder; change them as you like." in members
    assert all(f"view=members&seat={m['id']}" in members for m in found["members"])
    for tab in (">Instructions</a>", ">Files <small>", ">Full prompt</a>"):
        assert tab in members
    assert 'class="tabbody"' in members                                           # long text scrolls inside its area
    whole = agora.get(f"/councils/{council}?view=members&seat={seat['id']}&tab=all").text
    for label in ("Background", "Rules", "Question", "Others", "Permissions", "<summary>Plain text</summary>"):
        assert label in whole
    r = agora.post(f"/councils/{council}/seat-own", data={"agent_id": str(seat["id"]), "prompt": "Be blunt."}, follow_redirects=False)
    assert location(r).endswith(f"view=members&seat={seat['id']}&tab=tell")
    long = "Think like a sceptic. " * 400 + "x" * 3000                                 # a very long prompt is kept whole
    agora.post(f"/councils/{council}/seat-own", data={"agent_id": str(seat["id"]), "prompt": long})
    assert councils.get(council)["members"][0]["prompt"] == long.strip()
    assert 'class="tellnote"' in agora.get(f"/councils/{council}?view=members&seat={seat['id']}").text
    agora.post(f"/councils/{council}/seat-own", data={"agent_id": str(seat["id"]), "prompt": "Be blunt."})
    found = councils.get(council)
    assert councils.full_prompt(found, found["members"][0]).startswith("MODE: member\nBe blunt.")


@req("CL-12", "CL-20")
def test_CL12_CL20_a_seat_heard_by_no_one_is_warned_and_canvas_follows_conversations(agora):
    from agora import councils
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    found = councils.get(council)
    builder = found["members"][0]["id"]
    agora.post(f"/councils/{council}/members", data={"conversation_id": str(found["conversations"][0]["id"]),
                                                     "member": [str(builder)]})
    page = agora.get(f"/councils/{council}").text
    assert "Customer hears no one and is heard by no one." in page
    agora.post(f"/councils/{council}/conversation", data={"name": "Pair", "member": [str(s["id"]) for s in found["members"]]})
    assert councils.get(council)["warnings"] == []
    assert councils.get(council)["hears"][builder] == {found["members"][1]["id"]}


@req("CL-13")
def test_CL13_save_a_setup_and_use_it_in_another_project(agora):
    from agora import councils
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    agora.post(f"/councils/{council}/seat", data={"name": "Critic", "role": "Doubts"})
    agora.post(f"/councils/{council}/save-setup", data={"name": "Three views"})
    start(agora, idea="Another project")
    other = a_council(agora, 4)
    assert "Three views" in agora.get(f"/councils/{other}?view=setup&sub=saved").text
    agora.post(f"/councils/{other}/use-setup", data={"setup_id": str(councils.setups()[0]["id"])})
    assert [s["name"] for s in councils.get(other)["members"]] == ["Builder", "Customer", "Critic"]
    # Set up again: Agora writes a new setup from the owner's prompt and the files ticked; it waits until used
    found = councils.get(other)
    text = councils.setup_again_text(found, "Add a lawyer", ["docs/understanding.md"], True, False)
    assert "Add a lawyer" in text and "Present seats:" in text and "--- docs/understanding.md ---" in text
    assert "Present seats:" not in councils.setup_again_text(found, "Add a lawyer", [], False, False)
    page = agora.get(f"/councils/{other}?view=setup&sub=saved").text
    assert "Set up again" in page and "docs/understanding.md" in page
    agora.post(f"/councils/{other}/setup-write", data={"idea": "Two views only", "from": "scratch",
                                                        "file": ["docs/understanding.md"]})
    assert councils.setup_draft(other)["files"] == ["docs/understanding.md"]
    assert [s["name"] for s in councils.get(other)["members"]] == ["Builder", "Customer", "Critic"]   # nothing changed yet
    assert "Use the new setup?" in agora.get(f"/councils/{other}?view=setup&sub=saved").text
    agora.post(f"/councils/{other}/setup-use")
    now = councils.get(other)
    assert [s["name"] for s in now["members"]] == ["Builder", "Customer"] and councils.setup_draft(other) is None
    assert [f["path"] for f in now["files"]] == ["docs/understanding.md"]
    assert any(s["name"].endswith("before Set up again") for s in councils.setups())


@req("CL-14")
def test_CL14_a_change_while_running_stops_the_round_and_starts_it_again(agora):
    from agora import councils
    council = asking(agora)
    first = councils.get(council)["questions"][0]["id"]
    assert councils.get(council)["round"] == 1 and councils.get(council)["state"] == "Running"
    agora.post(f"/councils/{council}/seat", data={"name": "Critic", "role": "Doubts"})
    agora.quiet()
    found = councils.get(council)
    assert found["round"] == 1 and {t["seat"]["name"] for t in councils.turn_states(found)} == {"Builder", "Customer", "Critic"}
    assert len(found["questions"]) == 1 and len(councils.question_record()) == 1 and first      # asked afresh, once


@req("CL-14")
def test_CL14_changing_a_members_words_while_it_waits_on_an_answer_starts_the_round_again(agora):
    """While the round waits on the owner's answer nothing is under way, so the change itself must start it again."""
    from agora import councils
    council = asking(agora)
    customer = next(s for s in councils.get(council)["members"] if s["name"] == "Customer")
    r = agora.post(f"/councils/{council}/seat-own", data={"agent_id": str(customer["id"]), "prompt": "Speak for the customer, briefly."},
                   follow_redirects=False)
    assert location(r) == f"/councils/{council}?view=members&seat={customer['id']}&tab=tell"
    agora.quiet()
    found = councils.get(council)
    assert found["round"] == 1 and len(found["questions"]) == 1          # the round ran again: it did not stay at no round
    assert {t["status"] for t in councils.turn_states(found)} == {"asking", "drafted"}
    agora.post(f"/councils/{council}/seat-prompt", data={"agent_id": str(customer["id"]), "idea": "",
                                                         "back": f"/councils/{council}?view=members&seat={customer['id']}&tab=tell"})
    agora.quiet()
    found = councils.get(council)
    assert found["round"] == 1 and len(found["questions"]) == 1
    r = agora.post(f"/councils/{council}/seat-own", data={"agent_id": "1", "prompt": "Not a seat of this council."})
    assert r.status_code == 409 and "no such seat" in r.text


@req("CL-36", "F-03")
def test_CL36_ending_one_conversation_leaves_a_member_waiting_in_another_shown_as_waiting(agora):
    from agora import councils, store
    council = asking(agora)                                                   # in Everyone, Builder asks and Customer's turn is written
    found = councils.get(council)
    builder, customer = found["members"]
    agora.post(f"/councils/{council}/conversation", data={"name": "Side", "member": [str(customer["id"])], "from": "canvas"})
    agora.quiet()
    side = councils.get(council)["conversations"][-1]
    agora.post(f"/councils/{council}/end", data={"conversation_id": str(side["id"])})
    agora.quiet()
    found = councils.get(council)
    assert found["conversations"][-1]["ended"] and len(found["questions"]) == 1          # Everyone still waits on the answer
    assert store.get_agent(builder["id"])["state"] == "Asks you"                         # and the tree still says so
    tree = agora.get(f"/councils/{council}?part=tree").text
    assert 'title="1 wait on you">1</small>' in tree.split(f'href="/agents/{builder["id"]}"')[1].split("</a>")[0]
    page = agora.get(f"/councils/{council}?view=outcome").text
    assert '<details class="convres">' in page and 'class="fold"' not in page.split("Each conversation")[1].split("</section>")[0]
    assert agora.get(f"/councils/{council}?view=discussion&conv=99999").status_code == 200           # a conversation that is gone
    assert "No message yet." not in agora.get(f"/councils/{council}?view=discussion&conv=99999").text


@req("CL-15", "CL-16", "CL-17", "CL-18")
def test_CL15_to_CL18_a_chat_with_all_messages_first_words_unchanged_rounds_votes_agora_lines(agora):
    from agora import councils
    council = running(agora)
    page = agora.get(f"/councils/{council}?view=discussion").text
    assert 'class="convs' in page and "All messages" in page and 'class="slab card members"' in page
    assert page.index("All messages") < page.index(">Everyone")
    assert "in Everyone," in page and "Round 1: turns written without seeing each other" in page and "Round 2" in page
    assert "Vote cast here: <b>P1 · Which day to launch?</b>, for. It is less risky." in page
    assert '<b>Agora:</b> No member has anything more to add. End the conversation, or write in it to go on.' in page
    assert '<b>Builder:</b> I HAVE NO MORE CONTRIBUTIONS TO MAKE' in page
    raw = councils.talk(council)[0]["text"]
    assert raw.startswith("Builder here.") and raw in page.replace("&#39;", "'")


@req("CL-19")
def test_CL19_write_to_all_or_some_members_as_yourself_or_as_one_and_a_round_starts_for_them(agora):
    from agora import councils
    council = running(agora)
    found = councils.get(council)
    conv = found["conversations"][0]["id"]
    builder, customer = [m["id"] for m in found["members"]]
    agora.post(f"/councils/{council}/say", data={"conversation_id": str(conv), "text": "Mondays are busy.", "to": [str(customer)]})
    agora.quiet()
    talk = councils.talk(council)
    spoke = [t for t in talk if t["round"] == 3 and t["sender"] == "agent"]
    assert [t["speaker"] for t in spoke] == ["Customer"] and "Noted: Mondays are busy." in spoke[0]["text"]   # only the one it was for
    assert "only for Customer" in agora.get(f"/councils/{council}?view=discussion").text
    assert councils.get(council)["resting"]                                   # round 4: no one had more to add
    agora.post(f"/councils/{council}/say", data={"conversation_id": str(conv), "text": "As the builder", "as_agent": str(builder)})
    agora.quiet()
    assert next(t for t in councils.talk(council) if t["text"] == "As the builder")["as_name"] == "Builder"


@req("CL-21")
def test_CL21_a_message_no_one_else_hears_carries_a_warning(agora):
    from agora import councils
    council = running(agora)
    agora.post(f"/councils/{council}/conversation", data={"name": "Alone"})
    alone = councils.get(council)["conversations"][-1]["id"]
    agora.post(f"/councils/{council}/say", data={"conversation_id": str(alone), "text": "Hello?"})
    assert "No one else is in this conversation, so no one received this." in agora.get(
        f"/councils/{council}?view=discussion&conv={alone}").text


@req("CL-22", "CL-25")
def test_CL22_CL25_edit_restore_fork_in_a_discussion_and_its_path_menu(agora):
    from agora import councils
    council = running(agora)
    first, second = councils.talk(council)[:2]
    menu = agora.get(f"/councils/{council}?view=discussion").text
    said = [t for t in councils.talk(council) if t["sender"] != "agora" and not t.get("passed")]
    for name in ("Edit", "Restore", "Fork"):                                    # every message offers the three, by these names
        assert menu.count(f'<button class="mi">{name}</button>') == len(said) == 2
    agora.post(f"/councils/{council}/edit", data={"talk_id": str(second["id"]), "text": "Changed words"})
    agora.quiet()
    talk = councils.talk(council)
    assert "Changed words" in [t["text"] for t in talk] and second["id"] not in [t["id"] for t in talk]
    agora.post(f"/councils/{council}/restore", data={"talk_id": str(first["id"])})
    page = agora.get(f"/councils/{council}?view=discussion").text
    assert councils.talk(council) == [] and first["text"] in page.split('name="text"')[-1]
    assert f'value="{first["agent_id"]}" selected' in page                      # as its sender
    agora.post(f"/councils/{council}/say", data={"conversation_id": "1", "text": "New start"})
    msg = councils.talk(council)[0]["id"]
    agora.post(f"/councils/{council}/fork", data={"talk_id": str(msg), "name": "Other road"})
    page = agora.get(f"/councils/{council}?view=discussion").text
    assert "Other road" in page and "Main" in page
    assert "Messages after a restore" in agora.get("/past/project/1?show=deleted").text      # what Restore removed, named after it
    agora.post(f"/councils/{council}/path", data={"path_id": "0"})
    assert councils.get(council)["path_id"] == 0


@req("CL-18")
def test_CL18_one_ballot_numbers_the_points_and_votes_name_them(agora):
    from agora import councils, prompts
    council = running(agora)
    builder, customer = councils.get(council)["members"][:2]
    councils.add_turn(council, 1, builder["id"], "ADD\nPOINT: SONAR space\nVOTE: P2 | for | It decodes.")
    councils.add_turn(council, 1, customer["id"], "ADD\nVOTE: sonar  space | against | Too slow.\nVOTE: 2 | against | Changed my mind.")
    ballot = councils.ballot(council, 1)
    assert [p["id"] for p in ballot] == ["P1", "P2"] and ballot[1]["text"] == "SONAR space"
    assert ballot[1]["count"] == "1 against, 1 for"                              # each member's last vote counts once
    told = prompts.ballot_text(ballot)
    assert "- P2: SONAR space (1 against, 1 for)" in told and "by its number" in told
    assert "POINT: a short name" in prompts.MEMBER_RULES
    page = agora.get(f"/councils/{council}?view=discussion&conv=1").text
    assert '<p class="grp">Ballot</p>' in page and "Vote cast here: <b>P2 · SONAR space</b>" in page


@req("CL-18")
def test_CL18_a_member_calls_a_vote_and_everyone_votes_after_the_round(agora):
    from agora import councils, prompts, runner
    council = running(agora)
    builder, customer = councils.get(council)["members"][:2]
    assert "CALL VOTE: its number" in prompts.MEMBER_RULES and "Do not vote in your turn" in prompts.MEMBER_RULES
    councils.add_turn(council, 1, builder["id"], "POINT: Open on Sundays\nCALL VOTE: P2 | Most walk-ins come on Sundays.")
    councils.add_turn(council, 1, customer["id"], "CALL VOTE: P2")                  # no case: not a call
    found = councils.at(council, 1)
    calls = councils.pending_calls(found)
    assert [(c["pid"], c["caller"], c["case"]) for c in calls] == [("P2", "Builder", "Most walk-ins come on Sundays.")]
    agora.portal.call(runner._hold_votes, found)
    votes = [t for t in councils.talk(council, 1) if t["sender"] == "vote"]
    assert [(t["speaker"], t["votes"][0]["vote"] if t["votes"] else None) for t in votes] == [
        ("Builder", "for"), ("Customer", "for"), ("Vote", None)]
    assert votes[-1]["text"].startswith("Result on P2 (Open on Sundays), called by Builder: 2 for.")
    assert "The case: Most walk-ins come on Sundays." in votes[-1]["text"]
    assert councils.pending_calls(councils.at(council, 1)) == []                  # held once
    assert councils.ballot(council, 1)[1]["count"] == "2 for"
    page = agora.get(f"/councils/{council}?view=discussion&conv=1").text
    assert "<b>Builder</b> votes for on <b>P2 · Open on Sundays</b>. It holds up." in page and "<b>Vote</b>" in page
    heard = [m["text"] for m in runner._heard(found, customer, found["conv"])]
    assert any(h.startswith("Vote: Result on P2") for h in heard)                  # members read the result next round


@req("G-20")
def test_G20_a_members_thinking_shows_under_its_turn_and_while_it_writes(agora):
    from agora import councils, runner
    from agora.db import connect
    council = running(agora)
    turn = [t for t in councils.talk(council) if t["sender"] == "agent"][0]
    with connect() as con:                                                       # the stand-in does not think as a member
        assert con.execute("select count(*) from calls where talk_id = ?", (turn["id"],)).fetchone()[0]
        con.execute("update calls set thinking = 'Noise is the signal' where talk_id = ?", (turn["id"],))
    page = agora.get(f"/councils/{council}?view=discussion&conv=1").text
    assert '<details class="think"><summary>Thinking</summary><div class="md"><p>Noise is the signal' in page
    assert 'class="think" open' not in page                                      # closed until opened
    seat = councils.get(council)["members"][0]
    runner._live[(seat["id"], 1)] = runner.Live(councils.get(council)["project_id"])
    runner._live[(seat["id"], 1)]["thinking"] = "Weighing the attack on noise"
    page = agora.get(f"/councils/{council}?view=discussion&conv=1").text
    assert "is writing" in page and "Weighing the attack on noise" in page
    runner._live.pop((seat["id"], 1))


@req("CL-22")
def test_CL22_edit_and_restore_keep_who_a_message_is_for_and_restore_stops_the_round(agora, monkeypatch):
    from agora import councils, runner
    council = running(agora)
    builder, customer = councils.get(council)["members"][:2]
    agora.post(f"/councils/{council}/say", data={"conversation_id": "1", "text": "Only for you", "to": [str(customer["id"])]})
    agora.quiet()
    sent = next(t for t in councils.talk(council) if t["text"] == "Only for you")
    agora.post(f"/councils/{council}/edit", data={"talk_id": str(sent["id"]), "text": "Still only for you"})
    agora.quiet()
    edited = next(t for t in councils.talk(council) if t["text"] == "Still only for you")
    assert edited["to"] == [customer["id"]] and edited["conversation_id"] == sent["conversation_id"]
    assert edited["sender"] == sent["sender"] and edited["as_agent"] == sent["as_agent"]
    monkeypatch.setenv("AGORA_STANDIN_DELAY", "0.5")                              # a round under way when Restore comes
    agora.post(f"/councils/{council}/say", data={"conversation_id": "1", "text": "Go on", "to": [str(customer["id"])]})
    go_on = next(t for t in councils.talk(council) if t["text"] == "Go on")
    agora.post(f"/councils/{council}/restore", data={"talk_id": str(go_on["id"])})
    agora.quiet()
    assert not [t for t in councils.talk(council) if t["id"] >= go_on["id"]]          # nothing landed after the restore
    page = agora.get(f"/councils/{council}?view=discussion&conv=1").text
    assert f'value="{customer["id"]}" data-name="{customer["name"]}" checked' in page    # still for the same member


@req("CL-22")
def test_CL22_reset_starts_a_conversation_again_with_no_messages(agora):
    from agora import councils
    council = running(agora)
    first = councils.talk(council)[0]
    page = agora.get(f"/councils/{council}?view=discussion&conv=1").text
    assert 'action="/councils/' + str(council) + '/conversation-reset"' in page and ">Reset</button>" in page
    agora.post(f"/councils/{council}/conversation-reset", data={"conversation_id": "1"})
    found = councils.get(council)
    assert councils.talk(council) == [] and found["conversations"][0]["round"] == 1
    page = agora.get(f"/councils/{council}?view=discussion&conv=1").text
    assert first["text"] not in page.split('name="text"')[-1]                   # from scratch: the send box is empty
    assert agora.post(f"/councils/{council}/conversation-reset", data={"conversation_id": "1"}).status_code == 409


@req("CL-23")
def test_CL23_agora_collects_questions_and_an_answer_goes_only_to_the_asker(agora):
    from agora import councils, prompts
    council = asking(agora)
    found = councils.get(council)
    builder, customer = found["members"]
    assert councils.talk(council) == [] and found["asks"] == found["waiting"] == 1     # nothing is posted while a question waits
    assert {t["seat"]["name"]: t["status"] for t in councils.turn_states(found)} == {"Builder": "asking", "Customer": "drafted"}
    page = agora.get(f"/councils/{council}?view=discussion").text
    assert "<b>Builder</b> has 1 question for you" in page and 'data-open="ask-' in page   # one row, opened by a button
    assert "Builder asks you</h3>" in page and "Open on Sundays?" in page
    assert 'value="Yes"' in page and "Or your own answer" in page and "Your answer goes only to Builder" in page
    own = agora.get(f"/agents/{builder['id']}").text                          # and on the member's own page, in the council
    assert "Builder asks you</h3>" in own and "Open on Sundays?" in own
    assert f'value="/councils/{council}?view=members&amp;seat={builder["id"]}"' in own or f'value="/councils/{council}?view=members&seat={builder["id"]}"' in own
    assert "asks you" not in agora.get(f"/agents/{customer['id']}").text
    r = agora.post(f"/councils/{council}/answer", data={"question_id": str(found["questions"][0]["id"]), "text": "Yes",
                                                        "back": f"/agents/{builder['id']}"}, follow_redirects=False)
    assert location(r) == f"/agents/{builder['id']}"
    agora.quiet()
    found = councils.get(council)
    assert found["asks"] == 0 and all(s["asks"] == 0 for s in found["seats"])          # the count dropped
    assert [t["speaker"] for t in councils.talk(council)][:2] == ["Builder", "Customer"]
    assert "Has a question" not in agora.get(f"/councils/{council}").text
    assert prompts.asks("ASK: a? | x\nASK: b?\nASK: c?")[:prompts.MAX_ASKS] == [{"text": "a?", "options": ["x"]}, {"text": "b?", "options": []}]
    assert "at most 2 questions in a round" in councils.brief(found, found["members"][0])


@req("CL-36")
def test_CL36_agoras_code_runs_the_ways_table_who_writes_what_they_see_and_when_it_stops(agora):
    from agora import councils, prompts
    council = running(agora)                                                  # Discussion: the last row repeats
    talk = [t for t in councils.talk(council) if t["sender"] == "agent"]
    assert [(t["round"], t["speaker"], t["passed"]) for t in talk] == [
        (1, "Builder", False), (1, "Customer", False), (2, "Builder", True), (2, "Customer", True)]
    assert councils.get(council)["resting"] and councils.get(council)["state"] == "Running"   # it stopped and waits
    assert "What did the others get right" in councils.get(council)["table"]["rounds"][1]["told"]
    builder, customer = councils.get(council)["members"]                      # a member that passed comes back in
    councils.add_turn(council, 1, builder["id"], "A new thought.")            # when someone it hears adds something new
    assert councils._taking_part(councils.get(council)) == [[builder["id"], 1], [customer["id"], 1]]
    councils.add_turn(council, 1, builder["id"], "I HAVE NO MORE CONTRIBUTIONS TO MAKE")
    assert councils._taking_part(councils.get(council)) == [[customer["id"], 1]]

    def again(way):
        r = agora.post(f"/councils/{council}/again", data={"members": "fresh", "outcome": "no"}, follow_redirects=False)
        new = int(location(r).split("/")[2].split("?")[0])
        agora.post(f"/councils/{new}/way", data={"way": way})
        return new

    vote = again("Vote")                                                      # views, votes, then only changed votes
    agora.post(f"/councils/{vote}/start")
    agora.quiet()
    rounds = [(t["round"], bool(t["votes"]), t["passed"]) for t in councils.talk(vote) if t["sender"] == "agent"]
    assert rounds == [(1, False, False)] * 2 + [(2, True, False)] * 2 + [(3, False, True)] * 2
    agora.post(f"/councils/{vote}/end")
    points = councils.get(vote)["outcome"]                                    # the votes are counted by code
    assert len(points) == 1 and points[0]["text"].endswith("(2 for)") and points[0]["state"] == "agree"

    judge = again("Judge")                                                    # who writes follows the row; it stops after the last
    agora.post(f"/councils/{judge}/start")
    agora.quiet()
    spoke = [(t["round"], t["speaker"]) for t in councils.talk(judge) if t["sender"] == "agent"]
    assert spoke == [(1, "Builder"), (1, "Customer"), (2, "Builder"), (2, "Customer"), (3, "Judge")]
    assert councils.get(judge)["resting"] and councils.get(judge)["round"] == 3

    turn = again("Discussion")                                                # speaking in turn, and names hidden
    agora.post(f"/councils/{turn}/table", data={"told-0": "Give your view.", "sees-0": "turn", "names-0": "hidden",
                                                "told-1": "Answer the others.", "repeat": "no"})
    from agora import providers
    sent = []
    real = providers.StandIn.complete

    async def spy(self, system, messages, *a, **k):
        sent.append((system, [m["text"] for m in messages]))
        return await real(self, system, messages, *a, **k)
    providers.StandIn.complete = spy
    try:
        agora.post(f"/councils/{turn}/start")
        agora.quiet()
    finally:
        providers.StandIn.complete = real
    first = [m for sy, m in sent if "You are Customer" in sy][0]              # Customer wrote after Builder, and saw its turn
    assert any(x.startswith("A member: Builder here.") for x in first)       # but not its name
    assert "members spoke in turn" in agora.get(f"/councils/{turn}?view=discussion").text


@req("CL-37")
def test_CL37_marked_questions_are_kept_for_good_and_shown_to_members_as_examples(agora):
    from agora import councils
    council = asking(agora)
    found = councils.get(council)
    q = found["questions"][0]
    agora.post(f"/councils/{council}/answer", data={"question_id": str(q["id"]), "own": "Yes, from ten", "mark": "unnecessary",
                                                    "why": "It does not change the launch day."})
    agora.quiet()
    kept = councils.question_record()[0]
    assert (kept["answer"], kept["mark"], kept["member"], kept["role"]) == ("Yes, from ten", "unnecessary", "Builder", "Builds things")
    assert kept["project"] and kept["council"] == found["name"] and "Round 1, in the conversation Everyone." in kept["turn_prompt"]
    seat = councils.get(council)["members"][1]
    told = councils.full_prompt(councils.get(council), seat)
    assert "Earlier questions the person marked" in told and '"Open on Sundays?" The person marked this unnecessary because: It does not change the launch day.' in told
    agora.post(f"/delete/council/{council}", data={"confirm": "yes"})                      # it stays when the council goes
    page = agora.get("/questions").text
    assert "Open on Sundays?" in page and "Builds things" in page and ">Export</a>" in page
    assert agora.get("/questions.json").json()[0]["question"] == "Open on Sundays?"
    agora.post(f"/questions/{q['id']}/mark", data={"mark": "necessary", "why": "Opening days matter."})
    assert councils.question_record()[0]["mark"] == "necessary"


@req("CL-24", "CL-36")
def test_CL24_CL36_a_turn_starts_with_ADD_or_PASS_and_one_with_neither_is_a_pass(agora):
    from agora import councils, prompts
    assert prompts.marked("ADD\nStart on Monday.") == ("add", "Start on Monday.")
    assert prompts.marked("add: Start on Monday.") == ("add", "Start on Monday.")
    assert prompts.marked("PASS") == ("pass", prompts.PASS) and prompts.marked("Pass. Thanks all!") == ("pass", prompts.PASS)
    assert prompts.marked("ADD") == ("pass", prompts.PASS)                              # nothing under it
    assert prompts.marked("Ok I have nothing more to add") == (None, "Ok I have nothing more to add")
    assert prompts.marked("Adding to that: no.")[0] is None and prompts.marked("Passing thought: yes.")[0] is None
    assert prompts.from_form({"kind": "add", "text": "Start on Monday.", "questions": []}) == "ADD\nStart on Monday."
    assert prompts.from_form({"kind": "pass", "text": "Nothing, thanks!", "questions": []}) == "PASS"       # the kind decides
    assert prompts.from_form({"kind": "ask", "text": "", "questions": ["Open on Sundays? | Yes | No"]}) == "ASK: Open on Sundays? | Yes | No"
    assert prompts.marked('{"kind": "pass", "text": "", "questions": []}') == ("pass", prompts.PASS)       # the form written as text
    assert prompts.TURN["properties"]["kind"]["enum"] == ["add", "pass", "ask"]
    from agora import providers
    assert providers._gemini_schema(prompts.TURN)["properties"]["kind"] == {"type": "STRING", "enum": ["add", "pass", "ask"],
                                                                           "description": prompts.TURN["properties"]["kind"]["description"]}
    assert "additionalProperties" not in providers._gemini_schema(prompts.TURN)
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"], question="When do we launch? [chatty Builder] [no form]")
    agora.post(f"/councils/{council}/start", data={})
    agora.quiet()
    found = councils.get(council)
    said = [t for t in councils.talk(council) if t["sender"] == "agent"]
    assert said[0]["text"].startswith("Builder here.") and "ADD" not in said[0]["text"]              # the word is not kept
    assert not any("nothing to share" in t["text"] for t in said)       # the chatter is not posted: it is a pass
    assert all(t["passed"] for t in said if t["round"] == 2)
    assert found["round"] == 2 and found["resting"]                     # so it woke no one: the rounds stopped


@req("CL-14", "CL-24", "CL-36")
def test_CL14_CL24_CL36_each_conversation_is_its_own_discussion_with_its_own_rounds_and_result(agora):
    from agora import councils
    council = running(agora)                                                  # Everyone waits after its round 2
    found = councils.get(council)
    main, (builder, customer) = found["conversations"][0], found["members"]
    before = [t["id"] for t in councils.talk(council, main["id"])]
    agora.post(f"/councils/{council}/conversation", data={"name": "Side", "member": [str(builder["id"]), str(customer["id"])], "from": "canvas"})
    agora.quiet()
    found = councils.get(council)
    main, side = found["conversations"][0], found["conversations"][-1]
    assert [t["id"] for t in councils.talk(council, main["id"])] == before and main["round"] == 2 and main["resting"]   # untouched
    said = [t for t in councils.talk(council, side["id"]) if t["sender"] == "agent"]
    assert [t["round"] for t in said[:2]] == [1, 1] and said[0]["text"].startswith("Builder here.")     # a new instance, from round 1
    assert side["round"] == 2 and side["resting"] and found["waiting"] == 2                             # each waits by itself
    heard = councils.seen_by(council, builder["id"], side["id"])
    assert heard and all(m["conversation_id"] == side["id"] for m in heard)                             # it reads its own conversation only
    agora.post(f"/councils/{council}/say", data={"conversation_id": str(side["id"]), "text": "Think of Sundays."})
    agora.quiet()
    found = councils.get(council)
    assert found["conversations"][0]["round"] == 2 and found["conversations"][-1]["round"] == 4         # rounds in Side only, until all pass
    assert any("Noted: Think of Sundays." in t["text"] for t in councils.talk(council, side["id"]))
    assert not any("Sundays" in t["text"] for t in councils.talk(council, main["id"]))
    epoch = found["conversations"][0]["epoch"]
    agora.post(f"/councils/{council}/reorder", data={"conversation_id": str(side["id"]), "order": f"{customer['id']},{builder['id']}"})
    agora.quiet()
    found = councils.get(council)                                                                       # a change to Side restarts Side only
    assert found["conversations"][0]["epoch"] == epoch and found["conversations"][-1]["epoch"] > side["epoch"]
    assert [t["id"] for t in councils.talk(council, main["id"])] == before
    page = agora.get(f"/councils/{council}?view=discussion").text
    assert "<b>Everyone</b></a><small>round 2</small>" in page and "<b>Side</b></a><small>round" in page
    agora.post(f"/councils/{council}/end", data={"conversation_id": str(side["id"])})                   # Side ends with its own result
    found = councils.get(council)
    assert found["conversations"][-1]["ended"] and found["conversations"][-1]["outcome"] and not found["conversations"][0]["ended"]
    assert found["state"] == "Running" and found["outcome"] is None
    state = agora.get(f"/councils/{council}?view=discussion&conv={side['id']}").text.split('id="state"')[1].split("</section>")[0]
    assert ">Ended<" in state and ">Result<" in state and "respts" in state and ">New round</button>" in state
    page = agora.get(f"/councils/{council}?view=outcome").text
    assert "Each conversation's result" in page and "not every conversation has ended" in page
    agora.post(f"/councils/{council}/end", data={"conversation_id": str(main["id"])})                   # all ended: the council's result
    found = councils.get(council)
    assert found["state"] == "Ended" and found["outcome"] and not found["confirmed"]
    agora.post(f"/councils/{council}/round", data={"conversation_id": str(side["id"])})                 # go on in Side: the council runs again
    agora.quiet()
    found = councils.get(council)
    assert found["state"] == "Running" and found["outcome"] is None and found["conversations"][0]["ended"] and not found["conversations"][-1]["ended"]


@req("CL-24", "CL-27", "CL-28", "CL-29")
def test_CL24_CL27_CL28_CL29_the_rounds_stop_and_wait_then_the_result_is_edited_added_to_and_confirmed(agora):
    from agora import councils
    council = running(agora)
    found = councils.get(council)
    assert found["state"] == "Running" and found["resting"] and found["round"] == 2 and found["waiting"] == 1
    assert found["outcome"] is None                                                       # no result is written yet
    page = agora.get(f"/councils/{council}?view=discussion").text
    state = page.split('id="state"')[1].split("</section>")[0]                           # the panel beside the chat
    assert "Waits for you" in state and "No member has anything more to add." in state
    assert ">New round</button>" in state and ">End</button>" in state
    agora.post(f"/councils/{council}/round")                                              # go on: a new round, with everyone
    agora.quiet()
    found = councils.get(council)
    assert found["round"] == 3 and len([t for t in councils.talk(council) if t["round"] == 3 and t["sender"] == "agent"]) == 2
    assert found["resting"] and len([t for t in councils.talk(council) if t["sender"] == "agora"]) == 2
    agora.post(f"/councils/{council}/end")                                                # the owner ends it
    found = councils.get(council)
    assert found["state"] == "Ended" and found["waiting"] == 2
    assert "2 points, for you to confirm." in agora.get(f"/councils/{council}?view=discussion").text
    page = agora.get(f"/councils/{council}?view=outcome").text
    assert "<h2>Points</h2>" in page and "Confirm the result" in page
    assert "Start small" in page and "Agree" in page and "Left undecided" in page and "Raised by the members" in page
    assert "Not decided" in page and "all: <b>for</b>. Less risk." in page and "The members' own words" in page
    agora.post(f"/councils/{council}/point", data={"index": "1", "decision": "edit", "text": "Launch on a Monday"})
    agora.post(f"/councils/{council}/point", data={"index": "1", "decision": "reject"})
    agora.post(f"/councils/{council}/point-add", data={"text": "Tell the regulars first"})
    agora.post(f"/councils/{council}/confirm")
    found = councils.get(council)
    points = found["outcome"]
    assert [p["decided"] for p in points] == ["Accepted", "Rejected", "Accepted"] and found["confirmed"] and found["waiting"] == 0
    assert points[1]["text"] == "Launch on a Monday" and points[1]["versions"] == ["Which day to launch"]
    assert points[2]["text"] == "Tell the regulars first" and points[2]["raised_by"] == "you"
    r = agora.post(f"/councils/{council}/again", data={"members": "fresh", "outcome": "no"}, follow_redirects=False)
    other = int(location(r).split("/")[2].split("?")[0])
    from agora.db import connect
    with connect() as con:
        con.execute("update councils set question = 'When? [ask Builder]' where id = ?", (other,))
    agora.post(f"/councils/{other}/start")
    agora.quiet()
    assert councils.get(other)["state"] == "Running" and councils.get(other)["asks"] == 1
    agora.post(f"/councils/{other}/end")                                                  # ended early, while a question waits
    found = councils.get(other)
    assert found["state"] == "Ended" and found["asks"] == 0 and found["outcome"]
    assert councils.talk(other)[-1]["text"] == "You ended the conversation."


@req("CL-10")
def test_CL10_members_carry_out_work_only_where_the_owner_lets_them(agora):
    from agora import councils, prompts, runner, store
    council = running(agora)
    seat = councils.get(council)["members"][0]
    assert "You carry out work only where your permissions, below, say you can." in prompts.system("member")
    assert "What you cannot do: write files, run anything" in councils.brief(councils.get(council), seat)
    assert "Write" not in runner._member_tools(councils.get(council), seat)["allow"]
    councils.set_tools("member", seat["id"], ["read", "edit", "run"])               # the owner lets this member do the work
    found = councils.get(council)
    seat = found["members"][0]
    assert "The person lets you carry out work here" in councils.brief(found, seat)
    assert {"Write", "Bash"} <= set(runner._member_tools(found, seat)["allow"])
    assert "Write" not in runner._member_tools(found, found["members"][1])["allow"]      # and no other
    runner_agent = store.get_agent(seat["id"])
    assert runner_agent["mode"] == "member"


@req("CL-30")
def test_CL30_call_again_with_the_same_or_fresh_members_given_the_outcome_or_not(agora):
    from agora import councils
    council = ended(agora)
    assert "Same members" in agora.get(f"/councils/{council}?view=outcome").text
    r = agora.post(f"/councils/{council}/again", data={"members": "same", "outcome": "yes"}, follow_redirects=False)
    again = councils.get(int(location(r).split("/")[2].split("?")[0]))
    assert "earlier council's result" in again["shared_prompt"] and "Start small" in again["shared_prompt"]
    assert "You sat in the earlier council" in again["members"][0]["background"]
    r = agora.post(f"/councils/{council}/again", data={"members": "fresh", "outcome": "no"}, follow_redirects=False)
    fresh = councils.get(int(location(r).split("/")[2].split("?")[0]))
    assert not fresh["shared_prompt"] and "earlier council" not in fresh["members"][0]["background"]


@req("CL-32", "CL-33", "CL-34")
def test_CL32_CL33_CL34_timeline_spend_and_setup_picture(agora):
    from agora import councils
    council = running(agora)
    talk = councils.talk(council)
    agora.post(f"/councils/{council}/fork", data={"talk_id": str(talk[0]["id"]), "name": "B"})
    agora.post(f"/councils/{council}/end")
    page = agora.get(f"/visuals/council/{council}").text
    assert "Round 1 starts" in page and "Round 1 ends" in page and "Conclusion" in page
    assert page.count('class="hears"') >= 2                                  # a second line for the fork
    assert "It is less risky." in page                                       # a vote opens its reason
    assert "<h2>Spend</h2>" in page and "Builder" in page
    assert "<h2>Setup</h2>" in page and "Ask for a diagram" in page


@req("CL-01")
def test_a_long_question_gets_a_short_title_and_the_rest_folds(agora):
    from agora import councils
    step = planned(agora)
    long = "Which next step should we take? The options:\n- Check the terms: it may not be allowed. (done when: a note)\n- " + "Design it. " * 80
    council = a_council(agora, step["tasks"][1]["id"], question=long)
    found = councils.get(council)
    assert found["name"] == "Council: Which next step should we take?" and found["question"] == long.strip()
    page = agora.get(f"/councils/{council}").text
    assert "<h1>Council: Which next step should we take?</h1>" in page and "Full question" in page
    assert 'class="lead"' not in page                                # the title already is its first sentence: not said twice
    from agora.db import connect
    with connect() as con:
        con.execute("update councils set name = 'Council: Next step' where id = ?", (council,))
    assert '<p class="lead">Which next step should we take?</p>' in agora.get(f"/councils/{council}").text      # under a name of its own
    assert councils.short("Which day to launch?") == ("Which day to launch?", "")


@req("N-33")
def test_N33_an_agent_continues_its_session_is_sent_only_what_is_new_and_starts_fresh_when_the_record_changed(agora, monkeypatch):
    from agora import councils, sessions, store
    council = running(agora)                                                  # two rounds, then it waits
    found = councils.get(council)
    builder, conv = found["members"][0], found["conversations"][0]
    kept = sessions.of(builder["id"])
    assert len(kept) == 1 and (kept[0]["conversation_id"], kept[0]["provider"], kept[0]["busy"]) == (conv["id"], "stand-in", 0)
    mine = [t["id"] for t in councils.talk(council) if t["agent_id"] == builder["id"]]
    cost = store.costs(council_id=council)
    assert cost[mine[0]]["session"] == "fresh" and cost[mine[1]]["session"] == "continued"
    assert cost[mine[1]]["sent"] == 2                                         # the other member's turn and the round's question
    agora.post(f"/councils/{council}/conversation", data={"name": "Side", "member": [str(builder["id"])], "from": "canvas"})
    agora.quiet()
    assert {s["conversation_id"] for s in sessions.of(builder["id"])} == {c["id"] for c in councils.get(council)["conversations"]}
    agora.post(f"/councils/{council}/say", data={"conversation_id": str(conv["id"]), "text": "Think of Sundays."})
    agora.quiet()
    said = councils.talk(council, conv["id"])
    noted = next(t for t in said if t["agent_id"] == builder["id"] and "Sundays" in t["text"])
    assert store.costs(council_id=council)[noted["id"]]["session"] == "continued"
    yours = next(t for t in said if t["sender"] == "owner")
    agora.post(f"/councils/{council}/edit", data={"talk_id": str(yours["id"]), "text": "Think of Mondays."})
    agora.quiet()                                                             # the record changed: a fresh session, from the record
    again = next(t for t in councils.talk(council, conv["id"]) if t["agent_id"] == builder["id"] and "Mondays" in t["text"])
    assert store.costs(council_id=council)[again["id"]]["session"] == "fresh"
    monkeypatch.setattr(sessions, "OFF", {})
    other = a_council(agora, 2, question="When do we launch? [no session]")  # a provider that cannot keep sessions
    agora.post(f"/councils/{other}/start", data={})
    agora.quiet()
    assert "stand-in" in sessions.OFF and councils.get(other)["round"] == 2  # everything is sent, as before, and it runs
    assert all(c["session"] == "" for c in store.costs(council_id=other).values())


@req("N-34")
def test_N34_each_turn_shows_what_it_cost_in_four_parts_for_the_turn_and_so_far(agora):
    from agora import councils, store
    council = running(agora)
    found = councils.get(council)
    builder = found["members"][0]
    mine = [t["id"] for t in councils.talk(council) if t["agent_id"] == builder["id"]]
    cost = store.costs(council_id=council)
    first, second = cost[mine[0]], cost[mine[1]]
    assert first["turn"]["tokens"] == sum(first["turn"][p] for p in store.PARTS[:4]) > 0
    for part in store.PARTS:
        assert second["so_far"][part] == first["turn"][part] + second["turn"][part]       # so far: this member, this conversation
    page = agora.get(f"/councils/{council}?view=discussion").text
    assert page.count('class="rm cost"') == len(cost)
    for label in ("Turn cost", "New input", "Cache written", "Cache read", "Output", "This turn", "So far"):
        assert label in page
    assert "Session continued: only 2 new messages sent." in page
    first_agent = store.costs(agent_id=1)                                     # an agent you work with shows it on its messages
    assert first_agent and 'class="rm cost"' in agora.get("/agents/1").text


@req("CL-04", "CL-06", "CL-24")
def test_CL04_CL06_the_setup_names_the_council_writes_instructions_and_the_summarizer_sums_up(agora):
    from agora import councils, store
    step = planned(agora)
    council = councils.create(step["tasks"][1]["id"], "The output for the previous step was: a plan. Which day should we launch?", {
        "name": "Launch day", "shared_prompt": "Keep it practical.", "way": "Discussion",
        "seats": [{"name": "Builder", "role": "Builds", "background": "Has built sites.", "why": "Knows the work.",
                   "instructions": "You are Builder. Argue from what it takes to build."},
                  {"name": "Customer", "role": "Speaks for customers", "background": "Ran a shop.", "why": "Knows customers."}]})
    found = councils.get(council)
    assert found["name"] == "Council: Launch day" and found["shared_prompt"] == "Keep it practical."     # not the lead-in
    assert found["members"][0]["prompt"] == "You are Builder. Argue from what it takes to build." and not found["members"][1]["prompt"]
    assert found["moderator"]["name"] == "Summarizer" and found["moderator"]["votes"] == 0                # there by default
    assert "Argue from what it takes to build." in councils.full_prompt(found, found["members"][0])
    page = agora.get(f"/councils/{council}?view=members&seat={found['members'][0]['id']}").text
    assert "Argue from what it takes to build." in page and "These were written for Builder" in page
    agora.post(f"/councils/{council}/start", data={})
    agora.quiet()
    found = councils.get(council)
    said = councils.talk(council)
    sums = [t for t in said if t["sender"] == "moderator"]
    assert [t["whole"] for t in sums] == [0, 1] and sums[0]["round"] == 1 and sums[1]["text"] == "All in all: start small."
    assert found["round"] == 2 and found["resting"]                           # the summaries woke no one
    assert said.index(sums[1]) == len(said) - 2 and said[-1]["sender"] == "agora"      # the whole summary, then Agora's line
    heard = councils.seen_by(council, found["members"][0]["id"], found["conversations"][0]["id"])
    assert any(m["text"] == "Let us hear where you differ." for m in heard)           # members read it
    state = agora.get(f"/councils/{council}?view=discussion").text.split('id="state"')[1].split("</section>")[0]
    assert ">Summary<" in state and "All in all: start small." in state
    assert "summary of the conversation" in agora.get(f"/councils/{council}?view=discussion").text
    agora.post(f"/councils/{council}/round", data={})                         # nothing new was said: no second whole summary
    agora.quiet()
    assert len([t for t in councils.talk(council) if t["whole"]]) == 1


@req("CL-09")
def test_CL09_agora_writes_the_shared_prompt_from_ideas_and_earlier_tasks_and_the_owner_edits_it(agora):
    from agora import councils
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    page = agora.get(f"/councils/{council}?view=setup&sub=shared").text
    assert "Ask Agora" in page and "Earlier work" in page and 'name="task"' in page
    r = agora.post(f"/councils/{council}/shared-write", data={"idea": "Keep it practical", "task": ["1"]}, follow_redirects=False)
    assert location(r) == f"/councils/{council}?view=setup&sub=shared"
    found = councils.get(council)
    assert found["shared_draft"] == "A stand-in shared prompt from: Keep it practical With earlier work." and not found["shared_prompt"]
    page = agora.get(f"/councils/{council}?view=setup&sub=shared").text
    assert "It is not saved yet" in page and "A stand-in shared prompt from: Keep it practical" in page
    agora.post(f"/councils/{council}/shared", data={"shared_prompt": "Keep it practical, and short."})     # edited, then saved
    found = councils.get(council)
    assert found["shared_prompt"] == "Keep it practical, and short." and not found["shared_draft"]
    assert "Keep it practical, and short." in councils.full_prompt(found, found["members"][0])
    agora.post(f"/councils/{council}/shared-write", data={"idea": "Other"})
    agora.post(f"/councils/{council}/shared-drop", data={})
    found = councils.get(council)
    assert not found["shared_draft"] and found["shared_prompt"] == "Keep it practical, and short."         # dropped: what was there stays


@req("CL-05", "CL-06", "G-01")
def test_CL05_G01_a_member_and_the_summarizer_open_in_the_council_with_instructions_and_model(agora):
    from agora import councils, store
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    agora.post(f"/councils/{council}/moderator", data={})
    found = councils.get(council)
    mod, builder = found["moderator"], found["members"][0]
    for seat in (mod, builder):
        assert location(agora.get(f"/agents/{seat['id']}", follow_redirects=False)) == f"/councils/{council}?view=members&seat={seat['id']}"
    page = agora.get(f"/councils/{council}?view=members&seat={mod['id']}").text
    assert "You sum up a council" in page and "<summary>Edit</summary>" in page and ">Model</a>" in page and "&tab=files" not in page.split('class="tabs"')[1].split("</nav>")[0]
    agora.post(f"/councils/{council}/seat-own", data={"agent_id": str(mod["id"]), "prompt": "Only list the open questions."})
    assert councils.get(council)["moderator"]["prompt"] == "Only list the open questions."
    assert "Only list the open questions." in agora.get(f"/councils/{council}?view=members&seat={mod['id']}&tab=all").text
    model = agora.get(f"/councils/{council}?view=members&seat={builder['id']}&tab=model").text
    assert f'action="/agents/{builder["id"]}/settings"' in model and ">Spend limit</label>" in model
    r = agora.post(f"/agents/{builder['id']}/settings", data={"model": builder["model"], "effort": "", "limit_amount": "2", "limit_unit": "money"},
                   follow_redirects=False)
    assert location(r) == f"/councils/{council}?view=members&seat={builder['id']}&tab=model"
    assert store.get_agent(builder["id"])["limit_amount"] == 2
