"""formula.condition: condition grammar. Contract: formula B28-B31."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Literal, Mapping, Union


@dataclass(frozen=True)
class Atom:
    name: str


@dataclass(frozen=True)
class Const:
    value: bool


@dataclass(frozen=True)
class Not:
    operand: "Cond"


@dataclass(frozen=True)
class And:
    operands: tuple["Cond", ...]


@dataclass(frozen=True)
class Or:
    operands: tuple["Cond", ...]


Cond = Union[Atom, Const, Not, And, Or]


def parse_condition(text: str) -> Cond:
    """Raises FormulaSyntaxError [S16]."""
    raise NotImplementedError("formula.parse_condition: contract B28")


def atoms(tree: Cond) -> list[str]:
    """Distinct, first-appearance order, takes a tree [S20]."""
    raise NotImplementedError("formula.atoms: contract B30")


def eval_condition(tree: Cond, values: Mapping[str, "bool | Callable[[], bool]"]) -> bool:
    """[S19] TypeError on a non-bool value, KeyError on a missing atom (B31)."""
    raise NotImplementedError("formula.eval_condition: contract B31")


def polarity(tree: Cond) -> dict[str, Literal["pos", "neg", "both"]]:
    """An atom not in the tree is not a key [S20]."""
    raise NotImplementedError("formula.polarity: contract B32")


def blocking_direction(pol: str) -> bool | None:
    """"pos" -> False, "neg" -> True, "both" -> None."""
    raise NotImplementedError("formula.blocking_direction: contract B32")


def rename_negated(text: str, atom: str, new: str) -> str:
    """[L13] rename only occurrences of atom under an odd number of NOT."""
    raise NotImplementedError("formula.rename_negated: contract B33")
