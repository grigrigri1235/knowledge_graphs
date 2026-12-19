"""formula.check: expression checker. Contract: formula B1-B46."""
from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import TYPE_CHECKING, Mapping, NamedTuple

if TYPE_CHECKING:
    from v5.ontology import O, OProblem


def _action_name(a: object) -> str:
    return a if isinstance(a, str) else a.name


def item_key(it: object, key: str) -> object:
    """[AR-G2-1] a kind key of an Item: attribute first, then `extra`."""
    v = getattr(it, key, None)
    if v is not None:
        return v
    extra = getattr(it, "extra", None)
    return extra.get(key) if isinstance(extra, dict) else None


@dataclass(frozen=True)
class Scope:
    types: frozenset[str]
    names: frozenset[str]
    helpers: Mapping[str, int]
    actions: frozenset[str]

    @classmethod
    def from_o(cls, o: "O") -> "Scope":
        """[S23] from o.types, non-helper items, o.subtypes, helper items (param counts), o.actions()."""
        types = frozenset(t.name for t in (o.types or []))
        helpers: dict[str, int] = {}
        names: set[str] = set()
        for it in o.items or []:
            name = getattr(it, "name", None)
            if not isinstance(name, str):
                continue  # [B46] broken record: skipped, never raises
            if getattr(it, "kind", None) == "helper":
                params = item_key(it, "params")
                if isinstance(params, list) and all(isinstance(p, str) for p in params):
                    helpers[name] = len(params)
                # else: left out of scope, so a call gives unknown_function (fail closed)
            else:
                names.add(name)
        for st in o.subtypes or []:
            st_name = getattr(st, "name", None)
            if isinstance(st_name, str):
                names.add(st_name)  # [B45] non-text name or broken record: skipped, never raises
        actions = frozenset(_action_name(a) for a in o.actions())
        return cls(types=types, names=frozenset(names), helpers=dict(helpers), actions=actions)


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


# ---------------------------------------------------------------- tables [B5][B8][B9][B10]
FUNCTIONS: Mapping[str, FunctionSpec] = {
    "db": FunctionSpec(2, 2, (), "db('type', id) gives the stored record of that type with that id, or None when it does not exist. The type must be a text constant."),
    "db_all": FunctionSpec(1, 1, (), "db_all('type') gives the list of all stored records of that type. The type must be a text constant."),
    "shown": FunctionSpec(2, 2, (), "shown('type', id) gives the record as it was shown in the conversation, or None. The type must be a text constant."),
    "shown_all": FunctionSpec(1, 1, (), "shown_all('type') gives the list of all records of that type shown in the conversation. The type must be a text constant."),
    "events": FunctionSpec(0, 1, ("tool", "ok"), "events(tool='action', ok=True) gives the list of earlier calls. tool must be a text constant naming an action; ok must be True or False."),
    "date": FunctionSpec(1, 1, (), "date('YYYY-MM-DD') or date('YYYY-MM-DD HH:MM:SS') gives a date-time (midnight when no clock time is given); any other value gives None."),
    "hours_since": FunctionSpec(1, 1, (), "hours_since(x) gives the hours from the stored time x to today, as a number (negative when x is after today). x is text: YYYY-MM-DD, YYYY-MM-DD HH:MM:SS or YYYY-MM-DDTHH:MM:SS. Use it for a time window: hours_since(x) <= 24. date() does not read the form with a T; hours_since does."),
    "len": FunctionSpec(1, 1, (), "len(x) gives the length of a list, tuple or text."),
    "sum": FunctionSpec(1, 1, (), "sum(xs) adds the numbers of a list; True counts as 1 and False as 0."),
    "any": FunctionSpec(1, 1, (), "any(xs) is True when some element is True; every element must be True or False."),
    "all": FunctionSpec(1, 1, (), "all(xs) is True when every element is True; every element must be True or False."),
    "min": FunctionSpec(1, 2, (), "min(a, b) or min(xs) gives the smallest number; an empty list blocks."),
    "max": FunctionSpec(1, 2, (), "max(a, b) or max(xs) gives the largest number; an empty list blocks."),
    "abs": FunctionSpec(1, 1, (), "abs(x) gives the absolute value of a number."),
    "round": FunctionSpec(1, 2, (), "round(x) or round(x, digits) rounds a number, half to even."),
    "exists": FunctionSpec(1, 1, (), "exists(x) is True when x is not None."),
}
REFUSED_OPERATORS: tuple[str, ...] = ("@", "&", "|", "^", "<<", ">>", "~", "unary +")
REFUSED_FORMS: Mapping[str, tuple[str, ...]] = {
    "attribute access": ("args.m", "db('t', 1).f"),
    "methods other than .get": ("args['m'].lower() == 'a'", "args['m'].startswith('a')"),
    "a if c else b": ("1 if args['a'] else 2", "(True if args['b'] else False)"),
    "slices": ("args['l'][1:] == []", "args['l'][:2] == []"),
    "*x unpacking": ("len([*args['l']]) == 1", "sum(*args['l']) == 1"),
    "dict display": ("{} == args", "{'a': 1} == args"),
    "set display": ("{1, 2} == args['s']", "args['a'] in {1, 2}"),
    "set and dict comprehension": ("{x for x in args['l']} == args['s']", "{x: 1 for x in args['l']} == args"),
    "lambda": ("(lambda: True)()", "len([lambda: 1]) == 1"),
    ":=": ("(y := 1) == 1", "[(z := 2)] == [2]"),
    "f-strings": ("f'{args}' == 'a'", "f'a' == 'a'"),
    "keyword arguments other than tool and ok on events": ("round(1.5, ndigits=1) == 1.5", "min([1], default=0) == 1"),
    "a loop variable that reuses a name": ("[args for args in [1]] == [1]", "any(today for today in [True])"),
}
VALUES: tuple[str, ...] = ("args", "today")

_DB_FUNCS = ("db", "db_all", "shown", "shown_all")
_GEN_FUNCS = ("min", "max", "sum", "any", "all")
_OK_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod, ast.FloorDiv, ast.Pow)
_OK_CMPOPS = (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn, ast.Is, ast.IsNot)
_CMP_TEXT = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=",
             ast.In: "in", ast.NotIn: "not in", ast.Is: "is", ast.IsNot: "is not"}
_BIN_TEXT = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.Mod: "%",
             ast.FloorDiv: "//", ast.Pow: "**"}
_OP_TEXT = {ast.MatMult: "@", ast.BitAnd: "&", ast.BitOr: "|", ast.BitXor: "^",
            ast.LShift: "<<", ast.RShift: ">>", ast.Invert: "~", ast.UAdd: "unary +"}

# [B37] accepted forms: label -> samples. Every sample passes check_expr on a scope with
# type 't', name 'limit' and helper 'h1' (1 param). language_spec prints the labels.
ACCEPTED_FORMS: Mapping[str, tuple[str, ...]] = {
    "constants: text, int, float, True, False, None": (
        "'a' == 'a'", "1 == 1.0", "True is not None", "False is False"),
    "names: args, today, O names (items and subtypes), loop variables": (
        "args['k'] == 1", "today is None", "limit > 1", "[x for x in args['l']] == []"),
    "list and tuple displays: [a, b], (a, b)": ("[1, 2] == args['l']", "(1, 2) == args['t']"),
    "x['k'], x[0], x[-1]": ("args['k'] == 1", "args['l'][0] == 1", "args['l'][-1] == 1"),
    "x.get('k') and x.get('k', default)": ("args.get('k') is None", "args.get('k', 0) == 0"),
    "calls of the functions below and of O helpers": (
        "len(args['l']) > 0", "h1(args['k'])", "db('t', args['id']) is None"),
    "compare: " + " ".join(_CMP_TEXT[o] for o in _OK_CMPOPS if not _CMP_TEXT[o][0].isalpha())
    + " " + ", ".join(_CMP_TEXT[o] for o in _OK_CMPOPS if _CMP_TEXT[o][0].isalpha()): tuple(
        f"args['a'] {_CMP_TEXT[o]} args['b']" for o in _OK_CMPOPS),
    "logic: and, or, not": ("args['a'] and not args['b'] or args['c']", "not args['a']"),
    "arithmetic: " + " ".join(_BIN_TEXT[o] for o in _OK_BINOPS) + " and unary minus": tuple(
        f"args['a'] {_BIN_TEXT[o]} args['b'] == 1" for o in _OK_BINOPS) + ("-limit < 0",),
    "list comprehension: [e for v in xs if c]": ("[e for e in args['l'] if e] == []",),
    "a generator as the only argument of min, max, sum, any, all: sum(r['n'] for r in rows)": (
        "sum(r['n'] for r in args['rows']) > 0", "any(x for x in args['l'])"),
}


def parse_expr(expr: str) -> "ast.Expression":
    """Parse only (mode 'eval'); raises FormulaSyntaxError [S16]. For field checks in draft_checks."""
    if not isinstance(expr, str):
        raise FormulaSyntaxError("expression is not text", "syntax")
    if not expr.strip():
        raise FormulaSyntaxError("empty expression", "syntax")
    try:
        return ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise FormulaSyntaxError(f"syntax error: {e.msg}", "syntax") from None
    except (ValueError, RecursionError, MemoryError, OverflowError) as e:
        raise FormulaSyntaxError(f"syntax error: {type(e).__name__}", "syntax") from None


class _Checker:
    def __init__(self, scope: Scope) -> None:
        self.scope = scope
        self.problems: list[Problem] = []

    def add(self, kind: str, detail: str) -> None:
        self.problems.append(Problem(kind, detail))

    def visit(self, node: ast.AST, loop: frozenset[str], gen_ok: bool = False) -> None:
        if isinstance(node, ast.Constant):
            v = node.value
            if v is None or isinstance(v, (bool, int, float, str)):
                return
            self.add("refused_form", f"constant of type {type(v).__name__}")
            return
        if isinstance(node, ast.Name):
            self.name(node.id, loop)
            return
        if isinstance(node, (ast.List, ast.Tuple)):
            for e in node.elts:
                self.visit(e, loop)
            return
        if isinstance(node, ast.Subscript):
            self.visit(node.value, loop)
            if isinstance(node.slice, ast.Slice):
                self.add("refused_form", "slice")
            else:
                self.visit(node.slice, loop)
            return
        if isinstance(node, ast.Attribute):
            self.add("refused_form", f"attribute access .{node.attr}")
            self.visit(node.value, loop)
            return
        if isinstance(node, ast.Call):
            self.call(node, loop)
            return
        if isinstance(node, ast.Compare):
            for op in node.ops:
                if not isinstance(op, _OK_CMPOPS):
                    self.add("refused_operator", type(op).__name__)
            self.visit(node.left, loop)
            for c in node.comparators:
                self.visit(c, loop)
            return
        if isinstance(node, ast.BoolOp):
            for v in node.values:
                self.visit(v, loop)
            return
        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, (ast.Not, ast.USub)):
                pass
            else:
                self.add("refused_operator", _OP_TEXT.get(type(node.op), type(node.op).__name__))
            self.visit(node.operand, loop)
            return
        if isinstance(node, ast.BinOp):
            if not isinstance(node.op, _OK_BINOPS):
                self.add("refused_operator", _OP_TEXT.get(type(node.op), type(node.op).__name__))
            self.visit(node.left, loop)
            self.visit(node.right, loop)
            return
        if isinstance(node, ast.ListComp):
            self.comp(node, loop)
            return
        if isinstance(node, ast.GeneratorExp):
            if not gen_ok:
                self.add("refused_form", "generator expression outside min/max/sum/any/all")
            self.comp(node, loop)
            return
        if isinstance(node, ast.Starred):
            self.add("refused_form", "*x unpacking")
            self.visit(node.value, loop)
            return
        labels = {
            ast.IfExp: "a if c else b", ast.Dict: "dict display", ast.Set: "set display",
            ast.SetComp: "set comprehension", ast.DictComp: "dict comprehension",
            ast.Lambda: "lambda", ast.NamedExpr: ":=", ast.JoinedStr: "f-string",
            ast.Await: "await", ast.Yield: "yield", ast.YieldFrom: "yield",
        }
        self.add("refused_form", labels.get(type(node), type(node).__name__))

    def name(self, ident: str, loop: frozenset[str]) -> None:
        if ident in loop or ident in VALUES or ident in self.scope.names:
            return
        if ident in self.scope.helpers:
            self.add("helper_as_value", f"helper {ident} used as a value")
            return
        self.add("unknown_name", f"unknown name {ident}")

    def comp(self, node: ast.ListComp | ast.GeneratorExp, loop: frozenset[str]) -> None:
        inner = set(loop)
        for g in node.generators:
            self.visit(g.iter, frozenset(inner))
            if getattr(g, "is_async", 0):
                self.add("refused_form", "async comprehension")
            if not isinstance(g.target, ast.Name):
                self.add("refused_form", "comprehension target is not a plain name")
                for n in ast.walk(g.target):
                    if isinstance(n, ast.Name):
                        inner.add(n.id)
            else:
                t = g.target.id
                if (t in VALUES or t in FUNCTIONS or t in self.scope.helpers
                        or t in self.scope.names):
                    self.add("refused_form", f"loop variable {t} reuses a name")
                inner.add(t)
            for cond in g.ifs:
                self.visit(cond, frozenset(inner))
        self.visit(node.elt, frozenset(inner))

    def call(self, node: ast.Call, loop: frozenset[str]) -> None:
        f = node.func
        pos = node.args
        kws = node.keywords
        for a in pos:
            if isinstance(a, ast.Starred):
                self.add("refused_form", "*x unpacking")
        for k in kws:
            if k.arg is None:
                self.add("refused_form", "**kwargs")
        if isinstance(f, ast.Attribute):
            if f.attr != "get":
                self.add("refused_form", f"method .{f.attr}()")
            else:
                if not 1 <= len(pos) <= 2:
                    self.add("arg_count", f".get takes 1 or 2 arguments, got {len(pos)}")
                for k in kws:
                    if k.arg is not None:
                        self.add("refused_form", f"keyword argument {k.arg}")
            self.visit(f.value, loop)
            self.args(pos, kws, loop, gen_ok=False)
            return
        if not isinstance(f, ast.Name):
            self.add("unknown_function", "callee is not a function name")
            self.visit(f, loop)
            self.args(pos, kws, loop, gen_ok=False)
            return
        fname = f.id
        if fname in loop:
            self.add("unknown_function", f"unknown function {fname}")
            self.args(pos, kws, loop, gen_ok=False)
            return
        if fname in FUNCTIONS and fname in self.scope.helpers:
            # [B5][B6] a helper may not share a function name: refuse, never pick one silently
            self.add("unknown_function", f"helper {fname} has the name of a formula function")
            self.args(pos, kws, loop, gen_ok=False)
            return
        if fname in FUNCTIONS:
            spec = FUNCTIONS[fname]
            n = len(pos)
            if n < spec.min_args or (spec.max_args is not None and n > spec.max_args):
                self.add("arg_count", f"{fname} takes {spec.min_args}-{spec.max_args} arguments, got {n}")
            for k in kws:
                if k.arg is not None and k.arg not in spec.keywords:
                    self.add("refused_form", f"keyword argument {k.arg} on {fname}")
            if fname in _DB_FUNCS and pos:
                a0 = pos[0]
                if not (isinstance(a0, ast.Constant) and isinstance(a0.value, str)):
                    self.add("type_not_constant", f"first argument of {fname} is not a text constant")
                elif a0.value not in self.scope.types:
                    self.add("unknown_type", f"unknown type {a0.value!r} in {fname}")
            if fname == "events":
                if pos and any(k.arg == "tool" for k in kws):
                    self.add("events_argument", "events tool given both positional and as tool=")
                tool_nodes = list(pos[:1]) + [k.value for k in kws if k.arg == "tool"]
                for tn in tool_nodes:
                    if not (isinstance(tn, ast.Constant) and isinstance(tn.value, str)):
                        self.add("events_argument", "events tool is not a text constant")
                    elif tn.value not in self.scope.actions:
                        self.add("events_argument", f"events tool {tn.value!r} is not an action")
                for k in kws:
                    if k.arg == "ok" and not (isinstance(k.value, ast.Constant)
                                               and isinstance(k.value.value, bool)):
                        self.add("events_argument", "events ok is not True or False")
            gen_ok = fname in _GEN_FUNCS and len(pos) == 1 and not kws
            self.args(pos, kws, loop, gen_ok=gen_ok)
            return
        if fname in self.scope.helpers:
            want = self.scope.helpers[fname]
            if len(pos) != want:
                self.add("arg_count", f"helper {fname} takes {want} arguments, got {len(pos)}")
            for k in kws:
                if k.arg is not None:
                    self.add("refused_form", f"keyword argument {k.arg} on helper {fname}")
            self.args(pos, kws, loop, gen_ok=False)
            return
        self.add("unknown_function", f"unknown function {fname}")
        self.args(pos, kws, loop, gen_ok=False)

    def args(self, pos, kws, loop, gen_ok: bool) -> None:
        for a in pos:
            self.visit(a.value if isinstance(a, ast.Starred) else a, loop, gen_ok=gen_ok)
        for k in kws:
            self.visit(k.value, loop)


def check_expr(expr: str, scope: Scope) -> list[Problem]:
    """Return every problem; an empty list means the expression is in the language."""
    try:
        tree = parse_expr(expr)
    except FormulaSyntaxError as e:
        return [Problem("syntax", e.detail or "syntax error")]
    c = _Checker(scope)
    try:
        c.visit(tree.body, frozenset())
    except (RecursionError, MemoryError):
        return [Problem("syntax", "expression nests too deep")]
    return c.problems


def names_used(expr: str, scope: Scope) -> list[str]:
    """Sorted distinct O names the expression reads as bare values. Names outside `scope` are ignored. Raises FormulaSyntaxError on text that does not parse. [S16][S20]"""
    tree = parse_expr(expr)
    found: set[str] = set()

    def walk(node: ast.AST, loop: frozenset[str]) -> None:
        if isinstance(node, ast.Name):
            if node.id not in loop and node.id not in VALUES and node.id in scope.names:
                found.add(node.id)
            return
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            for a in node.args:
                walk(a, loop)
            for k in node.keywords:
                walk(k.value, loop)
            return
        if isinstance(node, (ast.ListComp, ast.GeneratorExp, ast.SetComp, ast.DictComp)):
            inner = set(loop)
            for g in node.generators:
                walk(g.iter, frozenset(inner))
                for n in ast.walk(g.target):
                    if isinstance(n, ast.Name):
                        inner.add(n.id)
                for cond in g.ifs:
                    walk(cond, frozenset(inner))
            if isinstance(node, ast.DictComp):
                walk(node.key, frozenset(inner))
                walk(node.value, frozenset(inner))
            else:
                walk(node.elt, frozenset(inner))
            return
        if isinstance(node, ast.Lambda):
            bound = {a.arg for a in ast.walk(node.args) if isinstance(a, ast.arg)}
            walk(node.body, loop | bound)
            return
        for child in ast.iter_child_nodes(node):
            walk(child, loop)

    try:
        walk(tree.body, frozenset())
    except RecursionError:
        raise FormulaSyntaxError("expression nests too deep", "syntax") from None
    return sorted(found)


def content_problems(o: "O") -> list["OProblem"]:
    """[S22] The content_check passed to ontology.validate by build, draft, draft_checks, stage2. Checks: see B45-B46."""
    from v5.ontology import OProblem
    from v5.helpers import check_helper

    out: list[OProblem] = []
    scope = Scope.from_o(o)

    def expr_checks(record: str, fld: str, text: str) -> bool:
        probs = check_expr(text, scope)
        for p in probs:
            out.append(OProblem(record, fld, p.kind, p.detail))
        return not any(p.kind == "syntax" for p in probs)

    for it in o.items or []:
        name = getattr(it, "name", None)
        kind = getattr(it, "kind", None)
        if not isinstance(name, str):
            out.append(OProblem(str(name), "name", "bad_record", "item name is not text"))
            continue
        if kind == "code":
            if item_key(it, "broken") is True:
                continue
            expr = item_key(it, "expr")
            if not isinstance(expr, str):
                continue
            if not expr_checks(name, "expr", expr):
                continue
            try:
                used = set(names_used(expr, scope))
            except FormulaSyntaxError:
                continue
            listed = it.derived_from if isinstance(getattr(it, "derived_from", None), list) else []
            listed_s = {x for x in listed if isinstance(x, str)}
            if used != listed_s or any(not isinstance(x, str) for x in listed):
                missing = sorted(used - listed_s)
                extra_n = sorted(listed_s - used)
                out.append(OProblem(name, "derived_from", "derived_from",
                                    f"derived_from {sorted(listed_s)} differs from names used {sorted(used)}"
                                    f" (missing {missing}, not used {extra_n})"))
        elif kind == "non_code":
            if item_key(it, "broken") is True:
                continue
            skip = item_key(it, "skip")
            if isinstance(skip, str):
                expr_checks(name, "skip", skip)
        elif kind == "helper":
            if name in FUNCTIONS:
                out.append(OProblem(name, "name", "bad_record",
                                    f"helper name {name} is a formula function name"))
                continue
            src = item_key(it, "python")
            params = item_key(it, "params")
            if params is None:
                continue  # [B46] missing key: skipped (FORMULA-82)
            if not isinstance(params, list) or not all(isinstance(p, str) for p in params):
                out.append(OProblem(name, "params", "bad_record", "helper params is not a list of text"))
                continue
            if not isinstance(src, str):
                continue
            for msg in check_helper(src, name, list(params)):
                out.append(OProblem(name, "python", "helper_static", str(msg)))
    for st in o.subtypes or []:
        st_name = getattr(st, "name", None)
        if not isinstance(st_name, str):
            out.append(OProblem(str(st_name), "name", "bad_record", "subtype name is not text"))
            continue  # [B45]
        if getattr(st, "broken", False) is True:
            continue
        test = getattr(st, "test", None)
        expr = test.get("expr") if isinstance(test, dict) else None
        if isinstance(expr, str):
            expr_checks(st_name, "test", expr)
    return out
