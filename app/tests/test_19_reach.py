"""Requirement tests: In reach, the council's tabs and the message boxes stay on screen."""

from helpers import agora, planned, req  # noqa: F401
from test_6_council import ended


@req("N-45")
def test_N45_tabs_and_message_boxes_stay_in_reach(agora):
    planned(agora)
    council = ended(agora)
    css = agora.get("/static/extra/reach.css").text
    assert ".ctabs { position: sticky; top: 0;" in css and "#compose, #say { position: sticky; bottom: 0;" in css
    assert ".floatrun { bottom: calc(var(--reach, 0px)" in css and "#say { position: static;" in css
    assert ".chat .convs { display: flex; flex-wrap: wrap;" in css
    script = agora.get("/static/extra/reach.js").text
    assert '"--reach"' in script and "#compose, #say" in script
    page = agora.get(f"/councils/{council}?view=discussion").text
    assert "/static/extra/reach.css" in page and '<nav class="ctabs"' in page and 'id="say"' in page
    assert 'id="compose"' in agora.get("/agents/2").text
