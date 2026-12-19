"""Parse tau-bench chat messages into talk, calls with outputs, and steps. Stdlib only."""
from __future__ import annotations

from dataclasses import dataclass


class ConversationError(Exception): ...


@dataclass(frozen=True)
class Talk:
    index: int
    role: str  # "user" | "agent"
    text: str


@dataclass(frozen=True)
class Call:
    index: int
    pos: int
    call_id: str | None
    name: str
    args: dict | None
    args_error: str | None
    output: object | None
    executed: bool
    done: bool


@dataclass(frozen=True)
class Step:
    index: int
    pos: int
    kind: str  # "call" | "reply"
    name: str
    args: dict | None
    call: Call | None


class Conversation:
    messages: list[dict]
    steps: list[Step]

    def talk_before(self, i: int) -> list[Talk]:
        """User and agent text of messages with index < i, in order."""
        raise NotImplementedError("conversation.Conversation.talk_before: contract B12")

    def executed_before(self, step: Step) -> list[Call]:
        """Calls ordered before `step` by (index, pos) that have an output, in order."""
        raise NotImplementedError("conversation.Conversation.executed_before: contract B13")


def parse(messages: list[dict]) -> Conversation:
    """Build the view once; no state kept between calls."""
    raise NotImplementedError("conversation.parse: contract B5")


def is_done(output: object) -> bool:
    """The single "call succeeded" test."""
    raise NotImplementedError("conversation.is_done: contract B1")
