"""Requirement tests: Replay, a council round by round."""

from helpers import agora, req  # noqa: F401
from test_6_council import ended


def _turn(council, member, round_, text):
    from agora.db import connect
    with connect() as con:
        conv, path = con.execute("select v.id, c.path_id from conversations v join councils c on c.id = v.council_id"
                                 " where v.council_id = ? order by v.id limit 1", (council,)).fetchone()
        return con.execute("insert into talk (council_id, conversation_id, round, agent_id, sender, text, path_id)"
                           " values (?, ?, ?, ?, 'agent', ?, ?)", (council, conv, round_, member, text, path)).lastrowid


@req("CL-38")
def test_CL38_replay_shows_each_round_and_every_vote_linked_to_its_turn(agora):
    council = ended(agora)
    assert f'href="/councils/{council}/replay">Replay</a>' in agora.get(f"/councils/{council}?view=discussion").text
    page = agora.get(f"/councils/{council}/replay").text
    assert 'data-replay' in page and 'type="range" min="1" max="2"' in page and "Round 2 of 2" in page
    assert "data-play" in page and 'class="rgrid"' in page and f'href="/councils/{council}?view=discussion#t' in page
    assert "After round 2:" in page and "for</b>" in page
    assert "replay.js" in page


@req("CL-39")
def test_CL39_replay_marks_each_change_of_vote_with_its_reason(agora):
    from agora import councils
    council = ended(agora)
    first, second = [m for m in councils.get(council)["members"] if m["votes"]][:2]        # both voted for in round 1
    point = next(v["point"] for t in councils.talk(council) for v in t["votes"])
    _turn(council, first["id"], 3, f"The shop asked for deposits.\nVOTE: {point} | against | No-shows cost the shop money.")
    _turn(council, second["id"], 3, f"Still for.\nVOTE: {point} | for | It is less risky.")
    _turn(council, second["id"], 4, f"Fine.\nVOTE: {point} | against | I agree with the others.")
    page = agora.get(f"/councils/{council}/replay").text
    assert "2 changes of vote, 1 towards what most of the others had voted" in page
    assert f"<b>{first['name']}</b>, round 3: for → <b>against</b>" in page and "No-shows cost the shop money." in page
    second_line = page.split(f"<b>{second['name']}</b>, round 4:")[1].split("</li>")[0]
    assert "Towards most of the others" in second_line and "I agree with the others." in second_line
    assert page.count("rv against changed") == 2
