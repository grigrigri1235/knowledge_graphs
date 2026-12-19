"""formula.condition: condition grammar. Contract: formula B28-B31."""
from __future__ import annotations

import re

from dataclasses import dataclass
from typing import Callable, Literal, Mapping, Union

from v5.formula.check import FormulaSyntaxError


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


_REFUSED_WORDS = frozenset({"IMPLIES", "ALWAYS", "EVENTUALLY", "NEXT", "UNTIL"})
_KEYWORDS = frozenset({"AND", "OR", "NOT", "TRUE", "FALSE"})
_ATOM_RE = re.compile(r"[a-z][a-z0-9_]*\Z")
_MAX_DEPTH = 50  # [F3-1] nesting cap: each "(" and each NOT adds one level
_TOKEN_RE = re.compile(r"\s+|\(|\)|[A-Za-z0-9_]+|.", re.S)


def _tokens(text: str) -> list[tuple[str, int, int]]:
    """(token, start, end), whitespace dropped. Raises FormulaSyntaxError on empty/bad tokens/parens [B28][B29]."""
    if not isinstance(text, str) or not text.strip():
        raise FormulaSyntaxError("empty condition", "empty")
    toks = [(m.group(), m.start(), m.end()) for m in _TOKEN_RE.finditer(text)
            if not m.group().isspace()]
    for t, _, _ in toks:
        if t in _REFUSED_WORDS:
            raise FormulaSyntaxError(f"operator {t} is not allowed", "refused_operator")
    for t, _, _ in toks:
        if t in ("(", ")") or t in _KEYWORDS:
            continue
        if _ATOM_RE.match(t) and t not in ("and", "or", "not", "true", "false"):
            continue
        raise FormulaSyntaxError(f"bad token {t!r}", "bad_token")
    depth = 0
    for t, _, _ in toks:
        if t == "(":
            depth += 1
        elif t == ")":
            depth -= 1
            if depth < 0:
                raise FormulaSyntaxError("unbalanced parentheses", "parens")
    if depth != 0:
        raise FormulaSyntaxError("unbalanced parentheses", "parens")
    return toks


class _Parser:
    def __init__(self, toks: list[tuple[str, int, int]]) -> None:
        self.toks = toks
        self.i = 0
        self.atom_spots: list[tuple[str, int, int, int]] = []   # name, start, end, NOT depth
        self.depth = 0   # current nesting: open parentheses plus NOTs
        self.tree: "Cond | None" = None

    def enter(self) -> None:
        self.depth += 1
        if self.depth > _MAX_DEPTH:
            raise FormulaSyntaxError(f"condition nested too deep (over {_MAX_DEPTH} levels)", "syntax")

    def peek(self) -> str | None:
        return self.toks[self.i][0] if self.i < len(self.toks) else None

    def take(self) -> tuple[str, int, int]:
        t = self.toks[self.i]
        self.i += 1
        return t

    def parse(self) -> Cond:
        tree = self.or_expr(0)
        if self.i != len(self.toks):
            raise FormulaSyntaxError(f"text left after the condition: {self.peek()!r}", "syntax")
        return tree

    def or_expr(self, nd: int) -> Cond:
        parts = [self.and_expr(nd)]
        while self.peek() == "OR":
            self.take()
            parts.append(self.and_expr(nd))
        return parts[0] if len(parts) == 1 else Or(tuple(parts))

    def and_expr(self, nd: int) -> Cond:
        parts = [self.not_expr(nd)]
        while self.peek() == "AND":
            self.take()
            parts.append(self.not_expr(nd))
        return parts[0] if len(parts) == 1 else And(tuple(parts))

    def not_expr(self, nd: int) -> Cond:
        if self.peek() == "NOT":
            self.take()
            self.enter()
            inner = self.not_expr(nd + 1)
            self.depth -= 1
            return Not(inner)
        return self.primary(nd)

    def primary(self, nd: int) -> Cond:
        t = self.peek()
        if t is None:
            raise FormulaSyntaxError("missing operand at the end", "syntax")
        if t == "(":
            self.take()
            self.enter()
            inner = self.or_expr(nd)
            if self.peek() != ")":
                raise FormulaSyntaxError("expected ')'", "syntax")
            self.take()
            self.depth -= 1
            return inner
        if t == "TRUE":
            self.take()
            return Const(True)
        if t == "FALSE":
            self.take()
            return Const(False)
        if t in _KEYWORDS or t == ")":
            raise FormulaSyntaxError(f"missing operand before {t!r}", "syntax")
        name, start, end = self.take()
        self.atom_spots.append((name, start, end, nd))
        return Atom(name)


def _parse(text: str) -> _Parser:
    p = _Parser(_tokens(text))
    try:
        p.tree = p.parse()
    except RecursionError:
        raise FormulaSyntaxError("condition nested too deep", "syntax") from None
    return p


def parse_condition(text: str) -> Cond:
    """Raises FormulaSyntaxError [S16]."""
    return _parse(text).tree


def _walk(tree: Cond, depth: int, out: list[tuple[str, int]]) -> None:
    """Iterative, so no RecursionError. Skips bad parts of a hand-built tree: operands that
    are not a tuple or list, an Atom whose name is not text [F3-2]."""
    stack: list[tuple[object, int]] = [(tree, depth)]
    while stack:
        node, d = stack.pop()
        if isinstance(node, Atom):
            if isinstance(node.name, str):
                out.append((node.name, d))
        elif isinstance(node, Not):
            stack.append((node.operand, d + 1))
        elif isinstance(node, (And, Or)):
            ops = node.operands
            if isinstance(ops, (tuple, list)):
                stack.extend((op, d) for op in reversed(ops))


def atoms(tree: Cond) -> list[str]:
    """Distinct, first-appearance order, takes a tree [S20]."""
    spots: list[tuple[str, int]] = []
    _walk(tree, 0, spots)
    seen: dict[str, None] = {}
    for name, _ in spots:
        seen.setdefault(name, None)
    return list(seen)


def eval_condition(tree: Cond, values: Mapping[str, "bool | Callable[[], bool]"]) -> bool:
    """[S19] TypeError on a non-bool value, KeyError on a missing atom (B31)."""
    cache: dict[str, bool] = {}

    def get(name: str) -> bool:
        if name in cache:
            return cache[name]
        v = values[name]
        if callable(v) and not isinstance(v, bool):
            v = v()
        if type(v) is not bool:
            raise TypeError(f"value of atom {name!r} is {type(v).__name__}, not bool")
        cache[name] = v
        return v

    def ev(t: Cond) -> bool:
        if isinstance(t, Atom):
            return get(t.name)
        if isinstance(t, Const):
            return t.value
        if isinstance(t, Not):
            return not ev(t.operand)
        if isinstance(t, And):
            for op in t.operands:
                if not ev(op):
                    return False
            return True
        if isinstance(t, Or):
            for op in t.operands:
                if ev(op):
                    return True
            return False
        raise TypeError(f"not a condition node: {type(t).__name__}")

    return ev(tree)


def polarity(tree: Cond) -> dict[str, Literal["pos", "neg", "both"]]:
    """An atom not in the tree is not a key [S20]."""
    spots: list[tuple[str, int]] = []
    _walk(tree, 0, spots)
    out: dict[str, str] = {}
    for name, depth in spots:
        p = "neg" if depth % 2 else "pos"
        prev = out.get(name)
        out[name] = p if prev is None or prev == p else "both"
    return out  # type: ignore[return-value]


def blocking_direction(pol: str) -> bool | None:
    """"pos" -> False, "neg" -> True, "both" -> None."""
    if pol == "pos":
        return False
    if pol == "neg":
        return True
    if pol == "both":
        return None
    raise ValueError(f"unknown polarity {pol!r}")


def rename_negated(text: str, atom: str, new: str) -> str:
    """[L13] rename only occurrences of atom under an odd number of NOT."""
    p = _parse(text)
    out = text
    for name, start, end, depth in sorted(p.atom_spots, key=lambda s: -s[1]):
        if name == atom and depth % 2 == 1:
            out = out[:start] + new + out[end:]
    return out
