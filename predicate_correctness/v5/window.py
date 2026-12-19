"""The six-step window rule."""
from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from v5.conversation import Conversation, Step
    from v5.ontology import O

SPAN = 8
MIN_KEY_LEN = 4
FALLBACK_USER_TURNS = 2


@dataclass(frozen=True)
class Pending:
    action: str
    args: Mapping[str, Any]
    reply_text: str | None


@dataclass(frozen=True)
class Msg:
    speaker: Literal["user", "agent"]
    text: str
    pos: int


@dataclass(frozen=True)
class Window:
    msgs: tuple[Msg, ...]
    start: int | None


@dataclass(frozen=True)
class Windows:
    first: Window
    retry: Window | None
    kind: Literal["mention", "fallback", "empty"]
    floor: int | None
    match_ids: tuple[str, ...]


class WindowError(Exception): ...


def windows(conv: Conversation, step: Step, pending: Pending, o: O, *,
            words: Collection[str] | None = None) -> Windows:
    """Window(s) for the pending `step` (a conversation `Step`). `words` replaces the system word list (tests)."""
    raise NotImplementedError("window.windows: contract B1")


def has_id(text: str, id_: str) -> bool:
    """True when `id_` is a whole token in `text`, case ignored."""
    raise NotImplementedError("window.has_id: contract B1")


def key_ok(id_: str, words: Collection[str] | None) -> bool:
    """True when `id_` survives the key filter (length, letters-only, word list)."""
    raise NotImplementedError("window.key_ok: contract B1")
