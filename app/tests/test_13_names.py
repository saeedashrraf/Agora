"""Requirement tests: name check and the Glossary page."""

from helpers import agora, planned, req  # noqa: F401


@req("N-42")
def test_N42_a_name_is_checked_against_the_glossary_as_it_is_typed(agora):
    from agora import names
    got = names.check("The first version of it")
    assert "More than three words (rule 1)" in got["problems"] and "Starts with “The” (rule 1)" in got["problems"]
    assert got["better"] == ""                                      # "First version of it" still breaks rule 1
    assert names.check("The launch day.")["better"] == "Launch day"
    assert names.check("Launch day") == {"problems": [], "better": ""}
    assert names.check("Plan the launch.")["problems"] == ["A sentence, not a term (rule 3)"]
    assert names.check("Robust plan")["problems"] == ["Filler: robust (rule 5)"]
    assert agora.get("/names/check", params={"name": "Its spend limit"}).json() == {
        "problems": ["Starts with “Its” (rule 1)"], "better": "Spend limit"}
    step = planned(agora)
    assert '<input data-name-check id="nt-' in agora.get("/projects/1/steps/2").text                 # add a task
    assert '<input data-name-check id="sn" name="name" required>' in agora.get(f"/tasks/{step['tasks'][1]['id']}").text
    assert "<input data-name-check" in agora.get("/projects/new").text and "<input data-name-check" in agora.get("/projects/1/fork").text
    js = agora.get("/static/extra/names.js").text
    assert '"/names/check?name="' in js and "input[data-name-check]" in js and "Glossary: " in js


@req("N-43")
def test_N43_a_glossary_page_lists_the_rules_and_fixes_newest_first(agora):
    from agora import prompts
    rules, fixes = prompts.glossary()
    page = agora.get("/glossary").text
    assert "<h1>Glossary</h1>" in page and rules[0] in page and 'class="gfind"' in page
    newest = page.split('<tbody>')[1].split("</tr>")[0]
    assert f"<b>{fixes[-1][2]}</b>" in newest                                                        # newest first
    assert 'href="/glossary"' in agora.get("/settings").text
    assert 'link.href = "/glossary"' in agora.get("/static/extra/names.js").text
