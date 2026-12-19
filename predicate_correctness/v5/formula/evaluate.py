"""formula.evaluate: evaluator with blocking-value rules. Contract: formula B-table 2."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Mapping, Protocol

from v5.formula.check import Scope


class ReadUnknown(Exception):
    """A Reader raises this: "I cannot answer"."""


class Reader(Protocol):
    def db(self, kind: str, oid: object) -> dict | None: ...
    def db_all(self, kind: str) -> list[dict]: ...
    def shown(self, kind: str, oid: object) -> dict | None: ...
    def shown_all(self, kind: str) -> list[dict]: ...
    def events(self, tool: str | None = None, ok: bool | None = None) -> list[dict]: ...


@dataclass
class Env:
    scope: Scope
    args: dict
    today: "datetime | None"
    names: Mapping[str, object]
    helpers: Mapping[str, Callable[..., object]]
    reader: Reader


@dataclass(frozen=True)
class EvalResult:
    value: bool | None
    blocked: bool
    kind: str | None
    detail: str


def evaluate(expr: str, env: Env) -> EvalResult:
    """Check, then run. Never raises. Any fault gives blocked=True. No FormulaFault exists; fact_eval turns blocked=True into its own Fault(kind, ...). [S17]"""
    raise NotImplementedError("formula.evaluate: contract B2")
