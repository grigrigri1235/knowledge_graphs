"""formula.check: expression checker. Contract: formula B1-B46."""
from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import TYPE_CHECKING, Mapping, NamedTuple

if TYPE_CHECKING:
    from v5.ontology import O, OProblem


@dataclass(frozen=True)
class Scope:
    types: frozenset[str]
    names: frozenset[str]
    helpers: Mapping[str, int]
    actions: frozenset[str]

    @classmethod
    def from_o(cls, o: "O") -> "Scope":
        """[S23] from o.types, non-helper items, o.subtypes, helper items (param counts), o.actions()."""
        raise NotImplementedError("formula.Scope.from_o: contract B1")


@dataclass(frozen=True)
class Problem:
    kind: str
    detail: str


class FunctionSpec(NamedTuple):
    min_args: int
    max_args: int | None
    keywords: tuple[str, ...]
    note: str


class FormulaSyntaxError(ValueError):
    """[S16] one parse error class. Has .kind and .detail for conditions."""

    def __init__(self, detail: str = "", kind: str = "syntax") -> None:
        super().__init__(detail)
        self.kind = kind
        self.detail = detail


# TODO(contract formula B37-B40): table rows are not listed in the Interface.
FUNCTIONS: Mapping[str, FunctionSpec] = {}
REFUSED_OPERATORS: tuple[str, ...] = ("@", "&", "|", "^", "<<", ">>", "~", "unary +")
REFUSED_FORMS: Mapping[str, tuple[str, ...]] = {}
VALUES: tuple[str, ...] = ("args", "today")


def check_expr(expr: str, scope: Scope) -> list[Problem]:
    """Return every problem; an empty list means the expression is in the language."""
    raise NotImplementedError("formula.check_expr: contract B1")


def names_used(expr: str, scope: Scope) -> list[str]:
    """Sorted distinct O names the expression reads as bare values. Names outside `scope` are ignored. Raises FormulaSyntaxError on text that does not parse. [S16][S20]"""
    raise NotImplementedError("formula.names_used: contract B1")


def content_problems(o: "O") -> list["OProblem"]:
    """[S22] The content_check passed to ontology.validate by build, draft, draft_checks, stage2. Checks: see B45-B46."""
    raise NotImplementedError("formula.content_problems: contract B45")


def parse_expr(expr: str) -> "ast.Expression":
    """Parse only (mode 'eval'); raises FormulaSyntaxError [S16]. For field checks in draft_checks."""
    raise NotImplementedError("formula.parse_expr: contract B1")
