"""Requirement tests: councils - calling one, its setup, its discussion and its outcome."""

import json

from helpers import a_council, agora, location, planned, req, start  # noqa: F401


def running(agora):
    """A council in step 2 whose first round has run. Returns its id."""
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    agora.post(f"/councils/{council}/start")
    agora.quiet()
    return council


@req("S-05")
def test_S05_the_owner_adds_one_or_more_agents_to_understanding(agora):
    from agora import store
    start(agora)
    assert "Add agents to Understanding" in agora.get("/projects/1/steps/1").text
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


@req("S-11")
def test_S11_call_a_council_asks_the_question_and_files_then_suggests_seats_and_way(agora):
    step = planned(agora)
    page = agora.get("/projects/1/steps/2").text
    assert "Call a council" in page and 'name="question"' in page and 'name="files"' in page
    council = a_council(agora, step["tasks"][1]["id"])
    setup = agora.get(f"/councils/{council}").text
    assert "Builder" in setup and "Customer" in setup and "Round table" in setup and "Agora recommends it" in setup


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
def test_CL01_CL02_three_cards_setup_discussion_outcome_with_what_each_says(agora):
    council = running(agora)
    page = agora.get(f"/councils/{council}").text
    assert "?view=setup" in page and "?view=discussion" in page and "?view=outcome" in page
    assert "2 members" in page and "Round table" in page and "1 pair hears each other" in page
    assert "Round 1, 2 messages" in page
    assert "Not there yet: the discussion has not ended." in page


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
def test_CL04_CL08_setup_is_a_canvas_with_two_kinds_of_line_and_the_recommended_setup(agora):
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    page = agora.get(f"/councils/{council}").text
    assert "The canvas" in page and 'class="hears"' in page and 'class="given"' in page
    assert "Solid lines: who hears whom. Dashed lines: who receives the shared prompt and the files." in page


@req("CL-05", "CL-06")
def test_CL05_CL06_each_seat_is_an_id_card_and_a_moderator_does_not_vote(agora):
    from agora import councils
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    agora.post(f"/councils/{council}/moderator")
    page = agora.get(f"/councils/{council}").text
    for shown in ("Builder", "Builds things", "Has built many small sites.", "Why it sits", "Opus 5.5", "Votes", "$0.00"):
        assert shown in page
    assert "Moderator: does not vote" in page and "Its prompt" in page
    assert councils.get(council)["moderator"]["votes"] == 0


@req("CL-07")
def test_CL07_add_seat_moderator_file_link_and_change_seats_before_and_while_running(agora):
    from agora import councils
    council = running(agora)
    agora.post(f"/councils/{council}/seat", data={"name": "Critic", "role": "Doubts", "votes": "no"})
    agora.post(f"/councils/{council}/moderator")
    agora.post(f"/councils/{council}/file", data={"path": "README.md"})
    agora.post(f"/councils/{council}/link", data={"link": "https://example.com"})
    found = councils.get(council)
    assert [s["name"] for s in found["seats"]][-2:] == ["Critic", "Moderator"]
    assert any(f["path"] == "README.md" for f in found["files"]) and found["links"] == ["https://example.com"]
    critic = found["seats"][2]["id"]
    agora.post(f"/run/agent/{critic}/stop")
    agora.post(f"/copy/agent/{critic}")
    agora.post(f"/delete/agent/{critic}", data={"confirm": "yes"})
    assert "Critic" not in [s["name"] for s in councils.get(council)["seats"]]


@req("CL-09", "CL-10", "N-17", "CL-35")
def test_CL09_CL10_N17_CL35_each_member_gets_four_things_and_only_its_files(agora):
    from agora import councils, store
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"], files="")
    found = councils.get(council)
    builder, customer = found["members"]
    store.inside(1, "secret.md").write_text("Only for the builder")
    agora.post(f"/councils/{council}/file", data={"path": "secret.md", "member": [str(builder["id"])]})
    agora.post(f"/councils/{council}/way", data={"way": "Round table", "shared_prompt": "Be brief."})
    found = councils.get(council)
    mine, theirs = councils.brief(found, builder), councils.brief(found, customer)
    assert "Only for the builder" in mine and "Only for the builder" not in theirs
    assert "Be brief." in mine and "Turns pass in this order: Builder, Customer." in mine
    for part in ("Your background", "Rules that matter", "Who else is present", "What you can do", "What you cannot do"):
        assert part in theirs
    page = agora.get(f"/councils/{council}").text
    assert "secret.md" in page and "Given to: Builder" in page


@req("CL-11")
def test_CL11_way_with_reason_and_definition_generate_from_a_rough_idea_and_all_stay_visible(agora):
    from agora import councils, prompts
    step = planned(agora)
    council = a_council(agora, step["tasks"][1]["id"])
    page = agora.get(f"/councils/{council}").text
    assert "Agora recommends it: Each view is heard in turn." in page and "Combining ways is not drawn yet" in page
    assert prompts.WAY_MEANS["Round table"] in page                              # the chosen way's definition
    agora.post(f"/councils/{council}/way", data={"way": "Debate", "definition": prompts.WAY_MEANS["Round table"]})
    found = councils.get(council)
    assert found["way"] == "Debate" and found["definition"] == prompts.WAY_MEANS["Debate"]   # the body follows the title
    assert "Agora recommended Round table, not this:" in agora.get(f"/councils/{council}").text
    agora.post(f"/councils/{council}/way", data={"way": "Vote", "definition": "My own rules."})
    assert councils.get(council)["definition"] == "My own rules."
    assert agora.post(f"/councils/{council}/way", data={"way": "Shouting"}).status_code == 409
    agora.post(f"/councils/{council}/generate", data={"idea": "keep it to two rounds"})
    found = councils.get(council)
    assert "keep it to two rounds" in found["definition"] and "keep it to two rounds" in found["shared_prompt"]
    agora.post(f"/councils/{council}/generate", data={"idea": ""})                # an empty idea is fine
    assert councils.get(council)["shared_prompt"] == "A stand-in shared prompt."
    seat = councils.get(council)["members"][0]
    agora.post(f"/councils/{council}/seat-prompt", data={"agent_id": str(seat["id"]), "idea": "be the sceptic"})
    found = councils.get(council)
    sent = councils.full_prompt(found, found["members"][0])
    assert "be the sceptic" in sent and "Who else is present" in sent and found["definition"] in sent   # its brief stays
    agora.post(f"/councils/{council}/start")
    agora.quiet()
    agora.post(f"/councils/{council}/end")
    for view in ("setup", "discussion", "outcome"):                              # during and after
        page = agora.get(f"/councils/{council}?view={view}").text
        assert f'href="/councils/{council}?view=setup#way"' in page and ">Vote</a>" in page
    setup = agora.get(f"/councils/{council}?view=setup").text
    assert "be the sceptic" in setup and "A stand-in shared prompt." in setup and "Generate its prompt" in setup
    assert "The full prompt it is sent" in agora.get(f"/agents/{seat['id']}").text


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
    assert "Three views" in agora.get(f"/councils/{other}").text
    agora.post(f"/councils/{other}/use-setup", data={"setup_id": str(councils.setups()[0]["id"])})
    assert [s["name"] for s in councils.get(other)["members"]] == ["Builder", "Customer", "Critic"]


@req("CL-14")
def test_CL14_a_change_while_running_stops_the_round_and_starts_it_again(agora):
    from agora import councils
    council = running(agora)
    before = [t["id"] for t in councils.talk(council)]
    assert councils.get(council)["round"] == 1 and len(before) == 2
    agora.post(f"/councils/{council}/seat", data={"name": "Critic", "role": "Doubts"})
    agora.quiet()
    talk = councils.talk(council)
    assert all(t["id"] not in before for t in talk)                         # the round's words were thrown away
    assert {t["speaker"] for t in talk} == {"Builder", "Customer", "Critic"} and councils.get(council)["round"] == 1


@req("CL-15", "CL-16", "CL-17", "CL-18")
def test_CL15_to_CL18_a_chat_with_all_messages_first_words_unchanged_rounds_alone_votes(agora):
    from agora import councils
    council = running(agora)
    page = agora.get(f"/councils/{council}?view=discussion").text
    assert 'class="convs' in page and "All messages" in page and 'class="slab card members"' in page
    assert page.index("All messages") < page.index(">Everyone")
    assert "in Everyone," in page and "Round 1" in page and "written alone" in page
    assert "Vote cast here: <b>Which day to launch?</b>, for. It is less risky." in page
    raw = councils.talk(council)[0]["text"]
    assert raw.startswith("Builder here.") and raw in page.replace("&#39;", "'")


@req("CL-19")
def test_CL19_write_in_any_conversation_mention_a_member_and_write_as_one(agora):
    from agora import councils
    council = running(agora)
    found = councils.get(council)
    conv = found["conversations"][0]["id"]
    customer = found["members"][1]["id"]
    agora.post(f"/councils/{council}/say", data={"conversation_id": str(conv), "text": "@Customer your view?"})
    agora.quiet()
    last = councils.talk(council)[-1]
    assert last["speaker"] == "Customer"
    agora.post(f"/councils/{council}/say", data={"conversation_id": str(conv), "text": "As the builder", "as_agent": str(found["members"][0]["id"])})
    assert councils.talk(council)[-1]["as_name"] == "Builder" and customer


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
    first, second = councils.talk(council)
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
    agora.post(f"/councils/{council}/path", data={"path_id": "0"})
    assert councils.get(council)["path_id"] == 0


@req("CL-23")
def test_CL23_a_members_question_shows_options_and_room_for_an_answer(agora):
    from agora import councils
    council = running(agora)
    councils.add_turn(council, 1, councils.get(council)["members"][0]["id"],
                      "I need to know.\nASK: Open on Sundays? | Yes | No", False)
    page = agora.get(f"/councils/{council}?view=discussion").text
    assert "Builder asks you:</b> Open on Sundays?" in page and 'value="Yes"' in page and "Or your own answer" in page
    assert councils.get(council)["waiting"] == 1


@req("CL-24", "CL-27", "CL-28", "CL-29")
def test_CL24_CL27_CL28_CL29_another_round_end_points_votes_and_deciding(agora):
    from agora import councils
    council = running(agora)
    agora.post(f"/councils/{council}/round")
    agora.quiet()
    assert councils.get(council)["round"] == 2
    agora.post(f"/councils/{council}/end")
    page = agora.get(f"/councils/{council}?view=outcome").text
    assert "Start small" in page and "Agree" in page and "Open question" in page and "Raised by the members" in page
    assert "Not decided" in page and "all: <b>for</b>. Less risk." in page and "The members' own words" in page
    agora.post(f"/councils/{council}/point", data={"index": "1", "decision": "edit", "text": "Launch on a Monday"})
    agora.post(f"/councils/{council}/point", data={"index": "0", "decision": "accept"})
    agora.post(f"/councils/{council}/point", data={"index": "1", "decision": "reject"})
    points = councils.get(council)["outcome"]
    assert points[0]["decided"] == "Accepted" and points[1]["decided"] == "Rejected"
    assert points[1]["text"] == "Launch on a Monday" and points[1]["versions"] == ["Which day to launch"]


@req("CL-26")
def test_CL26_members_discuss_and_never_carry_out_the_work(agora):
    from agora import councils, prompts, runner, store
    council = running(agora)
    seat = councils.get(council)["members"][0]
    assert "You do not carry out the work" in prompts.system("member")
    assert "What you cannot do: write files, run anything" in councils.brief(councils.get(council), seat)
    runner_agent = store.get_agent(seat["id"])
    assert runner_agent["mode"] == "member"


@req("CL-30")
def test_CL30_call_again_with_the_same_or_fresh_members_given_the_outcome_or_not(agora):
    from agora import councils
    council = running(agora)
    agora.post(f"/councils/{council}/end")
    assert "The same members" in agora.get(f"/councils/{council}?view=outcome").text
    r = agora.post(f"/councils/{council}/again", data={"members": "same", "outcome": "yes"}, follow_redirects=False)
    again = councils.get(int(location(r).split("/")[2].split("?")[0]))
    assert "earlier council's outcome" in again["shared_prompt"] and "Start small" in again["shared_prompt"]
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
    assert "What each member spent" in page and "Builder" in page
    assert "The setup" in page and "Ask for your own" in page
