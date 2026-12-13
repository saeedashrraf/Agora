"""Requirement tests: prompt rules, word budgets and the reply shape."""

import re

from helpers import a_council, agora, planned, req  # noqa: F401


def told(text: str) -> str:
    """A prompt without its first line, which only names the mode for Agora."""
    return text.split("\n", 1)[1]


@req("N-35")
def test_N35_one_file_of_prompt_rules_and_every_prompt_agora_writes_within_its_budget(agora):
    from agora import councils, prompts, say_back
    rules = prompts.prompting()
    assert len(rules["rules"]) >= 5 and len(rules["shape"]) >= 3 and ("summarizer", "moderator") in rules["words"]
    limit = rules["budgets"]["Instructions"]
    for mode in prompts.PROMPTS:                                                  # every prompt of Agora's own
        assert prompts.words(told(prompts.system(mode))) <= limit, mode
    assert prompts.words(say_back.system_prompt([])) <= limit
    longest = prompts.turn_prompt("Changed your mind? Vote again, with your reason, on a VOTE line.", 3, "Money talk", 2)
    assert prompts.words(longest) <= rules["budgets"]["Turn"]
    step = planned(agora)
    council = councils.get(a_council(agora, step["tasks"][1]["id"]))
    parts = {p["label"]: p for p in councils.sent_parts(council, council["members"][0])}
    for label in ("Rules", "Way", "Others", "Permissions"):                      # the parts Agora writes for a member
        assert parts[label]["budget"] and not parts[label]["over"], label
    old = [w for _, w in rules["words"]]
    texts = [told(prompts.system(m)) for m in prompts.PROMPTS] + [say_back.system_prompt([])]
    texts += [p["text"] for p in councils.sent_parts(council, council["moderator"] or council["members"][0]) if not p["long"]]
    for text in texts:                                                            # the glossary's terms, not the old ones
        for word in old:
            assert not re.search(rf"\b{re.escape(word)}\b", text, re.I), word
    page = agora.get("/prompting").text
    assert "<h1>Prompt rules</h1>" in page and rules["rules"][0] in page and ">Within<" in page and ">Over<" not in page
    assert 'href="/prompting"' in agora.get("/settings").text


@req("N-36")
def test_N36_full_prompt_shows_each_part_against_its_budget_and_boxes_count_words(agora):
    from agora import councils
    step = planned(agora)
    council_id = a_council(agora, step["tasks"][1]["id"])
    seat = councils.get(council_id)["members"][0]
    tab = agora.get(f"/councils/{council_id}?view=members&seat={seat['id']}&tab=all").text
    assert "<b>Rules</b>" in tab and " / 220 words</span>" in tab and "<b>Names</b>" in tab and "<b>Reply</b>" in tab
    assert "words in all, about" in tab and "Every part is within its budget." in tab
    agora.post(f"/councils/{council_id}/seat-own", data={"agent_id": str(seat["id"]), "prompt": "Say more. " * 100})
    tab = agora.get(f"/councils/{council_id}?view=members&seat={seat['id']}&tab=all").text
    assert '<li class="over">' in tab and "<b>Instructions is over budget.</b>" in tab
    tell = agora.get(f"/councils/{council_id}?view=members&seat={seat['id']}&tab=tell").text
    assert 'id="sown" name="prompt" rows="8" data-budget="150"' in tell
    assert 'data-budget="120"' in agora.get(f"/councils/{council_id}?view=setup&sub=shared").text
    assert 'name="question" rows="2" required data-budget="60"' in agora.get(f"/tasks/{step['tasks'][1]['id']}").text
    js = agora.get("/static/extra/prompting.js").text
    assert "textarea[data-budget]" in js and "Long instructions are followed less well." in js


@req("N-37")
def test_N37_members_and_the_summarizer_get_the_reply_shape_and_forms_put_the_point_first(agora):
    from agora import councils, prompts, say_back
    step = planned(agora)
    council = councils.get(a_council(agora, step["tasks"][1]["id"]))
    shape = prompts.reply_shape()
    assert "at most 25 words" in shape and "at most seven points" in shape and "only when the person asks" in shape
    assert shape in councils.full_prompt(council, council["members"][0])
    assert shape in prompts.system("moderator")
    for mode in ("plan", "setup", "outcome"):
        assert "put the main point first" in prompts.system(mode) and shape not in prompts.system(mode)
    assert "put the main point first" in say_back.system_prompt([])


@req("N-38")
def test_N38_the_kinds_of_turn_are_sent_once_and_each_turn_carries_a_short_reminder(agora):
    from agora import councils, prompts
    step = planned(agora)
    council = councils.get(a_council(agora, step["tasks"][1]["id"]))
    full = councils.full_prompt(council, council["members"][0])
    assert full.count(prompts.MARKS) == 1
    turn = prompts.turn_prompt("What do you think, and why?", 1, "Everyone", 2)
    assert prompts.MARKS not in turn and turn.endswith(prompts.REMIND) and turn.startswith("Round 1, in the conversation Everyone.")
