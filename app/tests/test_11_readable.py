"""Requirement tests: readable replies."""

from helpers import agora, req, start  # noqa: F401
from test_6_council import running


@req("N-39")
def test_N39_messages_show_lists_tables_code_and_links_and_nothing_in_them_runs(agora):
    from agora import councils, md
    html = str(md.render("Lead\n\n- one **bold**\n- two `code`\n\n1. first\n2. second\n\n| A | B |\n|---|---|\n| x | y |\n\n"
                         "> quoted\n\n# Head\n\n[docs](https://example.com) and https://example.org/x.\n\n```\nprint(1)\n```\n"
                         "<script>alert(1)</script> [bad](javascript:alert(1)) snake_case_name"))
    assert "<ul><li>one <b>bold</b></li><li>two <code>code</code></li></ul>" in html
    assert '<ol start="1"><li>first</li><li>second</li></ol>' in html and "<th>A</th>" in html and "<td>x</td>" in html
    assert "<blockquote>quoted</blockquote>" in html and '<p class="mdh mdh1" role="heading" aria-level="3">Head</p>' in html
    assert '<a href="https://example.com" target="_blank" rel="noopener">docs</a>' in html and 'href="https://example.org/x"' in html
    assert '<pre class="code" data-lang=""><code>print(1)</code></pre>' in html
    assert "<script>" not in html and "&lt;script&gt;" in html and 'href="javascript' not in html and "snake_case_name" in html
    more = str(md.render("## Two\n\nUnder\n=====\n\n***both*** ~~gone~~ ==seen== \\*kept\\* 2*3*4 <u>u</u> <b>open\n\n"
                         "- a\n  - b\n    1. c\n- [x] done\n- [ ] open\n\n| L | M | R |\n|:--|:-:|--:|\n| `x|y` | m | 1<br>2 |\n\n"
                         "> **q**\n> - i\n\n~~~python\n*raw*\n~~~\n![pic](https://e.org/p.png) <https://e.org/a> [m](mailto:a@e.org)"))
    assert '<p class="mdh mdh2" role="heading" aria-level="4">Two</p>' in more and '<p class="mdh mdh1" role="heading" aria-level="3">Under</p>' in more
    assert "<b><i>both</i></b> <s>gone</s> <mark>seen</mark> *kept* 2*3*4 <u>u</u> &lt;b&gt;open" in more          # a tag left open stays text
    assert '<ul><li>a<ul><li>b<ol start="1"><li>c</li></ol></li></ul></li><li class="task"><input type="checkbox" disabled checked' in more
    assert '<th class="ta-c">M</th><th class="ta-r">R</th>' in more and '<td><code>x|y</code></td>' in more and '<td class="ta-r">1<br>2</td>' in more
    assert "<blockquote><p><b>q</b></p><ul><li>i</li></ul></blockquote>" in more
    assert '<pre class="code" data-lang="python"><code>*raw*</code></pre>' in more and "<img" not in more
    assert '<a href="https://e.org/p.png" target="_blank" rel="noopener">Picture: pic</a>' in more and 'href="mailto:a@e.org"' in more
    assert str(md.line("A **b** `c` <script>")) == "A <b>b</b> <code>c</code> &lt;script&gt;"                       # a line of a form
    start(agora)
    agora.post("/agents/1/messages", data={"text": "My points:\n- fast\n- cheap"})
    agora.quiet()
    assert "<ul><li>fast</li><li>cheap</li></ul>" in agora.get("/agents/1").text                     # in a conversation
    council = running(agora)
    seat = councils.get(council)["members"][0]
    councils.add_turn(council, 1, seat["id"], "Start small.\n\n| Day | Why |\n|---|---|\n| Monday | quiet |")
    page = agora.get(f"/councils/{council}?view=discussion").text                                    # and in a discussion
    assert '<div class="said md"><p class="lead1">Start small.</p><div class="mdtwrap"><table>' in page
    assert "<td>Monday</td>" in page
    councils.add_turn(council, 1, seat["id"], "I agree.\nVOTE: Start small | for | Less risk.")
    page = agora.get(f"/councils/{council}?view=discussion").text                                    # a vote shows once, under its turn
    assert "<p>I agree.</p>" in page and "Vote cast here: <b>P2 · Start small</b>" in page


@req("N-40")
def test_N40_the_first_line_stands_out_when_more_follows_and_a_long_message_opens_in_place(agora):
    from agora import md
    assert str(md.render("Main point.\n\nMore detail.")).startswith('<p class="lead1">Main point.</p>')
    assert str(md.render("Only this.")) == "<p>Only this.</p>"
    start(agora)
    agora.post("/agents/1/messages", data={"text": "Long. " * 120})
    agora.quiet()
    page = agora.get("/agents/1").text
    assert '<div class="said md fold brief" title="Click to show all of it">' in page
    assert ".said.md.fold:not(.open)" in agora.get("/static/extra/readable.css").text
