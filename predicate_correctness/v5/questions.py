"""Run-time question flow: 2-call table, quote check, on_unclear, empty window, set answers, cache."""
from __future__ import annotations

from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from v5.backends import Backend
    from v5.window import Pending, Window, Windows

Answer = Literal["yes", "no", "unclear"]
QOutcome = Literal["yes", "no", "unclear_allow", "unclear_block", "error"]

SYSTEM_PROMPT: str = (
    "You check one yes/no question about a conversation between a user and an agent.\n"
    "Use only the conversation shown. Do not use outside knowledge.\n"
    'Answer with one JSON object and nothing else: {"answer": "yes"|"no"|"unclear", "quote": "...", "missing": "..."}.\n'
    '"yes" needs a quote: copy words exactly from ONE message, from the speaker the question names. No quote means no yes.\n'
    '"no" means the conversation clearly says the opposite, or clearly lacks it.\n'
    '"unclear" means the conversation does not settle it. Put what is missing in "missing".\n'
    "The action line names the step that is about to happen. It is not part of the conversation. "
    "Do not treat its values as something the user said."
)


class QuestionEntryError(ValueError): ...


@dataclass(frozen=True)
class CallLog:
    wording: Literal[1, 2]
    window: Literal["first", "retry"]
    key: str
    cached: bool
    status: Literal["yes", "no", "unclear", "quote_failed", "invalid"]
    quote: str | None


@dataclass(frozen=True)
class QResult:
    qid: str
    outcome: QOutcome
    answer: Answer | None
    branch: Literal["set_answer", "empty_window", "yes_first", "no_first", "retry", "second", "error"]
    calls: tuple[CallLog, ...]
    quote: str | None
    window_kind: str
    detail: str


def ask(entry: Mapping, pending: Pending, windows: Windows, backend: Backend | None,
        *, set_answer: Answer | None = None, cache: MutableMapping[str, str] | None = None) -> QResult:
    """Answer one question item at one check: at most 2 calls, quote-checked, on_unclear applied."""
    raise NotImplementedError("questions.ask: contract B1")


def render_request(entry: Mapping, pending: Pending, window: Window, wording: Literal[1, 2]) -> dict:
    """Build {"system": str, "user": str}; pure."""
    raise NotImplementedError("questions.render_request: contract B2")


def request_key(entry: Mapping, wording: Literal[1, 2], request: dict) -> str:
    """sha256 hex of JSON [qid, wording, system, user]; the cache key and the Backend key."""
    raise NotImplementedError("questions.request_key: contract B2")


def parse_answer(raw: str) -> tuple[Answer, str, str] | None:
    """Strict parse of the model reply to (answer, quote, missing); None = invalid."""
    raise NotImplementedError("questions.parse_answer: contract B2")


def quote_ok(quote: str, speaker: str, window: Window, pending: Pending) -> bool:
    """True when the quote passes the quote check for that speaker in that window."""
    raise NotImplementedError("questions.quote_ok: contract B2")
