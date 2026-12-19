"""The Assistant: a box on every page that changes the project or Agora itself."""

import subprocess

import pytest

from helpers import req, agora  # noqa: F401
from agora import assistant


@pytest.fixture
def own_repo(agora, tmp_path, monkeypatch):
    """Agora's own code, stood in for by a small git folder, so nothing real is changed."""
    root = tmp_path / "agora-code"
    root.mkdir()
    for args in (["init", "-q"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "start"]):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    monkeypatch.setattr(assistant, "ROOT", root)
    assistant.state.update(thinking=False, problem="", restart="")
    return root


@req("N-42")
def test_every_page_has_the_assistant_and_it_keeps_one_conversation(agora, own_repo):
    for url in ("/", "/settings"):
        assert "data-assistant-open" in agora.get(url).text
    box = agora.get("/assistant").text
    assert "What to change" in box and "Memory" in box
    agora.post("/assistant/say", data={"text": "Remember that I like short names", "page_url": "/projects/1"})
    agora.quiet()
    box = agora.get("/assistant").text
    told = assistant.system()                                              # its brief and the glossary go with every request
    assert "How to answer him" in told and "Glossary: how Agora names things" in told
    assert "/projects/1" in box and "Thinking" in box and "$" in box          # the page, its thinking, its spend
    assistant.state.update(thinking=True, live={"thinking": "Reading the page first", "steps": [{"tool": "Read", "input": "web.py"}]})
    box = agora.get("/assistant").text                                     # while it works, its thinking shows as it comes
    assert "Reading the page first" in box and "web.py" in box
    assistant.state.update(thinking=False, live={})
    assert "Space used:" in box and assistant.context()["used"] > 0           # how full its memory is, as a ring
    plan = agora.get("/assistant?tab=compact").text                       # compact: Agora suggests a share and says what stays
    assert "Suggested:" in plan and "word for word" in plan and "Compact" in plan
    assert "I start again from nothing" in agora.get("/assistant?tab=compact&pct=0").text
    assistant.store.set_setting("assistant-context", {"used": 1, "window": 1000})   # a small limit, so older messages are summed up
    agora.post("/assistant/say", data={"text": "Second request " + "words " * 200, "page_url": "/"})
    agora.quiet()
    assert assistant.compact_plan(10)["summed"] > 0
    agora.post("/assistant/compact", data={"pct": "10"})
    told = assistant._history(assistant.messages())
    assert told[0]["text"].startswith("Earlier in this conversation, in short:") and assistant.store.setting("assistant-session", None) is None
    assert len(assistant.messages()) == 5                                  # the messages stay on screen, with a note
    agora.post("/assistant/compact", data={"pct": "0"})
    assert assistant._history(assistant.messages()) == []                 # 0: nothing but the memory file
    memory = agora.get("/assistant?tab=memory").text
    assert "short names" in memory and 'name="model"' in memory           # it remembers; its model can be chosen
    agora.post("/assistant/model", data={"model": "claude/other", "effort": "high"})
    assert assistant.choice()["model"] == "claude/other"
    agora.post("/assistant/reset")
    assert assistant.messages() == [] and assistant.memory() == ""


@req("N-43")
def test_a_change_to_agora_is_committed_can_be_undone_and_kept(agora, own_repo):
    agora.post("/assistant/say", data={"text": "write app/agora/static/note.txt", "page_url": "/"})
    agora.quiet()
    assert (own_repo / "app/agora/static/note.txt").exists()
    last = assistant.messages()[-1]
    assert last["commit_sha"] and last["files"] == ["app/agora/static/note.txt"]
    subject = subprocess.run(["git", "-C", str(own_repo), "log", "-1", "--format=%s"], capture_output=True, text=True).stdout.strip()
    assert subject == "Note file note.txt" and "COMMIT:" not in last["text"]    # named by the change, not shown to the owner
    assert assistant.state["restart"] == ""                               # look and text need no restart
    box = agora.get("/assistant").text
    assert "Undo" in box and "Keep" in box and "What it did" in box
    refused = agora.post("/assistant/keep").text                  # no GitHub here: said plainly, nothing lost
    assert "GitHub did not take it" in refused and assistant.unpushed() == 1
    agora.post(f"/assistant/undo/{last['id']}")
    assert not (own_repo / "app/agora/static/note.txt").exists() and assistant.messages()[-1]["undone"]
    agora.post("/assistant/say", data={"text": "write app/agora/logic.py", "page_url": "/"})
    agora.quiet()
    assert "start it again" in assistant.state["restart"]                 # logic: Agora must start again
