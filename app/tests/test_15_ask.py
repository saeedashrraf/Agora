"""Requirement tests: Ask, answered from the project's own record."""

from helpers import agora, location, planned, req  # noqa: F401
from test_6_council import ended


@req("PR-23")
def test_PR23_ask_answers_from_the_best_passages_of_the_record_and_cites_them(agora):
    from agora import ask, councils, store
    council = ended(agora)
    councils.add_turn(council, 1, councils.get(council)["members"][0]["id"],
                      "Payments can wait: no provider to set up, and the first version ships sooner.")
    best = ask.search(1, "Why do payments wait?")
    assert best and "Payments can wait" in best[0]["text"] and best[0]["link"].startswith(f"/councils/{council}?view=discussion#t")
    assert len(best) <= ask.TOP and ask.search(1, "zebra xylophone") == []
    r = agora.post("/projects/1/ask", data={"question": "Why do payments wait?"}, follow_redirects=False)
    made = ask.asked(1)[0]
    assert location(r) == f"/projects/1/ask#a{made['id']}"
    assert made["answer"].startswith("From the record:") and made["cited"] == [1]
    assert "Payments can wait" in made["sent"] and "[1] Where:" in made["sent"] and "Do not guess." in made["sent"]
    agora.post("/projects/1/ask", data={"question": "zebra xylophone"})
    assert ask.asked(1)[0]["answer"].startswith("The record does not say.") and ask.asked(1)[0]["sources"] == []
    assert store.get_project(1)["spent_tokens"] > 0                                      # its spend counts toward the project


@req("PR-24")
def test_PR24_each_answer_shows_its_sources_what_was_sent_and_its_cost_newest_first(agora):
    planned(agora)
    agora.post("/projects/1/ask", data={"question": "What is the idea?"})
    agora.post("/projects/1/ask", data={"question": "Which tasks are in the plan?"})
    page = agora.get("/projects/1/ask").text
    assert page.index("Which tasks are in the plan?") < page.index("What is the idea?")      # newest first
    answer = page.split('class="slab card wide answer"')[1]
    assert '<a class="cite" href="#a2s1">1</a>' in answer and 'id="a2s1" class="cited"' in answer
    assert "What was sent, and what it cost" in answer and "tokens in" in answer and "<pre class=\"raw\">MODE: ask" in answer
    assert 'href="/projects/1/ask"' in agora.get("/projects/1").text
