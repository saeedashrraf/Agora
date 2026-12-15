"""The Listener's chat: its full prompt, its thinking, its memory after a
Restore or an Edit, what it lists, and files and diagrams in messages."""

from helpers import req, agora, start  # noqa: F401


def _say(agora, text, **more):
    agora.post("/agents/1/messages", data={"text": text, **more})
    agora.quiet()


@req("G-13")
def test_G13_the_full_prompt_shows_every_part_and_an_edit_is_used_from_the_next_message(agora):
    from agora import providers, store
    start(agora)
    page = agora.get("/agents/1?view=prompt").text
    assert ">Conversation</a>" in page and ">Full prompt</a>" in page
    for part in (">Instructions</label>", 'id="fp-perms">Permissions</h3>', ">Messages</label>",
                 "You are an agent in the first step", "Read files", "Run commands", "The person said:", "You said:"):
        assert part in page, part
    assert 'action="/agents/1/prompt"' not in agora.get("/agents/1").text           # one place for the instructions
    shown = page.split('name="shown" value="')[1].split('"')[0]
    agora.post("/agents/1/full-prompt", data={"prompt": "Be very brief.", "perm": ["read", "web"],
                                             "messages": "The person said:\nA barber shop page, for walk-ins only.",
                                             "shown": shown})
    agent = store.get_agent(1)
    assert agent["prompt"] == "Be very brief." and "Bash" not in agent["tools"] and "Read" in agent["tools"]
    assert agent["context"].endswith("for walk-ins only.")
    assert store.messages(1)[-1]["sender"] == "agent"                                # nothing is sent by saving
    _say(agora, "Customers")
    held = providers.StandIn.held_last
    assert held[0] == {"sender": "context", "text": "The person said:\nA barber shop page, for walk-ins only."}
    assert held[1]["text"] == "Customers" and len(held) == 3                        # the edit, what came after it, its answer
    page = agora.get("/agents/1?view=prompt").text
    assert "for walk-ins only." in page and "Your edit, then what came after it." in page and ">Edited</span>" in page
    agora.post("/agents/1/full-prompt", data={"reset": "1"})
    agent = store.get_agent(1)
    assert agent["prompt"] is None and agent["tools"] is None and agent["context"] is None


@req("G-20")
def test_G20_its_thinking_is_kept_and_shown_under_its_answer(agora):
    from agora import store
    start(agora)
    answer = store.messages(1)[1]
    assert answer["thinking"].startswith("The stand-in does not think.")
    from agora.db import connect
    with connect() as con:                                                       # each call keeps its thinking too
        assert con.execute("select thinking from calls where message_id = ?", (answer["id"],)).fetchone()[0].startswith("The stand-in")
    page = agora.get("/agents/1").text
    assert '<details class="think"><summary>Thinking</summary>' in page and "The stand-in does not think." in page
    from agora import runner
    store.set_agent(1, "Thinking")                                       # while it works, its thinking shows as it comes
    runner._live[1] = runner.Live(store.get_agent(1)["project_id"])
    runner._live[1]["thinking"] = "Reading the idea first"
    runner._live[1]["steps"] = [{"tool": "Read", "input": "material/idea.md"}]
    page = agora.get("/agents/1").text
    assert "Reading the idea first" in page and "material/idea.md" in page
    runner._live.pop(1)


@req("G-21")
def test_G21_restore_and_edit_take_its_memory_back_to_the_turn_before(agora):
    from agora import providers, store
    start(agora)
    _say(agora, "Customers")
    _say(agora, "Make it weekly")
    msgs = store.messages(1)
    assert msgs[3]["point"] and msgs[3]["session"]
    agora.post(f"/messages/{msgs[4]['id']}/restore")                   # back to before "Make it weekly"
    _say(agora, "Make it monthly")
    held = [m["text"] for m in providers.StandIn.held_last]
    assert "Customers" in held and "Make it monthly" in held and "Make it weekly" not in held
    assert len(held) == 6                                              # its memory after its second answer, the new message, its answer
    msgs = store.messages(1)
    agora.post(f"/messages/{msgs[-2]['id']}/edit", data={"text": "Make it daily"})
    agora.quiet()
    held = [m["text"] for m in providers.StandIn.held_last]
    assert "Make it daily" in held and "Make it monthly" not in held and "Make it weekly" not in held


@req("G-21")
def test_G21_restore_and_edit_drop_the_answer_under_way(agora, monkeypatch):
    from agora import store
    start(agora)
    monkeypatch.setenv("AGORA_STANDIN_DELAY", "0.5")                    # its answer is still under way
    agora.post("/agents/1/messages", data={"text": "Make it weekly"})
    agora.post(f"/messages/{store.messages(1)[-1]['id']}/restore")
    agora.quiet()
    assert store.messages(1)[-1]["sender"] == "agent" and len(store.messages(1)) == 2   # no answer to the message taken back
    assert store.get_agent(1)["draft"] == "Make it weekly"
    agora.post("/agents/1/messages", data={"text": "Make it monthly"})
    agora.post(f"/messages/{store.messages(1)[-1]['id']}/edit", data={"text": "Make it daily"})
    agora.quiet()
    after = store.messages(1)[2:]
    assert [m["sender"] for m in after] == ["owner", "agent"]           # one answer, to the changed words
    assert after[0]["text"] == "Make it daily" and "Make it daily" in after[1]["text"]


@req("G-03", "G-18")
def test_G03_G18_it_lists_only_what_is_open_and_gives_and_reads_diagrams(agora):
    from agora import runner, store
    start(agora)
    prompt = runner.default_prompt(store.get_agent(1))
    assert "List only what is still open" in prompt and '"diagram"' in prompt and "Mermaid" in prompt
    _say(agora, "Draw me a diagram of it")
    page = agora.get("/agents/1").text
    assert 'class="line saydia' in page and 'data-lang="mermaid"' in page                  # its diagram, under its say-back
    _say(agora, "Like this:\n\nflowchart LR\n  A[Field] --> B[Papers]")
    mine = page = agora.get("/agents/1").text
    assert mine.count('data-lang="mermaid"') >= 2                                          # the owner's, drawn in the owner's message


@req("G-08")
def test_G08_files_attached_to_a_message_are_shown_in_it_and_read(agora):
    from agora import runner, store
    start(agora)
    agora.post("/agents/1/messages", data={"text": "Here are my notes"},
               files={"files": ("notes.md", b"# Notes\nWalk-ins only.", "text/markdown")})
    agora.quiet()
    page = agora.get("/agents/1").text
    assert 'class="filechip"' in page and ">notes.md</a>" in page
    assert "When the person attaches files, read them before you answer." in runner.default_prompt(store.get_agent(1))
