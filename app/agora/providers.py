"""Asking the models.

A provider takes a system prompt and a conversation and brings back the
model's answer. Everything else in Agora talks to this one small shape, so
a provider can be swapped without touching the rest.
"""

import json
from dataclasses import dataclass

from . import config


@dataclass
class Reply:
    text: str                 # exactly what the model returned
    tokens: int = 0
    money: float = 0.0


class ProviderError(Exception):
    """The provider could not answer. The message is shown to the person."""


class StandIn:
    """Answers by itself. For trying Agora out and for the tests. It calls no
    model, so what it says is canned and not a real understanding."""

    name = "stand-in"

    async def complete(self, system: str, messages: list[dict], model: str) -> Reply:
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

    async def complete(self, system: str, messages: list[dict], model: str) -> Reply:
        try:
            from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions,
                                          ResultMessage, TextBlock, query)
        except ImportError as error:
            raise ProviderError(
                "The Claude Agent SDK is not installed. Run: pip install claude-agent-sdk"
            ) from error

        options = ClaudeAgentOptions(
            system_prompt=system,
            model=config.MODELS.get(model, model),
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
