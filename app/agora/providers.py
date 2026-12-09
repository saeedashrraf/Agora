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
from dataclasses import dataclass

from . import config


@dataclass
class Reply:
    text: str                 # exactly what the model returned
    tokens: int = 0
    money: float = 0.0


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


class StandIn:
    """Answers by itself. For trying Agora out and for the tests. It calls no
    model, so what it says is canned and not a real understanding."""

    name = "stand-in"

    async def complete(self, system: str, messages: list[dict], model: str,
                       effort: str | None = None) -> Reply:
        # AGORA_STANDIN_DELAY holds each answer back, so Pause and Stop can be tried on a call in flight.
        await asyncio.sleep(float(os.environ.get("AGORA_STANDIN_DELAY", "0")))
        idea = messages[0]["text"].split("\n\n", 1)[-1].strip()
        replies = [m["text"] for m in messages[1:] if m["sender"] == "owner"]
        if not replies:
            answer = {
                "understood": f"You want this: {idea}",
                "assumptions": ["It is for people who are not technical.",
                                "A first version is wanted soon."],
                "flags": ["This is a stand-in agent. No model was asked."],
                "question": {"text": "Who is it for first?",
                             "options": ["Customers", "My own team", "Only me"]},
            }
        else:
            answer = {
                "understood": f"You want this: {idea} You added: {replies[-1]}",
                "assumptions": ["A first version is wanted soon."],
                "flags": ["This is a stand-in agent. No model was asked."],
                "question": None,
            }
        return Reply(text=json.dumps(answer, indent=1))


class ClaudePlan:
    """Uses the person's Claude plan through the Claude Agent SDK. It needs
    Claude Code installed and signed in on this computer. No tools are given
    to the model here: it only reads and answers."""

    name = "claude-plan"

    async def complete(self, system: str, messages: list[dict], model: str,
                       effort: str | None = None) -> Reply:
        try:
            from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions,
                                          ResultMessage, TextBlock, query)
        except ImportError as error:
            raise ProviderError(
                "The Claude Agent SDK is not installed. Run: pip install claude-agent-sdk"
            ) from error

        options = ClaudeAgentOptions(
            system_prompt=system,
            model=model,
            effort=effort or None,
            max_turns=1,
            allowed_tools=[],
        )
        text, tokens, money = [], 0, 0.0
        try:
            async for message in query(prompt=_as_one_prompt(messages), options=options):
                if isinstance(message, AssistantMessage):
                    text += [b.text for b in message.content if isinstance(b, TextBlock)]
                elif isinstance(message, ResultMessage):
                    usage = message.usage or {}
                    tokens = int(usage.get("input_tokens", 0)) + int(usage.get("output_tokens", 0))
                    money = float(message.total_cost_usd or 0.0)
        except Exception as error:  # the SDK raises several kinds; all mean "no answer"
            raise ProviderError(f"Claude did not answer: {error}") from error
        if not text:
            raise ProviderError("Claude returned no text.")
        return Reply(text="".join(text), tokens=tokens, money=money)


def _as_one_prompt(messages: list[dict]) -> str:
    """The SDK takes one prompt, so earlier turns are written out above the
    latest one, each marked with who said it."""
    if len(messages) == 1:
        return messages[0]["text"]
    who = {"owner": "The person", "agent": "You"}
    earlier = "\n\n".join(f"{who[m['sender']]} said:\n{m['text']}" for m in messages[:-1])
    return (f"The conversation so far:\n\n{earlier}\n\n"
            f"The person now says:\n{messages[-1]['text']}\n\n"
            "Say the idea back again, in the same JSON form.")


def get():
    name = config.provider_name()
    if name == "stand-in":
        return StandIn()
    if name == "claude-plan":
        return ClaudePlan()
    raise ProviderError(f"Unknown provider: {name}")
