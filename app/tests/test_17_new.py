"""Requirement tests: New since, where the messages I have not seen start."""

from helpers import agora, planned, req  # noqa: F401
from test_6_council import ended


@req("N-44")
def test_N44_a_line_marks_what_came_since_i_last_looked_and_stays_while_the_page_updates(agora):
    from agora import councils, store
    planned(agora)
    agent = 2
    assert 'id="new"' not in agora.get(f"/agents/{agent}").text                      # a first visit: nothing is new
    store.add_message(agent, "owner", "Seen from my phone.")                         # my own message is never new
    store.add_message(agent, "agent", "A new answer while you were away.")
    page = agora.get(f"/agents/{agent}").text
    assert '<a href="#new">1 new since you last looked</a>' in page
    assert page.index('id="new"') < page.index("A new answer while you were away.")
    assert page.index("Seen from my phone.") < page.index('id="new"')
    store.add_message(agent, "agent", "One more, while you watch.")
    live = agora.get(f"/agents/{agent}?part=live").text
    assert '<a href="#new">2 new since you last looked</a>' in live                    # the line stays put while it updates
    assert live.index('id="new"') < live.index("A new answer while you were away.")
    assert 'id="new"' not in agora.get(f"/agents/{agent}").text                       # what came while I watched is seen

    council = ended(agora)
    member = councils.get(council)["members"][0]["id"]
    agora.get(f"/councils/{council}?view=discussion")
    turn = councils.add_turn(council, 1, member, "A turn while you were away.")
    page = agora.get(f"/councils/{council}?view=discussion").text
    assert '<a href="#new">1 new since you last looked</a>' in page
    assert page.index('id="new"') < page.index(f'id="t{turn}"')
