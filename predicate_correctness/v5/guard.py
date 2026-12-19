"""Real name -> O action, select rules, evaluate, allow/block, check log; episode protocol object."""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from v5.backends import Backend
    from v5.conversation import Conversation, Step
    from v5.questions import Answer
    from v5.stage2 import Compiled
    from v5.state import StateSource


class GuardLoadError(Exception):
    problems: list[str]


@dataclass(frozen=True)
class CheckRecord:
    step: int
    tool: str
    action: str | None
    decision: str  # "allow" | "block" | "pending"
    reason: str | None
    rules: list[str]
    failing_rules: list[str]
    facts: dict[str, dict]
    questions: list[dict]
    db: str | None
    allows: list[dict]
    errors: list[str]
    pending: list[str]
    message: str | None

    def to_json(self) -> dict:
        raise NotImplementedError("guard.CheckRecord.to_json: contract Files")


class Guard:
    @classmethod
    def load(cls, dir: str, *, backend: "Backend", state_source: "StateSource",
             words: "set[str] | None" = None) -> "Guard":
        """Read compiled/, validate, build."""
        raise NotImplementedError("guard.Guard.load: contract B1")

    def check(self, conv: "Conversation", step: "Step",
              set_answers: "Mapping[str, Answer]" = {}) -> CheckRecord:
        """Decide `step` (a `conv.steps` item); read-only on conv; set_answers goes into every EvalContext."""
        raise NotImplementedError("guard.Guard.check: contract B21")

    @property
    def compiled(self) -> "Compiled":
        raise NotImplementedError("guard.Guard.compiled: contract Interface")


class EpisodeGuard:
    def __init__(self, guard: Guard, *,
                 make_conversation: "Callable[[list[dict]], Conversation] | None" = None) -> None:
        raise NotImplementedError("guard.EpisodeGuard.__init__: contract Interface")

    def new_episode(self) -> dict:
        """Fresh state."""
        raise NotImplementedError("guard.EpisodeGuard.new_episode: contract Interface")

    def check(self, state: dict, executed: list[dict], msg: dict, index: int) -> dict:
        """Rec dict."""
        raise NotImplementedError("guard.EpisodeGuard.check: contract Interface")

    def commit(self, state: dict, rec: dict) -> None:
        """Call ran: advance state."""
        raise NotImplementedError("guard.EpisodeGuard.commit: contract Interface")
