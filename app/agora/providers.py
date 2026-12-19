"""Asking the models.

A provider does two things: it lists the models it offers, each with the
effort levels that model has, and it takes a system prompt and a
conversation and brings back the model's answer. Everything else in Agora
talks to this one small shape, so a provider can be swapped without
touching the rest.
"""

import asyncio
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote_plus

from . import config, prompts, say_back


@dataclass
class Reply:
    text: str                 # exactly what the model returned
    tokens_in: int = 0        # tokens read, new ones only
    tokens_out: int = 0       # tokens written
    cache_write: int = 0      # tokens put in the prompt cache
    cache_read: int = 0       # tokens read back from the prompt cache
    looked_up: list[dict] = field(default_factory=list)  # {kind, label, target}
    form: dict | None = None  # the filled-in form, when one was asked for and the provider held the model to it
    session: str | None = None  # the provider's id to continue this conversation from, when a session was asked for
    thinking: str = ""        # the model's thinking in this turn, as the provider shows it
    steps: list[dict] = field(default_factory=list)  # {tool, input, result}: what it did inside the turn
    point: str | None = None  # the last entry of this turn in its session: its memory can go back to here
    context: int = 0          # tokens in its memory at the end of the turn, where the provider says
    window: int = 0           # the most its memory holds, where the provider says

    @property
    def tokens(self) -> int:
        return self.tokens_in + self.tokens_out + self.cache_write + self.cache_read

    def money(self, input_per_m: float, output_per_m: float,
              cache_write_per_m: float | None = None, cache_read_per_m: float | None = None) -> float:
        """What the call costs at these prices, per million tokens. Without the
        model's own cache prices, the cache is priced at Anthropic's usual
        rates: writing at 1.25 times the input price, reading at 0.1 times."""
        write = input_per_m * 1.25 if cache_write_per_m is None else cache_write_per_m
        read = input_per_m * 0.1 if cache_read_per_m is None else cache_read_per_m
        return (self.tokens_in * input_per_m + self.cache_write * write + self.cache_read * read
                + self.tokens_out * output_per_m) / 1e6


# The tools an agent may use to look things up. It can read, search and open
# pages, and cannot change anything.
LOOK_TOOLS = ["Read", "Glob", "Grep", "WebSearch", "WebFetch"]
NO_TOOLS = ["Bash", "Write", "Edit", "MultiEdit", "NotebookEdit", "Task", "TodoWrite"]
# A working agent may also write files and run commands, inside the project folder only.
WORK_TOOLS = LOOK_TOOLS + ["Write", "Edit", "MultiEdit", "Bash", "PowerShell"]   # PowerShell is Claude Code's shell on Windows


@dataclass
class Model:
    id: str                   # the exact version, e.g. claude-opus-5-5
    name: str                 # e.g. Opus 5.5
    about: str                # what the provider says of it, prices included
    efforts: list[str]        # the effort levels it offers; empty if none
    provider: str = "claude"  # claude, openai or gemini


class ProviderError(Exception):
    """The provider could not answer. The message is shown to the person."""


async def list_models() -> list[Model]:
    """Ask Claude Code which models it offers. Nothing here is a fixed list.

    Listing models calls no model and uses none of the plan, so the stand-in
    asks Claude Code too."""
    try:
        from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient
    except ImportError as error:
        raise ProviderError(
            "The Claude Agent SDK is not installed. Run: pip install claude-agent-sdk"
        ) from error
    try:
        options = ClaudeAgentOptions(max_turns=1, allowed_tools=[])
        async with ClaudeSDKClient(options=options) as client:
            info = await client.get_server_info() or {}
    except Exception as error:  # the SDK raises several kinds; all mean "no list"
        raise ProviderError(f"Claude Code did not give its list of models: {error}") from error

    entries = info.get("models") or []
    # "Default" names the same version as another entry; keep the named one.
    entries.sort(key=lambda e: e.get("value") == "default")
    models, seen = [], set()
    for entry in entries:
        model_id = entry.get("resolvedModel") or entry.get("value")
        if not model_id or model_id in seen:
            continue
        seen.add(model_id)
        about = str(entry.get("description") or "")
        name, _, rest = about.partition(" · ")   # "Opus 5.5 · Best for ... · $4/$20 per Mtok"
        if not rest or entry.get("value") == "default":
            name, rest = str(entry.get("displayName") or model_id), about
        efforts = entry.get("supportedEffortLevels") if entry.get("supportsEffort", True) else []
        models.append(Model(id=model_id, name=name, about=rest,
                            efforts=[str(e) for e in efforts or []]))
    if not models:
        raise ProviderError("Claude Code gave an empty list of models.")
    return models


async def plan_usage() -> dict:
    """How much of the person's Claude plan is used, as Claude Code reports it:
    rows such as the 5-hour window, the weekly windows, and a model's own
    weekly window. Claude Code marks this request experimental."""
    try:
        from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient
        options = ClaudeAgentOptions(max_turns=1, allowed_tools=[])
        async with ClaudeSDKClient(options=options) as client:
            answer = await client._query._send_control_request(
                {"subtype": "get_usage", "skip_behaviors": True}, timeout=30)
    except Exception as error:
        raise ProviderError(f"Claude Code did not give the plan usage: {error}") from error
    return read_plan_usage(answer or {})


def read_plan_usage(answer: dict) -> dict:
    """Turn Claude Code's answer into rows to show: label, percent, resets."""
    limits = answer.get("rate_limits")
    rows = []
    if isinstance(limits, dict) and isinstance(limits.get("limits"), list):
        for row in limits["limits"]:   # the server's own rows, shown as sent
            scope = row.get("scope") or {}
            scoped = (scope.get("model") or scope.get("surface") or {}).get("display_name")
            label = {"session": "5-hour window", "weekly_all": "Weekly, all models"}.get(row.get("kind"))
            if not label:
                label = f"Weekly, {scoped}" if scoped else str(row.get("kind") or "Limit").replace("_", " ")
            rows.append({"label": label, "percent": row.get("percent"), "resets_at": row.get("resets_at"),
                         "severity": row.get("severity") or "normal"})
    elif isinstance(limits, dict):     # the older shape: one entry per window
        names = {"five_hour": "5-hour window", "seven_day": "Weekly, all models",
                 "seven_day_opus": "Weekly, Opus", "seven_day_sonnet": "Weekly, Sonnet"}
        for key, value in limits.items():
            if isinstance(value, dict) and value.get("utilization") is not None:
                label = names.get(key) or "Weekly, " + key.removeprefix("seven_day_").replace("_", " ").title()
                rows.append({"label": label, "percent": value.get("utilization"),
                             "resets_at": value.get("resets_at"), "severity": "normal"})
    return {"available": bool(answer.get("rate_limits_available")) and bool(rows),
            "plan": answer.get("subscription_type"), "rows": rows}


# Where each provider publishes its prices. Read at the start and on Refresh.
CLAUDE_PRICES_URL = "https://platform.claude.com/docs/en/about-claude/pricing.md"


async def published_prices() -> dict[str, dict]:
    """Claude's prices as Anthropic publishes them, by model name ('Opus 5.5'):
    dollars per million tokens in, out, cache write (5 minutes) and cache hit."""
    import urllib.request

    def fetch() -> str:
        request = urllib.request.Request(CLAUDE_PRICES_URL, headers={"User-Agent": "Agora"})
        with urllib.request.urlopen(request, timeout=20) as answer:
            return answer.read().decode("utf-8")

    try:
        text = await asyncio.to_thread(fetch)
    except Exception as error:
        raise ProviderError(f"Could not read Claude's prices from {CLAUDE_PRICES_URL}: {error}") from error
    found = read_published_prices(text)
    if not found:
        raise ProviderError(f"No prices found at {CLAUDE_PRICES_URL}; the page may have changed.")
    return found


def read_published_prices(text: str) -> dict[str, dict]:
    """Read the 'Model pricing' table: Model | input | 5m cache write | 1h cache
    write | cache hit | output. A model listed twice (by prompt length) keeps
    its first, shorter-prompt row."""
    section = text.split("## Model pricing", 1)[-1].split("\n## ", 1)[0]
    found = {}
    for line in section.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6 or not cells[0].startswith("Claude "):
            continue
        name = re.sub(r"\s*\(.*$", "", cells[0]).removeprefix("Claude ").strip()
        money = [re.search(r"\$([\d.]+)", c) for c in cells[1:6]]
        if name in found or not all(money):
            continue
        given, write5, _write1h, hit, out = (float(m.group(1)) for m in money)
        found[name] = {"input_per_m": given, "output_per_m": out,
                       "cache_write_per_m": write5, "cache_read_per_m": hit}
    return found


def prices_in(about: str) -> tuple[float, float] | None:
    """Read '$4/$20 per Mtok' from what Claude Code says of a model."""
    found = re.search(r"\$([\d.]+)\s*/\s*\$([\d.]+)\s*per\s*Mtok", about)
    return (float(found.group(1)), float(found.group(2))) if found else None


def _stand_in_mode(mode: str, system: str, messages: list[dict], folder: str | None, work: bool) -> "Reply":
    """Canned answers for the agents after Understanding. A working stand-in
    really writes a file and says what it ran, so What it made can be tried."""
    last = messages[-1]["text"] if messages else ""
    first = messages[0]["text"] if messages else ""
    if first.startswith("Handover from earlier work:") and "\n\n---\n\n" in first:
        first = first.split("\n\n---\n\n", 1)[1]        # the item itself, below its handover
    done: list[dict] = []
    if mode == "herald":
        listed = re.findall(r"^- (docs/\S+): (.+)$", last, re.M)
        item = re.search(r"^(?:Step|Task|Subtask): (.+)$", last, re.M)
        name = item.group(1) if item else "this item"
        if "[ask]" in name and "The person chose" not in last:
            answer = {"brief": "", "files": [], "question": {"text": f"Which earlier work should {name.split(',')[0]} use?",
                                                              "options": [title for _, title in listed]}}
        else:
            chosen = re.search(r"The person chose this earlier work: (.+?)\. Write", last)
            keep = [p for p, title in listed if not chosen or title in chosen.group(1)]
            answer = {"brief": f"Earlier work is done: {len(listed)} result file{'s' if len(listed) != 1 else ''}. "
                               "This is a stand-in, so the brief is canned.", "files": keep[-3:], "question": None}
    elif mode == "plan" and "[ordered]" in first:          # a plan with an order, a council and job titles
        answer = {"plan": {
            "success": ["The study names one model."],
            "tasks": [{"name": "Survey", "end": "Five models are listed and scored.", "after": [],
                       "subtasks": [{"name": "List the models", "by": "agent", "who": "Research scientist", "after": [],
                                     "success": "Five are listed.", "checks": [], "requirements": ["Each has a source"]},
                                    {"name": "Score the models", "by": "agent", "who": "Research scientist", "after": ["List the models"],
                                     "success": "Each is scored.", "checks": [], "requirements": ["Same criteria for all"]}]},
                      {"name": "Pick the model", "end": "One model is chosen, with a backup.", "after": [],
                       "by": "council", "who": "Model review board", "subtasks": []},
                      {"name": "Write-up", "end": "One page a reader can act on.", "after": ["Survey", "Pick the model"],
                       "subtasks": [{"name": "Write the page", "by": "agent", "who": "Technical writer", "after": [],
                                     "success": "It names the model.", "checks": [], "requirements": ["Lists open risks"]}]}],
            "checks": []}, "question": None}
    elif mode == "plan":
        changed = [m["text"] for m in messages[1:] if m["sender"] == "owner"]
        answer = {"plan": {
            "success": ["The first version works end to end."] + ([f"Changed as asked: {changed[-1]}"] if changed else []),
            "tasks": [{"name": "Build the first version", "end": "It runs and its tests pass.", "agents": 2, "councils": 0,
                       "subtasks": [{"name": "Write the page", "success": "The page shows the bookings.",
                                     "checks": ["Open the page"], "requirements": ["Lists the bookings", "Works on a phone"]},
                                    {"name": "Store the bookings", "success": "Bookings are kept.",
                                     "checks": ["Restart and look"], "requirements": ["Kept after a restart"]}]},
                      {"name": "Write the guide", "end": "A short guide exists.", "agents": 1, "councils": 0,
                       "subtasks": [{"name": "Write the guide", "success": "A newcomer can follow it.",
                                     "checks": [], "requirements": ["Covers the first run"]}]}],
            "checks": [{"text": "Run the tests", "why": "They show it works."},
                       {"text": "Open it on a phone", "why": "Most people book from a phone."}]},
            "question": None}
    elif mode == "options":
        answer = {"options": [{"name": "Add payments", "reason": "People asked to pay when they book.", "end": "A booking can be paid."},
                              {"name": "Send reminders", "reason": "Fewer people miss their time.", "end": "A reminder goes out a day before."}]}
    elif mode in ("work", "join"):
        if mode == "join" or last.startswith(prompts.START_WORK) or "Sent back" in last:
            name = re.sub(r"[^a-z0-9]+", "-", first.splitlines()[0].lower()).strip("-")[:40] or "work"
            target = f"work/{'joined' if mode == 'join' else name}.md"
            if folder and work:
                (Path(folder) / target).parent.mkdir(parents=True, exist_ok=True)
                (Path(folder) / target).write_text(f"# {first.splitlines()[0]}\n\nDone by a stand-in.\n", encoding="utf-8")
            done = [{"kind": "wrote", "label": target, "target": target}, {"kind": "ran", "label": "ls work", "target": ""}]
            count = len(re.findall(r"^\d+\. ", first, re.M))
            answer = {"report": {"summary": f"Wrote {target}.", "checked": ["The file is there."],
                                 "ran": ["ls work"], "met": list(range(1, count + 1))}}
        else:
            answer = {"understood": "I will do this: " + first.splitlines()[0], "assumptions": ["Plain files are enough."],
                      "flags": [], "question": None}
    elif mode == "check":
        answer = {"verdict": {"met": True, "notes": "It does what it says.", "checked": ["Read the file"],
                              "ran": ["ls work"], "disagree": []}}
    elif mode == "ways":
        answer = {"way": "Put the parts in one folder and link them from the README."}
    elif mode == "whole":
        lines = re.findall(r"^- (.+)$", last.split("Success:\n")[-1].split("\n\n")[0], re.M)
        answer = {"lines": [{"line": l, "result": "Met", "evidence": "Looked at the files."} for l in lines],
                  "disagree": [{"checker": "The guide is short.", "worker": "The guide covers the first run."}]}
    elif mode == "member":
        name = re.search(r"You are (\w+)", system)
        who = name.group(1) if name else "A member"
        point = re.search(r"Question: (.+)", system)
        mine = [n for n, m in enumerate(messages) if m["sender"] == "agent" and not m["text"].startswith("ASK:")]
        since = [m["text"] for m in messages[mine[-1] + 1:-1]] if mine else []
        if "called a vote on" in last:                       # a vote is held: it votes, with a reason
            found = re.search(r"VOTE: (P\d+)", last)
            return Reply(text=f"VOTE: {found.group(1) if found else 'P1'} | for | It holds up.", tokens_in=_count(system, messages), tokens_out=8)
        if f"[chatty {who}]" in system and mine:             # a member that forgets the first word
            text = "Yes, nothing to share anymore."
        elif f"[ask {who}]" in system and "Round 1," in last and "The person answered you" not in last:
            text = "ASK: Open on Sundays? | Yes | No"
        elif not mine:
            text = f"{who} here. I think we should start small."
            if "Do not vote yet" not in last:
                text += f"\nVOTE: {point.group(1) if point else 'Start small'} | for | It is less risky."
        elif "Vote now" in last:
            text = f"VOTE: {point.group(1) if point else 'Start small'} | for | It is less risky."
        elif any(t.startswith("The person") for t in since):
            text = f"{who} again. Noted: " + next(t for t in reversed(since) if t.startswith("The person")).split(": ", 1)[-1]
        else:
            text = "PASS"
        if not text.startswith(("ASK:", "PASS", "Yes, nothing")):
            text = "ADD\n" + text
        return Reply(text=text, tokens_in=_count(system, messages), tokens_out=len(text) // 4)
    elif mode == "moderator":
        text = "All in all: start small." if "Sum up the whole conversation" in messages[-1]["text"] else "Let us hear where you differ."
        return Reply(text=text, tokens_in=_count(system, messages), tokens_out=len(text) // 4)
    elif mode == "outcome":
        answer = {"points": [{"text": "Start small", "state": "agree", "raised_by": "the members",
                              "votes": [{"member": "all", "vote": "for", "reason": "Less risk."}]},
                             {"text": "Which day to launch", "state": "open", "raised_by": "the members", "votes": []}]}
    elif mode == "setup":
        answer = {"seats": [{"name": "Builder", "role": "Builds things", "background": "Has built many small sites.",
                             "why": "Knows what it takes to build.", "votes": True},
                            {"name": "Customer", "role": "Speaks for the customer", "background": "Has run a shop.",
                             "why": "Knows what customers want.", "votes": True}],
                  "moderator": False, "way": "Discussion", "why": "Each view is heard in turn."}
    elif mode == "shared":
        idea = re.search(r"The person's ideas: (.*)", last)
        answer = {"shared_prompt": f"A stand-in shared prompt from: {idea.group(1).strip() if idea else ''}"
                                   + (" With earlier work." if "Earlier work:" in last else "")}
    elif mode in ("rules", "seat"):
        idea = re.search(r"Rough idea: (.*)", last)
        idea = idea.group(1).strip() if idea else ""
        answer = ({"rounds": [{"who": "all", "told": f"Give your view. {idea}".strip(), "sees": "earlier", "names": False},
                              {"who": "all", "told": "Answer the others, one after the other.", "sees": "turn", "names": True}],
                   "repeat": False, "result": "points", "shared_prompt": f"A stand-in shared prompt. {idea}".strip()}
                  if mode == "rules" else
                  {"prompt": f"You weigh the question from your own role. {idea}\nTo vote, end with VOTE: the point | for or against | your reason"})
    elif mode == "visuals":
        answer = {"diagrams": [{"title": "How the parts fit", "reason": "Shows the parts at a glance.",
                                "diagram": "flowchart TD\n  Idea --> Plan --> Work --> Check"}]}
    elif mode == "assistant":
        asked = last.split("The request:\n", 1)[-1]
        wrote = re.search(r"write (\S+)", asked)
        if wrote and folder:                               # a stand-in really writes the file it is asked for
            (Path(folder) / wrote.group(1)).parent.mkdir(parents=True, exist_ok=True)
            (Path(folder) / wrote.group(1)).write_text("# written by the stand-in Assistant\n", encoding="utf-8")
            done.append({"kind": "wrote", "target": wrote.group(1), "label": wrote.group(1)})
        text = f"Done: {asked.strip()[:80]}" + (f" I wrote {wrote.group(1)}." if wrote else "")
        if "remember" in asked.lower():
            text += "\nREMEMBER: " + asked.strip()[:80]
        if wrote:                                          # it names its change, as the Assistant is asked to
            text += f"\nCOMMIT: Note file {wrote.group(1).rsplit('/', 1)[-1]}"
        return Reply(text=text, tokens_in=_count(system, messages), tokens_out=len(text) // 4, looked_up=done,
                     thinking="The stand-in does not think. It does what the request names.",
                     steps=[{"tool": "Write", "input": d["target"], "result": "written"} for d in done])
    elif mode == "compact":
        text = "Summary: " + " ".join(m["text"][:40] for m in messages)[:300]
        return Reply(text=text, tokens_in=_count(system, messages), tokens_out=len(text) // 4)
    elif mode == "foundation":
        said = re.search(r"^The person's thoughts: (.+)$", first, re.M)
        extra = "" if not said or said.group(1) == "none" else f" From your thoughts: {said.group(1)}"
        answer = {"references": "- Calendly (suggested): the booking page to follow for its three-step flow." + extra,
                  "language": "- Booking: one customer, one time slot.\n- Slot: thirty minutes in the shop's opening hours.",
                  "style": "Flowcharts from left to right. Short sentences, no jargon.",
                  "blocks": "Not said yet."}
    elif mode == "persona":
        asked = [f.strip() for f in first.splitlines()[0].removeprefix("Write: ").split(",")]
        said = re.search(r"^The person says: (.+)$", first, re.M)
        idea = said.group(1) if said else ""
        canned = {"name": "Research scientist", "role": f"Weighs the evidence. {idea}"[:80],
                  "background": f"Has studied this field for ten years. Knows its methods and their limits. Looks for what the data can bear. From your words: {idea}",
                  "instructions": f"You are a careful scientist. Say what the evidence supports and what it does not. Keep to your own view. From the person: {idea}"}
        answer = {k: v for k, v in canned.items() if k in asked}
    else:
        answer = {}
    text = json.dumps(answer, indent=1)
    return Reply(text=text, tokens_in=_count(system, messages), tokens_out=len(text) // 4, looked_up=done,
                 thinking="The stand-in does not think. It lists the result files." if mode == "herald" else "")


class StandIn:
    """Answers by itself. For trying Agora out and for the tests. It calls no
    model, so what it says is canned and not a real understanding."""

    name = "stand-in"
    sessions = True
    kept: dict[str, list[dict]] = {}       # its sessions, by id
    sent: list[int] = []                   # how many messages each session call carried, for the tests
    held_last: list[dict] = []             # what it remembered in its last session call, for the tests

    async def complete(self, system: str, messages: list[dict], model: str,
                       effort: str | None = None, folder: str | None = None,
                       look: bool = False, work: bool = False, form: dict | None = None,
                       session: dict | None = None, allow: list[str] | None = None,
                       live: dict | None = None) -> Reply:
        if session is not None:                             # a session of its own: it keeps what it was sent, as a provider would
            if "[no session]" in system:
                raise ProviderError("The stand-in was asked to refuse sessions.")
            if session.get("id") and session["id"] not in self.kept:
                raise ProviderError("The stand-in has no such session.")
            held = list(self.kept.get(session.get("id"), []))
            if session.get("at"):                           # memory as it was at that point, and nothing after it
                at = int(str(session["at"]).rsplit("@", 1)[1])
                if at > len(held):
                    raise ProviderError("The stand-in has no such point.")
                held = held[:at]
            held += messages
            self.sent.append(len(messages))
            reply = await self._plain(system, held, model, effort, folder, look, work, form)
            before = _count(system, held[:-len(messages)]) if session.get("id") else 0
            # as a provider would count it: what it already held is read from its cache, only the rest is new input
            reply.cache_read, reply.tokens_in = before, reply.tokens_in - before
            reply.session = f"stand-in-{len(self.kept) + 1}"
            self.kept[reply.session] = held + [{"sender": "agent", "text": reply.text}]
            reply.point = f"{reply.session}@{len(self.kept[reply.session])}"
            StandIn.held_last = self.kept[reply.session]    # what it remembered in its last turn, for the tests
            return reply
        return await self._plain(system, messages, model, effort, folder, look, work, form)

    async def _plain(self, system, messages, model, effort=None, folder=None, look=False, work=False, form=None) -> Reply:
        if form and "[no form]" not in system:              # held to the form: the kind is one of its three
            reply = await self._plain(system, messages, model, effort, folder, look, work)
            asks = prompts.asks(reply.text)
            kind, text = prompts.marked(reply.text)
            reply.form = {"kind": "ask" if asks else kind or "add", "text": "" if asks or kind == "pass" else text,
                          "questions": re.findall(r"^ASK:\s*(.+)$", reply.text, re.M)}
            return reply
        # AGORA_STANDIN_DELAY holds each answer back, so Pause and Stop can be tried on a call in flight.
        await asyncio.sleep(float(os.environ.get("AGORA_STANDIN_DELAY", "0")))
        last = messages[-1]["text"] if messages else ""
        mode = prompts.mode_of(system)
        if mode:
            return _stand_in_mode(mode, system, messages, folder, work)
        if system.startswith(say_back.COMPARE_MARK):
            answer = {"shared": ["It is a returns portal for customers."],
                      "differ": ["Whether a photo is needed for every return."]}
        elif system.startswith(say_back.SUGGEST_MARK):
            text = "Customers first, then my own team."
            return Reply(text=text, tokens_in=_count(system, messages), tokens_out=len(text) // 4)
        elif last.startswith(say_back.EXPAND):
            lines = re.findall(r"^- “(.*)”$", last, flags=re.M)
            answer = {"expanded": [{"line": line, "detail": f"More on this: {line} This is a stand-in, so the detail is canned."}
                                   for line in lines]}
        else:
            idea = messages[0]["text"].split("\n\n", 1)[-1].split("\n\nMaterial:")[0].strip()
            replies = [m["text"] for m in messages[1:] if m["sender"] == "owner"]
            answer = {
                "understood": f"You want this: {idea}" + (f" You added: {replies[-1]}" if replies else ""),
                "assumptions": ["It is for people who are not technical.", "A first version is wanted soon."][len(replies) > 0:],
                "flags": ["This is a stand-in agent. No model was asked."],
                "diagram": "flowchart LR\n  I[Your idea] --> S[Say-back]\n  S --> Y[You]" if replies and "diagram" in replies[-1].lower() else None,
                "question": None if replies else {"text": "Who is it for first?",
                                                  "options": ["Customers", "My own team", "Only me"]},
                "request": None,
            }
            if "[ask for an agent]" in idea and not replies and "You join to help" not in messages[0]["text"]:
                answer["request"] = {"job": "Check what other shops do for returns",
                                     "reason": "I cannot tell how strict the rules should be.",
                                     "name": "Scout", "role": "Looks at how others handle returns",
                                     "background": ("Has run customer support for an online shop for six years. Knows how returns, "
                                                    "refunds and exchanges work day to day, and where customers get stuck. "
                                                    "Looks at a problem from the customer's side first, then asks what it costs the shop."),
                                     "model": model, "effort": effort}
        text = json.dumps(answer, indent=1)
        looked_up = []
        if (look or work) and messages:
            for path in re.findall(r"^- (material/\S+)", messages[0]["text"], re.M):
                looked_up.append({"kind": "file", "label": path, "target": path})
        return Reply(text=text, tokens_in=_count(system, messages), tokens_out=len(text) // 4,
                     looked_up=looked_up, thinking="The stand-in does not think. It reads the idea and the last reply.",
                     steps=[{"tool": "Read", "input": item["target"], "result": "(the stand-in does not read files)"}
                            for item in looked_up])


def _count(system: str, messages: list[dict]) -> int:
    """The stand-in's rough token count: four letters a token."""
    return (len(system) + sum(len(m["text"]) for m in messages)) // 4


class ClaudePlan:
    """Uses the person's Claude plan through the Claude Agent SDK. It needs
    Claude Code installed and signed in on this computer. With look=True the
    model may read files in the project folder and search and open web pages;
    it can never change anything."""

    name = "claude-plan"
    sessions = True                        # it can continue a conversation it already has
    points = True                          # it can go back to its memory at an earlier turn
    thinks = True                          # it asks for the model's thinking; off once Claude Code refuses it

    async def complete(self, system: str, messages: list[dict], model: str,
                       effort: str | None = None, folder: str | None = None,
                       look: bool = False, work: bool = False, form: dict | None = None,
                       session: dict | None = None, allow: list[str] | None = None,
                       live: dict | None = None) -> Reply:
        try:
            from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, HookMatcher, ResultMessage,
                                          TextBlock, ThinkingBlock, ToolResultBlock, ToolUseBlock, UserMessage, query)
        except ImportError as error:
            raise ProviderError(
                "The Claude Agent SDK is not installed. Run: pip install claude-agent-sdk"
            ) from error

        look = look or work
        tools = WORK_TOOLS if work else LOOK_TOOLS if look else []
        if allow is not None:                                # the permissions the owner set in the full prompt
            tools = [t for t in WORK_TOOLS if t in allow]
            look, work = bool(tools), any(t in tools for t in ("Write", "Edit", "MultiEdit", "Bash", "PowerShell"))
        at = session.get("at") if session else None
        options = ClaudeAgentOptions(
            system_prompt=system,
            model=model,
            effort=effort or None,
            # its thinking is shown under its answer, in the short form Claude gives
            thinking={"type": "adaptive", "display": "summarized"} if effort and ClaudePlan.thinks else None,
            # with a form, Claude hands its answer in through a tool call of its own, which takes turns
            max_turns=40 if work else 12 if look else 4 if form else 1,
            output_format={"type": "json_schema", "schema": form} if form else None,
            resume=session["id"] if session and session.get("id") else None,     # its session, kept on this computer
            resume_session_at=at,                            # its memory as it was at that point, nothing after it
            fork_session=bool(at),                           # the session it goes back in stays as it was
            allowed_tools=tools,
            disallowed_tools=[t for t in NO_TOOLS if t not in tools],
            cwd=folder if look and folder else None,
            hooks={"PreToolUse": [HookMatcher(matcher="Write|Edit|MultiEdit|NotebookEdit",
                                              hooks=[_inside(folder)])]} if work and folder else None,
        )
        texts, looked_up, reply, thought, steps, used = [], [], Reply(text=""), [], [], {}
        try:
            async for message in query(prompt=_news(messages) if options.resume else
                                       _as_one_prompt(messages, prompts.mode_of(system) not in ("member", "moderator")), options=options):
                if getattr(message, "uuid", None) and isinstance(message, (AssistantMessage, UserMessage)):
                    reply.point = message.uuid                # the last entry of this turn so far
                if isinstance(message, AssistantMessage):
                    if getattr(message, "usage", None) and not message.parent_tool_use_id:     # how full its memory is now
                        reply.context = sum(int(message.usage.get(k) or 0) for k in (
                            "input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens"))
                    said = [b.text for b in message.content if isinstance(b, TextBlock)]
                    if said:
                        texts.append("".join(said))
                    for block in message.content:
                        if isinstance(block, ThinkingBlock) and block.thinking.strip():
                            thought.append(block.thinking.strip())
                            if live is not None:             # shown while it works, not only after
                                live["thinking"] = "\n\n".join(thought)
                        if isinstance(block, ToolUseBlock):
                            used[block.id] = {"tool": block.name, "input": _given(block.input), "result": ""}
                            steps.append(used[block.id])
                            if live is not None:
                                live["steps"] = list(steps)
                            item = _looked_up(block.name, block.input or {}, folder)
                            if item and item not in looked_up:
                                looked_up.append(item)
                elif isinstance(message, UserMessage) and isinstance(message.content, list):
                    for block in message.content:
                        if isinstance(block, ToolResultBlock) and block.tool_use_id in used:
                            used[block.tool_use_id]["result"] = _result(block.content)
                elif isinstance(message, ResultMessage):
                    usage = message.usage or {}
                    reply.tokens_in = int(usage.get("input_tokens", 0))
                    reply.tokens_out = int(usage.get("output_tokens", 0))
                    reply.cache_write = int(usage.get("cache_creation_input_tokens", 0))
                    reply.cache_read = int(usage.get("cache_read_input_tokens", 0))
                    reply.window = max((int((v or {}).get("contextWindow") or 0) for v in (getattr(message, "model_usage", None) or {}).values()
                                        if isinstance(v, dict)), default=0)
                    if getattr(message, "result", None):
                        texts.append(message.result)
                    reply.session = message.session_id if session is not None else None
                    if form and not message.is_error and isinstance(message.structured_output, dict):
                        reply.form = message.structured_output
        except Exception as error:  # the SDK raises several kinds; all mean "no answer"
            if ClaudePlan.thinks and effort and "thinking" in str(error).lower():
                ClaudePlan.thinks = False                    # this Claude Code cannot show thinking: ask again without
                return await self.complete(system, messages, model, effort, folder, look, work, form, session, allow, live)
            raise ProviderError(f"Claude did not answer: {error}") from error
        if not texts and not reply.form:
            raise ProviderError("Claude returned no text.")
        reply.thinking = "\n\n".join(thought)
        reply.steps = steps
        reply.text = texts[-1] if texts else json.dumps(reply.form)          # its last words; earlier ones were said while looking
        reply.looked_up = looked_up
        return reply


def _given(given) -> str:
    """What a tool was given, as one short text."""
    given = given or {}
    for key in ("file_path", "path", "pattern", "query", "url", "command"):
        if given.get(key):
            return str(given[key])
    return json.dumps(given)[:500]


def _result(content, most: int = 20000) -> str:
    """What came back from a tool, as text, cut at `most` letters."""
    if isinstance(content, list):
        content = "\n".join(str(c.get("text", "")) if isinstance(c, dict) else str(c) for c in content)
    text = str(content or "")
    return text if len(text) <= most else text[:most] + f"\n… ({len(text) - most} more letters not kept)"


def _news(messages: list[dict]) -> str:
    """What reached an agent since its last turn, as one text for its session."""
    if len(messages) == 1:
        return messages[0]["text"]
    return "Since your last turn:\n\n" + "\n\n".join(m["text"] for m in messages[:-1]) + \
        f"\n\nThe person now says:\n{messages[-1]['text']}"


def _inside(folder: str):
    """A check before each write: a file outside the project folder is refused."""
    async def check(given, tool_use_id, context):
        path = (given.get("tool_input") or {}).get("file_path") or ""
        target = Path(folder, path).resolve()
        if Path(folder).resolve() in target.parents:
            return {}
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": "Write only inside the project folder."}}
    return check


def _looked_up(tool: str, given: dict, folder: str | None) -> dict | None:
    """What a tool call looked at, wrote or ran, as a line to show under the answer."""
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit") and given.get("file_path"):
        path = Path(given["file_path"])
        try:
            label = str(path.resolve().relative_to(Path(folder).resolve())) if folder else path.name
        except ValueError:
            return None
        return {"kind": "wrote", "label": label, "target": label}
    if tool in ("Bash", "PowerShell") and given.get("command"):
        return {"kind": "ran", "label": given["command"][:300], "target": ""}
    if tool == "Read" and given.get("file_path"):
        path = Path(given["file_path"])
        try:
            label = str(path.resolve().relative_to(Path(folder).resolve())) if folder else path.name
        except ValueError:
            return None             # outside the project folder: not shown
        return {"kind": "file", "label": label, "target": label}
    if tool == "WebFetch" and given.get("url"):
        return {"kind": "page", "label": given["url"], "target": given["url"]}
    if tool == "WebSearch" and given.get("query"):
        return {"kind": "search", "label": given["query"],
                "target": "https://duckduckgo.com/?q=" + quote_plus(given["query"])}
    return None


def _as_one_prompt(messages: list[dict], json_only: bool = True) -> str:
    """The SDK takes one prompt, so earlier turns are written out above the
    latest one, each marked with who said it. A council's member is not told
    to write JSON: its turn is a form the provider holds it to, or plain words."""
    if len(messages) == 1:
        return messages[0]["text"]
    who = {"owner": "The person", "agent": "You"}
    earlier = "\n\n".join(m["text"] if m["sender"] == "context" else f"{who[m['sender']]} said:\n{m['text']}"
                          for m in messages[:-1])      # "context": the owner's own version of what came before
    return (f"The conversation so far:\n\n{earlier}\n\n"
            f"The person now says:\n{messages[-1]['text']}" +
            ("\n\nAnswer as your instructions say, in JSON only." if json_only else ""))


def get(model: str | None = None):
    """The provider that answers for a model. Models of OpenAI and Gemini go to
    those providers, and only once the owner connected them: a project's content
    is sent to no other provider."""
    name = config.provider_name()
    owner = (model or "").split("/", 1)[0] if "/" in (model or "") else "claude"
    if owner in ("openai", "gemini") and name != "stand-in":
        from . import keys
        key = keys.get(owner)
        if not key:
            raise ProviderError(f"{keys.PROVIDERS[owner]} is not connected. Connect it in Settings for all projects.")
        return KeyProvider(owner, key)
    if name == "stand-in":
        return StandIn()
    if name == "claude-plan":
        return ClaudePlan()
    raise ProviderError(f"Unknown provider: {name}")


# ---------- OpenAI and Gemini, each with the owner's own key

def _http(url: str, body: dict | None = None, headers: dict | None = None) -> dict:
    import urllib.error
    import urllib.request
    request = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=300) as answer:
            return json.loads(answer.read().decode())
    except urllib.error.HTTPError as error:
        raise ProviderError(f"The provider said {error.code}: {error.read()[:300].decode(errors='replace')}") from None
    except OSError as error:
        raise ProviderError(f"Could not reach the provider: {error}") from None


async def other_models(provider: str, key: str) -> list[Model]:
    """The provider's own list of models, asked each time; nothing fixed here."""
    if provider == "openai":
        found = await asyncio.to_thread(_http, "https://api.openai.com/v1/models", None,
                                        {"Authorization": f"Bearer {key}"})
        ids = sorted(m["id"] for m in found.get("data", []) if m["id"].startswith(("gpt", "o")))
        return [Model(f"openai/{i}", i, "OpenAI", [], "openai") for i in ids]
    found = await asyncio.to_thread(_http, "https://generativelanguage.googleapis.com/v1beta/models", None,
                                    {"x-goog-api-key": key})
    return [Model("gemini/" + m["name"].split("/")[-1], m.get("displayName") or m["name"], m.get("description", "")[:200],
                  [], "gemini") for m in found.get("models", [])
            if "generateContent" in m.get("supportedGenerationMethods", [])]


async def list_all_models() -> list[Model]:
    """Claude's models, and those of every provider the owner connected."""
    from . import keys
    found = await list_models()
    for provider in keys.PROVIDERS:
        key = keys.get(provider)
        if key:
            try:
                found += await other_models(provider, key)
            except ProviderError:
                pass
    return found


class KeyProvider:
    """OpenAI or Gemini through its API, with the owner's key. These agents talk;
    they do not read or write files."""

    sessions = True

    def __init__(self, provider: str, key: str):
        self.name, self._key = provider, key

    async def complete(self, system: str, messages: list[dict], model: str, effort: str | None = None,
                       folder: str | None = None, look: bool = False, work: bool = False, form: dict | None = None,
                       session: dict | None = None, allow: list[str] | None = None,
                       live: dict | None = None) -> Reply:
        model_id = model.split("/", 1)[1]
        if session is not None:
            return await (self._openai_session if self.name == "openai" else self._gemini_session)(
                system, messages, model_id, effort, form, session.get("id"))
        def filled(text):                                    # the form the provider held the model to
            try:
                found = json.loads(text) if form else None
            except ValueError:
                found = None
            return found if isinstance(found, dict) else None
        turns = [{"role": "assistant" if m["sender"] == "agent" else "user", "content": m["text"]} for m in messages]
        if self.name == "openai":
            body = {"model": model_id, "messages": [{"role": "system", "content": system}] + turns}
            if effort:
                body["reasoning_effort"] = effort
            if form:                                         # OpenAI's structured outputs
                body["response_format"] = {"type": "json_schema", "json_schema": {"name": "turn", "strict": True, "schema": form}}
            found = await asyncio.to_thread(_http, "https://api.openai.com/v1/chat/completions", body,
                                            {"Authorization": f"Bearer {self._key}"})
            usage = found.get("usage", {})
            text = found["choices"][0]["message"]["content"] or ""
            return Reply(text=text, tokens_in=usage.get("prompt_tokens", 0), tokens_out=usage.get("completion_tokens", 0),
                         form=filled(text))
        body = {"system_instruction": {"parts": [{"text": system}]},
                "contents": [{"role": "model" if t["role"] == "assistant" else "user", "parts": [{"text": t["content"]}]}
                             for t in turns]}
        if form:                                             # Gemini's structured output
            body["generationConfig"] = {"responseMimeType": "application/json", "responseSchema": _gemini_schema(form)}
        found = await asyncio.to_thread(_http, f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent",
                                        body, {"x-goog-api-key": self._key})
        usage = found.get("usageMetadata", {})
        parts = (found.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts)
        return Reply(text=text, tokens_in=usage.get("promptTokenCount", 0),
                     tokens_out=usage.get("candidatesTokenCount", 0), form=filled(text))


    async def _openai_session(self, system, messages, model_id, effort, form, previous) -> Reply:
        """OpenAI's Responses API: the call names the response before it, and OpenAI,
        which keeps them for 30 days, continues from there. Instructions are sent each time."""
        turns = [{"role": "assistant" if m["sender"] == "agent" else "user", "content": m["text"]} for m in messages]
        body = {"model": model_id, "instructions": system, "store": True,
                "input": [{"role": "user", "content": _news(messages)}] if previous else turns}
        if previous:
            body["previous_response_id"] = previous
        if effort:
            body["reasoning"] = {"effort": effort}
        if form:
            body["text"] = {"format": {"type": "json_schema", "name": "turn", "strict": True, "schema": form}}
        found = await asyncio.to_thread(_http, "https://api.openai.com/v1/responses", body,
                                        {"Authorization": f"Bearer {self._key}"})
        text = "".join(part.get("text", "") for item in found.get("output", []) if item.get("type") == "message"
                       for part in item.get("content", []) if part.get("type") == "output_text")
        usage = found.get("usage", {})
        cached = (usage.get("input_tokens_details") or {}).get("cached_tokens", 0)
        try:
            filled = json.loads(text) if form else None
        except ValueError:
            filled = None
        return Reply(text=text, tokens_in=max(usage.get("input_tokens", 0) - cached, 0), cache_read=cached,
                     tokens_out=usage.get("output_tokens", 0), session=found.get("id"),
                     form=filled if isinstance(filled, dict) else None)

    async def _gemini_session(self, system, messages, model_id, effort, form, previous) -> Reply:
        """Gemini's Interactions API: the call names the interaction before it, and Google,
        which keeps them (a day on the free tier, up to 55 days when paid), continues from there.
        The turn's form is not asked for here: the turn is read from its first word."""
        body = {"model": model_id, "system_instruction": system,
                "input": _news(messages) if previous else _as_one_prompt(messages, False)}
        if previous:
            body["previous_interaction_id"] = previous
        found = await asyncio.to_thread(_http, "https://generativelanguage.googleapis.com/v1beta/interactions", body,
                                        {"x-goog-api-key": self._key})
        text = "".join(part.get("text", "") for step in found.get("steps", []) if step.get("type") == "model_output"
                       for part in step.get("content", []) if part.get("type") == "text")
        usage = found.get("usage", {})
        cached = usage.get("total_cached_tokens", 0)
        return Reply(text=text, tokens_in=max(usage.get("total_input_tokens", 0) - cached, 0), cache_read=cached,
                     tokens_out=usage.get("total_output_tokens", 0), session=found.get("id"))


def _gemini_schema(form):
    """A JSON schema in Gemini's own spelling: type names in capitals, and no field it does not know."""
    if isinstance(form, list):
        return [_gemini_schema(x) for x in form]
    if not isinstance(form, dict):
        return form
    return {k: v.upper() if k == "type" and isinstance(v, str) else
            {name: _gemini_schema(x) for name, x in v.items()} if k == "properties" else _gemini_schema(v)
            for k, v in form.items() if k != "additionalProperties"}
