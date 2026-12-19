"""Evaluate compiled facts: code, question, skip, log_event, stub parts; fault = blocking value."""
from __future__ import annotations

from collections.abc import Callable, Mapping, MutableMapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from v5.backends import Backend
    from v5.helpers import HelperSet
    from v5.ontology import O
    from v5.questions import QResult
    from v5.stage2 import Compiled
    from v5.state import DbView
    from v5.window import Pending, Windows


@dataclass(frozen=True)
class Fault:
    kind: str
    part: str | None
    detail: str


@dataclass(frozen=True)
class FactResult:
    name: str
    value: bool | None
    how: Literal["combine", "skip", "blocking_value", "allow", "pending"]
    fault: Fault | None
    parts: Mapping[str, bool | None]
    question: QResult | None
    allowed_unclear: bool
    pending: tuple[str, ...]


@dataclass
class EvalContext:
    db: DbView
    pending: Pending
    windows: Callable[[], Windows] | None
    backend: Backend | None
    set_answers: Mapping[str, Literal["block", "allow"]] = field(default_factory=dict)
    cache: MutableMapping[str, str] | None = None


class FactBookError(ValueError): ...


class UnknownFact(KeyError): ...


class FactBook:
    def __init__(self, compiled: Compiled, o: O, helpers: HelperSet) -> None:
        """Parse every combine and compile every part once; raise FactBookError on a bad file."""
        raise NotImplementedError("fact_eval.FactBook.__init__: contract B21")

    def evaluate(self, names: Sequence[str], ctx: EvalContext) -> dict[str, FactResult]:
        """Evaluate the named facts in the given order, once each, for one check."""
        raise NotImplementedError("fact_eval.FactBook.evaluate: contract B1")

    def blocking_value(self, name: str) -> bool:
        """The stored blocking value of a fact."""
        raise NotImplementedError("fact_eval.FactBook.blocking_value: contract B1")
