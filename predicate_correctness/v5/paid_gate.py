"""$0 guard: blocks paid or networked paths. Contract: paid_gate.md."""
from __future__ import annotations

from dataclasses import dataclass
from typing import NoReturn, Sequence


class PaidCallRefused(Exception):
    """Raised by every blocked path; message names the path."""


@dataclass(frozen=True)
class Refusal:
    seq: int
    path: str  # in {"socket","imds","client","litellm","tgr_judge","user_sim","forbidden_read","subprocess","other"}
    detail: str


class Gate:
    def refused(self) -> list[Refusal]:
        """Every refusal so far, in order (counter)."""
        raise NotImplementedError("paid_gate.Gate.refused: contract B1")

    def count(self) -> int:
        """len(refused())."""
        raise NotImplementedError("paid_gate.Gate.count: contract B1")

    def reset_counter(self) -> None:
        """Clears the list only; guards stay on."""
        raise NotImplementedError("paid_gate.Gate.reset_counter: contract B2")


def install(*, forbid_reads: Sequence[str] = (), allow_subprocess: bool = False) -> Gate:
    """Idempotent per process; returns the one Gate."""
    raise NotImplementedError("paid_gate.install: contract B1")


def refuse(what: str) -> NoReturn:
    """Record a refusal and raise PaidCallRefused(what)."""
    raise NotImplementedError("paid_gate.refuse: contract B3")
