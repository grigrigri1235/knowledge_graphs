"""draft_checks.field_check: check literal key reads against O's field paths. Contract: draft_checks B24-B28 (field check rules B30-B35)."""
from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, Mapping

from v5 import formula

if TYPE_CHECKING:
    from v5.ontology import O

RecType = tuple[str, str]  # (type_name, field path); "" = the record itself

_DB_ONE = ("db", "shown")
_DB_ALL = ("db_all", "shown_all")
_LIST = "[]"


@dataclass(frozen=True)
class Unchecked:
    shape: Literal["helper_arg", "unknown_loop"]
    site: str


@dataclass(frozen=True)
class FieldResult:
    problems: list[str]
    unchecked: list[Unchecked]


@dataclass(frozen=True)
class _Node:
    """A value at a field path (token tuple) of a record type."""
    type: str
    path: tuple[str, ...]


@dataclass(frozen=True)
class _RecList:
    """A list of whole records of one type (db_all / shown_all)."""
    type: str


class _Unknown:
    """A value of unknown type that may be logged (helper result, code item)."""


_UNK = _Unknown()


def _tokens(path: str) -> tuple[str, ...]:
    toks: list[str] = []
    for seg in path.split(".") if path else []:
        n = 0
        while seg.endswith(_LIST) and len(seg) > len(_LIST):
            seg = seg[: -len(_LIST)]
            n += 1
        toks.append(seg)
        toks.extend([_LIST] * n)
    return tuple(toks)


def _spell(path: tuple[str, ...]) -> str:
    out = ""
    for t in path:
        if t == _LIST:
            out += _LIST
        else:
            out += ("." if out else "") + t
    return out


class _Checker:
    def __init__(self, o: "O", item_types: Mapping[str, RecType] | None, src: str) -> None:
        self.o = o
        self.item_types = item_types or {}
        self.src = src
        self.problems: list[str] = []
        self.unchecked: list[Unchecked] = []
        self._prefixes: dict[str, set[tuple[str, ...]]] = {}

    # ---- O paths ----
    def prefixes(self, tname: str) -> set[tuple[str, ...]] | None:
        if tname in self._prefixes:
            return self._prefixes[tname]
        t = self.o.type(tname)
        if t is None:
            return None
        ps: set[tuple[str, ...]] = set()
        for f in t.fields:
            toks = _tokens(f.path)
            for i in range(1, len(toks) + 1):
                ps.add(toks[:i])
        self._prefixes[tname] = ps
        return ps

    def has_children(self, ps: set[tuple[str, ...]], n: tuple[str, ...]) -> bool:
        return any(len(p) > len(n) and p[: len(n)] == n for p in ps)

    # ---- logging ----
    def log(self, shape: str, node: ast.AST) -> None:
        site = ast.get_source_segment(self.src, node) or ""
        u = Unchecked(shape, site)  # type: ignore[arg-type]
        if site and u not in self.unchecked:
            self.unchecked.append(u)

    # ---- reads ----
    def key_read(self, base, key_node: ast.AST | None, whole: ast.AST):
        """Value of base[key] / base.get(key) for a typed base."""
        if not isinstance(base, _Node):
            return None
        ps = self.prefixes(base.type)
        if ps is None:
            return None
        n = base.path
        if isinstance(key_node, ast.Constant) and isinstance(key_node.value, str):
            k = key_node.value
            if n + (k,) in ps:
                return _Node(base.type, n + (k,))
            if n + (_LIST,) in ps:  # map keyed by data
                if n + (_LIST, k) in ps:
                    self.problems.append(
                        f"{base.type}.{_spell(n)} is keyed by data; '{k}' is a field of its elements, not a key")
                    return None
                return _Node(base.type, n + (_LIST,))
            if self.has_children(ps, n):
                where = f"{base.type}.{_spell(n)}" if n else base.type
                self.problems.append(f"{where} has no field '{k}'")
            return None
        # index or non-literal key
        if n + (_LIST,) in ps:
            return _Node(base.type, n + (_LIST,))
        return None

    def element(self, v):
        if isinstance(v, _RecList):
            return _Node(v.type, ())
        if isinstance(v, _Node):
            ps = self.prefixes(v.type)
            if ps is not None and v.path + (_LIST,) in ps:
                return _Node(v.type, v.path + (_LIST,))
        return None

    # ---- walk ----
    def ev(self, node: ast.AST | None, env: dict):
        if node is None:
            return None
        if isinstance(node, ast.Name):
            if node.id in env:
                return env[node.id]
            if node.id in self.item_types:
                tn, p = self.item_types[node.id]
                return _Node(tn, _tokens(p))
            it = self.o.item(node.id)
            if it is not None and it.kind == "code":
                return _UNK
            return None
        if isinstance(node, ast.Subscript):
            base = self.ev(node.value, env)
            sl = node.slice
            if isinstance(sl, ast.Slice):
                self.ev(sl.lower, env), self.ev(sl.upper, env), self.ev(sl.step, env)
                return base if isinstance(base, _Node) else None
            self.ev(sl, env)
            if isinstance(base, _RecList):
                return _Node(base.type, ())
            return self.key_read(base, sl, node)
        if isinstance(node, ast.Call):
            return self.call(node, env)
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            return self.comp(node, env)
        if isinstance(node, ast.Lambda):
            inner = dict(env)
            for a in node.args.args + node.args.kwonlyargs + node.args.posonlyargs:
                inner[a.arg] = None
            self.ev(node.body, inner)
            return None
        for ch in ast.iter_child_nodes(node):
            self.ev(ch, env)
        return None

    def call(self, node: ast.Call, env: dict):
        f = node.func
        if isinstance(f, ast.Attribute) and f.attr == "get" and node.args:
            base = self.ev(f.value, env)
            for a in node.args[1:]:
                self.ev(a, env)
            for kw in node.keywords:
                self.ev(kw.value, env)
            self.ev(node.args[0], env)
            return self.key_read(base, node.args[0], node)
        if isinstance(f, ast.Name):
            args = [self.ev(a, env) for a in node.args] + [self.ev(k.value, env) for k in node.keywords]
            if f.id in _DB_ONE + _DB_ALL and node.args:
                a0 = node.args[0]
                if isinstance(a0, ast.Constant) and isinstance(a0.value, str) and self.o.type(a0.value) is not None:
                    return _RecList(a0.value) if f.id in _DB_ALL else _Node(a0.value, ())
                return None
            if self.o.kind(f.id) == "helper":
                for a, v in zip(list(node.args) + [k.value for k in node.keywords], args):
                    if isinstance(v, (_Node, _RecList)):
                        self.log("helper_arg", a)
                return _UNK
            return None
        self.ev(f, env)
        for a in node.args:
            self.ev(a, env)
        for kw in node.keywords:
            self.ev(kw.value, env)
        return None

    def comp(self, node, env: dict):
        inner = dict(env)
        for g in node.generators:
            it = self.ev(g.iter, inner)
            v = self.element(it)
            if (v is None and it is _UNK) or (v is not None and isinstance(it, _Node)):
                # O does not say whether a [] path is a list or a map keyed by data: log it
                self.log("unknown_loop", g.iter)
            self.bind(g.target, v, inner)
            for c in g.ifs:
                self.ev(c, inner)
        if isinstance(node, ast.DictComp):
            self.ev(node.key, inner)
            self.ev(node.value, inner)
        else:
            self.ev(node.elt, inner)
        return None

    def bind(self, target: ast.AST, v, env: dict) -> None:
        if isinstance(target, ast.Name):
            env[target.id] = v
        else:
            for ch in ast.walk(target):
                if isinstance(ch, ast.Name):
                    env[ch.id] = None


def _parse(expr: str) -> ast.Expression | None:
    try:
        return formula.parse_expr(expr)
    except formula.FormulaSyntaxError:
        return None


def field_check(expr: str, o: "O", *, item_types: Mapping[str, RecType] | None = None) -> FieldResult:
    """Check every literal key read after db/db_all/shown/shown_all against O's field paths."""
    src = expr
    tree = _parse(expr)
    if tree is None:
        return FieldResult([], [])
    c = _Checker(o, item_types, src)
    try:
        c.ev(tree.body, {})
    except RecursionError:
        c.problems.append("expression too deep to field-check")
    return FieldResult(c.problems, c.unchecked)


def item_record_type(expr: str, o: "O", *, item_types: Mapping[str, RecType] | None = None) -> RecType | None:
    """Type an expression that yields one record by walking it once; None when it does not."""
    tree = _parse(expr)
    if tree is None:
        return None
    c = _Checker(o, item_types, expr)
    try:
        v = c.ev(tree.body, {})
    except RecursionError:
        return None
    if isinstance(v, _Node) and (not v.path or v.path[-1] == _LIST):
        return (v.type, _spell(v.path))
    return None
