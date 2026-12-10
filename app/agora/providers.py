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

from . import config, say_back


@dataclass
class Reply:
    text: str                 # exactly what the model returned
    tokens_in: int = 0        # tokens read, new ones only
    tokens_out: int = 0       # tokens written
    cache_write: int = 0      # tokens put in the prompt cache
    cache_read: int = 0       # tokens read back from the prompt cache
    looked_up: list[dict] = field(default_factory=list)  # {kind, label, target}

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


@dataclass
class Model:
    id: str                   # the exact version, e.g. claude-opus-5-5
    name: str                 # e.g. Opus 5.5
    about: str                # what the provider says of it, prices included
    efforts: list[str]        # the effort levels it offers; empty if none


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


class StandIn:
    """Answers by itself. For trying Agora out and for the tests. It calls no
    model, so what it says is canned and not a real understanding."""

    name = "stand-in"

    async def complete(self, system: str, messages: list[dict], model: str,
                       effort: str | None = None, folder: str | None = None,
                       look: bool = False) -> Reply:
        # AGORA_STANDIN_DELAY holds each answer back, so Pause and Stop can be tried on a call in flight.
        await asyncio.sleep(float(os.environ.get("AGORA_STANDIN_DELAY", "0")))
        last = messages[-1]["text"] if messages else ""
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
        if look and messages:
            for path in re.findall(r"^- (material/\S+)", messages[0]["text"], re.M):
                looked_up.append({"kind": "file", "label": path, "target": path})
        return Reply(text=text, tokens_in=_count(system, messages), tokens_out=len(text) // 4,
                     looked_up=looked_up)


def _count(system: str, messages: list[dict]) -> int:
    """The stand-in's rough token count: four letters a token."""
    return (len(system) + sum(len(m["text"]) for m in messages)) // 4


class ClaudePlan:
    """Uses the person's Claude plan through the Claude Agent SDK. It needs
    Claude Code installed and signed in on this computer. With look=True the
    model may read files in the project folder and search and open web pages;
    it can never change anything."""

    name = "claude-plan"

    async def complete(self, system: str, messages: list[dict], model: str,
                       effort: str | None = None, folder: str | None = None,
                       look: bool = False) -> Reply:
        try:
            from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions,
                                          ResultMessage, TextBlock, ToolUseBlock, query)
        except ImportError as error:
            raise ProviderError(
                "The Claude Agent SDK is not installed. Run: pip install claude-agent-sdk"
            ) from error

        options = ClaudeAgentOptions(
            system_prompt=system,
            model=model,
            effort=effort or None,
            max_turns=12 if look else 1,
            allowed_tools=LOOK_TOOLS if look else [],
            disallowed_tools=NO_TOOLS,
            cwd=folder if look and folder else None,
        )
        texts, looked_up, reply = [], [], Reply(text="")
        try:
            async for message in query(prompt=_as_one_prompt(messages), options=options):
                if isinstance(message, AssistantMessage):
                    said = [b.text for b in message.content if isinstance(b, TextBlock)]
                    if said:
                        texts.append("".join(said))
                    for block in message.content:
                        if isinstance(block, ToolUseBlock):
                            item = _looked_up(block.name, block.input or {}, folder)
                            if item and item not in looked_up:
                                looked_up.append(item)
                elif isinstance(message, ResultMessage):
                    usage = message.usage or {}
                    reply.tokens_in = int(usage.get("input_tokens", 0))
                    reply.tokens_out = int(usage.get("output_tokens", 0))
                    reply.cache_write = int(usage.get("cache_creation_input_tokens", 0))
                    reply.cache_read = int(usage.get("cache_read_input_tokens", 0))
                    if getattr(message, "result", None):
                        texts.append(message.result)
        except Exception as error:  # the SDK raises several kinds; all mean "no answer"
            raise ProviderError(f"Claude did not answer: {error}") from error
        if not texts:
            raise ProviderError("Claude returned no text.")
        reply.text = texts[-1]          # its last words; earlier ones were said while looking
        reply.looked_up = looked_up
        return reply


def _looked_up(tool: str, given: dict, folder: str | None) -> dict | None:
    """What a tool call looked at, as a link to show under the say-back."""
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


def _as_one_prompt(messages: list[dict]) -> str:
    """The SDK takes one prompt, so earlier turns are written out above the
    latest one, each marked with who said it."""
    if len(messages) == 1:
        return messages[0]["text"]
    who = {"owner": "The person", "agent": "You"}
    earlier = "\n\n".join(f"{who[m['sender']]} said:\n{m['text']}" for m in messages[:-1])
    return (f"The conversation so far:\n\n{earlier}\n\n"
            f"The person now says:\n{messages[-1]['text']}\n\n"
            "Answer as your instructions say, in JSON only.")


def get():
    name = config.provider_name()
    if name == "stand-in":
        return StandIn()
    if name == "claude-plan":
        return ClaudePlan()
    raise ProviderError(f"Unknown provider: {name}")
