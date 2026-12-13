"""Requirement tests: diagrams in chat."""

from helpers import agora, location, req, start  # noqa: F401
from test_6_council import running

FLOW = "Here is the flow.\n\n```mermaid\nflowchart LR\n  A[Pick a day] --> B[Save the booking]\n```"


@req("G-18")
def test_G18_a_diagram_in_a_message_is_drawn_in_place_with_its_source_a_click_away(agora):
    from agora import councils, store
    start(agora)
    store.add_message(1, "agent", FLOW)
    page = agora.get("/agents/1").text
    assert '<pre class="code" data-lang="mermaid"><code>flowchart LR\n  A[Pick a day] --&gt; B[Save the booking]</code></pre>' in page
    drawn = page.split('<div class="said md')[-1].split('<details class="rawbox">')[0]
    assert "```" not in drawn and "```mermaid" in page.split('<details class="rawbox">')[-1]   # fences only in the plain text
    council = running(agora)
    councils.add_turn(council, 1, councils.get(council)["members"][0]["id"], FLOW)
    assert 'data-lang="mermaid"' in agora.get(f"/councils/{council}?view=discussion").text   # and in a discussion
    js = agora.get("/static/extra/diagrams.js").text
    for said in ('"Source"', '"Larger"', "Could not draw this diagram; its source is below.", 'pre.code[data-lang="mermaid"]'):
        assert said in js, said


@req("G-19")
def test_G19_a_diagram_asked_for_from_a_conversation_is_drawn_there_and_kept_in_visuals(agora):
    from agora import visuals
    start(agora)
    compose = agora.get("/agents/1").text
    assert '<input type="hidden" name="back" value="/agents/1#dias">' in compose
    r = agora.post("/visuals/agent/1/ask", data={"text": "A flowchart of the booking", "back": "/agents/1#dias"}, follow_redirects=False)
    assert location(r) == "/agents/1#dias"                                                 # asking does not leave the conversation
    made = visuals.stored("agent", 1)
    assert made and made[0]["source"] == "You asked"
    page = agora.get("/agents/1").text
    card = page.split('id="dias"')[1].split('<div class="turn')[0]
    assert "drew what you asked" in card and 'data-lang="mermaid"' in card and 'href="/visuals/agent/1"' in card
    assert page.index('id="dias"') > page.index('id="m1"')                                 # at the time it was made
    assert made[0]["title"] in agora.get("/visuals/agent/1").text                          # and kept in Visuals
    r = agora.post("/visuals/agent/1/ask", data={"text": "A map", "back": "https://elsewhere.example"}, follow_redirects=False)
    assert location(r) == "/visuals/agent/1"                                               # only back to a page of Agora's own


@req("N-41")
def test_N41_diagrams_use_agoras_own_copy_of_the_library_loaded_only_where_needed(agora):
    from pathlib import Path
    import agora as package
    here = Path(package.__file__).parent
    assert (here / "static" / "vendor" / "mermaid.min.js").stat().st_size > 1_000_000
    assert "MIT" in (here / "static" / "vendor" / "mermaid.LICENSE.txt").read_text(encoding="utf-8")
    js = (here / "static" / "extra" / "diagrams.js").read_text(encoding="utf-8")
    assert '"/static/vendor/mermaid.min.js"' in js and 'securityLevel: "strict"' in js and "if (!found.length) return;" in js
    for name in ("visuals.html", "base.html", "_agent_live.html", "_council_live.html"):
        assert "cdn.jsdelivr" not in (here / "templates" / name).read_text(encoding="utf-8"), name
    start(agora)
    assert "mermaid.min.js" not in agora.get("/agents/1").text                             # not on every page: the script loads it
