"""Requirement tests: Find, by name and by what was said."""

from helpers import agora, planned, req  # noqa: F401
from test_6_council import ended


@req("F-29")
def test_F29_find_opens_from_a_button_on_every_page_and_from_the_keys(agora):
    planned(agora)
    for path in ("/", "/projects/1", "/projects/1/steps/1", "/tasks/1"):
        assert "data-find" in agora.get(path).text, path
    script = agora.get("/static/extra/find.js").text
    assert 'e.key.toLowerCase() === "k"' in script and 'e.key === "/"' in script and "ArrowDown" in script
    assert "Type a name, or words that were said." in agora.get("/find?part=1&q=").text


@req("F-30")
def test_F30_find_shows_names_then_what_was_said_with_the_words_marked(agora):
    from agora import councils
    from agora.db import connect
    council = ended(agora)
    with connect() as con:
        task = dict(con.execute("select * from tasks where id = 1").fetchone())
    member = councils.get(council)["members"][0]
    councils.add_turn(council, 1, member["id"], "Zebra stripes would make the booking page loud.")
    found = agora.get("/find?part=1&q=" + task["name"].split()[0]).text
    assert found.index("Names") < found.index(f'href="/tasks/{task["id"]}"') and "<mark>" in found
    said = agora.get("/find?part=1&q=zebra loud").text
    assert "Said" in said and f"?view=discussion#t" in said and "<mark>Zebra</mark>" in said
    assert f'<span class="fk">{member["name"]}</span>' in said and "in Which day to launch?, round " in said
    assert "Nothing has that name" in agora.get("/find?part=1&q=zebra quiet").text            # every word must be there
    page = agora.get("/find?q=zebra").text
    assert "<h1>Find</h1>" in page and "<mark>Zebra</mark>" in page
