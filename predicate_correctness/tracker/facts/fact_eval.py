"""The one fact evaluator: the helper registry (register_all() registers the built-in helpers), the fact-expression
compiler, combine, Context and evaluate(). Loading and validating fact files: tracker/facts/fact_file.py.

A fact file (data/facts/facts_<domain>.json; docs/planning/tracker_v3/p5.md) defines every fact of the frozen
TGR rules as a two-valued state: true or false. A fact has parts. Each part has a source (database, event, arguments,
structure, question) and an expression `expr`. `combine` joins the parts with AND, OR, NOT and parentheses.

    from tracker.facts import fact_eval as F, fact_file as FF
    F.register_all()                                        # the built-in helpers (idempotent)
    problems = FF.validate(doc, "retail")                   # [] when the file is fine
    r = F.evaluate(doc["facts"][name], state, args, view=None, answers=None, name=name)
    r["value"]        True or False (always)
    r["source"]       the fact's sources (a list)
    r["how"]          "combine" (the parts decided) or "blocking_value" (a problem: the fact takes its blocking value)
    r["parts"]        {part id: {"value", "source", "who", "reads", "how", "detail", "notes"}}; "who" is the part's
                      own `who` when it has one, else the fact's (p10 picks the advice per part)
    r["items"]        None, or (a fact with for_each) one {"index", "value", "parts"} per item; r["parts"] is then
                      the deciding item's parts (r["deciding_item"]: the first false item, else the last one)
    r["evidence"]     {"text": the entry's evidence text, "notes": what the helpers noted}
    r["reads"]        what the expressions read (RecordingState entries: db / shown / events ...)
    r["problems"]     [{"kind", "part", "item", "detail"}]: counted by the caller, never silent
    r["problems_ignored"]  question parts' unclear answers that did not decide the value (another OR branch did)
    F.blocking_result(entry, kind, detail)   the same result shape for an error found outside (p9: a state error)

Optional fields, added to the fixed schema (absent = null):
  part `who`            agent | ask | user_only | none: overrides the fact's `who` for this part;
  part `if_nonexistent` true | false: the part's value for a nonexistent object (below; default false);
  fact `for_each`       {"arg": "<argument path, e.g. passengers>", "if_empty": true | false}: combine holds for
                        EACH item of that list argument (dot-separated keys from args). The parts run once per item
                        and read it as `item` (allowed only in such a fact); the fact is true only if every item
                        gives true. An empty list gives if_empty. A missing list is a missing argument; a value that
                        is not a list is a type_error. A missing field of the item is a missing argument.

The expression language is the frozen v2 lookup format (tracker/facts/expr.py, imported unchanged: names
args, db, db_all, shown, shown_all, events, today, date, len, sum, any, all, min, max, abs, round, exists; arithmetic + - * / % // ** on numbers only), plus only the NEW names
registered here with register_name() (p6 helpers, p7 structure helpers, p8 question helpers). A registered helper is
validated like a built-in name (number of positional arguments, keywords). Unknown names stay rejected.
v5 adds scoped helpers: `with scoped(HelperScope({...})):` makes extra names usable in this context only; the
global registry is not changed (tracker/extract/helpers.py builds the scope from O's helper items).
A helper is called as func(ctx, *args, **keywords); ctx is a Context (the part's recording state, the pending call's
arguments, the message view, the answers hook). Which parts may call a helper depends on the helper's source
(HELPER_USE): a question helper only in a question part, a structure helper in structure and question parts, a
database / event / arguments helper in any part. A question part must call a question helper.

Values when something is missing (p5.md, "The fact sources", rule 5):
  - a missing argument (the expression reads args[...] that the call does not have) -> the fact takes its
    blocking_value; problem "missing_argument";
  - a nonexistent object (x[k] or x.get(k) on None: db(kind, id) or shown(kind, id) found nothing, or .get gave None
    and the expression reads into it) -> the part takes its `if_nonexistent` value (an optional part field;
    default false, as p5 says "a nonexistent id is false"). Not a problem. An expression may also test None itself;
  - a missing field of an object that exists (x[k] on a real dict without k; a list index out of range) -> a bug:
    the fact takes its blocking_value; problem "missing_field";
  - a TypeError on the way (a comparison with None, ...) -> the blocking value; problem "type_error";
  - a None operand of == != in / not in (x.get('k') != 'gold' on a record without 'k') -> a TypeError the same way
    (B1, 2026-12-18: a missing value never passes a check quietly). `is None`, `is not None` and exists(x) stay plain;
  - a value that is not True or False (None from `db(..) and db(..)['n'] > 1` with no record, a number, ...) -> the
    blocking value; problem "not_boolean" (B1: it no longer raises FactEvalError);
  - a None argument into a SCOPED helper (v5 O helper) -> MissingObject: the part takes its if_nonexistent value and
    the helper does not run (B1). Global (v4) helpers are called as before;
  - a helper may raise UseBlockingValue(kind, detail), e.g. p8's "unclear" -> the blocking value; problem kind.
    An "unclear" in a QUESTION part (p12 fix) gives only that part the fact's blocking value: combine (AND / OR) then
    goes on with it, so the other branch of an OR is still evaluated. When the fact's value rests on such a part (it
    would differ with the part's other value; with AND / OR only, the value is then the blocking value), the problem
    is in r["problems"] and "how" is "blocking_value", as before. When the other branch decided the value, "how" is
    "combine", r["problems"] is empty and the unclear answers are listed in r["problems_ignored"] (so a caller that
    reads "problems -> blocking value" stays right). Every other problem (any kind in a code part, any other kind in
    a question part) gives the whole fact its blocking value, as before.
Definition errors raise, they never become a value: NotDefinedYet (a part with expr null, or a name not registered
yet), LookupFormatError (not in the format), LookupEvalError (unknown kind). (FactEvalError is no longer raised by
evaluate(): a result that is not True or False is the problem "not_boolean".)

Order: every code part (database, event, arguments, structure) runs. A question part runs only while `combine` still
needs it (a tiny question is asked only when a check needs it, p8). After a problem in a code part, no question part
runs. A part that did not run has value None and says why in "how" ("not_needed", "not_run").

Standard library only. No LLM call, no network. Never imports gold code or any scoring module. No side effects on
import.
"""
from __future__ import annotations

import ast
import contextlib
import contextvars
import importlib
import itertools
import threading
import keyword
import re
from typing import Any, Callable, Dict, Iterable, List, NamedTuple, Optional, Sequence, Set, Tuple


from tracker.facts import expr as L              # noqa: E402  (frozen; imported unchanged)

SOURCES = ("database", "event", "arguments", "structure", "question")
CODE_SOURCES = ("database", "event", "arguments", "structure")

ITEM = "item"                                           # the current item in a for_each fact

COMBINE_WORDS = ("AND", "OR", "NOT")

# Which part sources may call a helper of a given source.
HELPER_USE = {"database": SOURCES, "event": SOURCES, "arguments": SOURCES,
              "structure": ("structure", "question"), "question": ("question",)}


_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_GET = "__get"            # x.get(k[, d]) is rewritten to __get(x, k[, d])
_SUB = "__sub"            # x[k] is rewritten to __sub(x, k)


# ----------------------------------------------------------------------------------------------- errors

class NotDefinedYet(RuntimeError):
    """A fact cannot run yet: a part has no expression, or it uses a name that is not registered yet."""


class UnknownName(L.LookupFormatError):
    """The expression uses a name that is neither in the lookup format nor registered."""

    def __init__(self, name: str, message: str):
        super().__init__(message)
        self.name = name


class FactEvalError(L.LookupEvalError):
    """A part's expression gave something that is not True or False (two values only)."""


class MissingInput(RuntimeError):
    """A helper needs the message view or the answers hook, and evaluate() did not get it."""


class UseBlockingValue(Exception):
    """Raised on the way: the fact takes its blocking value, and the problem `kind` is recorded."""
    kind = "use_blocking_value"

    def __init__(self, detail: str = "", kind: Optional[str] = None):
        super().__init__(detail)
        if kind is not None:
            self.kind = kind
        self.detail = detail


class MissingArgument(UseBlockingValue):
    """The expression read an argument that the pending call does not have."""
    kind = "missing_argument"


class MissingField(UseBlockingValue):
    """The expression read a field (or list index) that an existing object does not have: a bug (p5 rule 5)."""
    kind = "missing_field"


class MissingObject(Exception):
    """The expression read into None: the object does not exist. The part takes its if_nonexistent value."""


class CombineError(ValueError):
    """`combine` is not a valid AND / OR / NOT expression over part ids."""


# ----------------------------------------------------------------------------------------------- the registry

class Helper(NamedTuple):
    name: str
    func: Callable
    min_args: int
    max_args: int
    keywords: Tuple[str, ...]
    source: str
    doc: str


_REGISTRY: Dict[str, Helper] = {}
_STATE = {"version": 0}                     # changes on every register / unregister (the compile cache uses it)


def register_name(name: str, func: Callable, min_args: int, max_args: int, keywords: Iterable[str] = (),
                  source: Optional[str] = None, doc: str = "") -> Helper:
    """Register a NEW name for fact expressions. It is called as func(ctx, *positional, **keywords) with
    min_args..max_args positional arguments and only the given keywords. `source` is one of SOURCES and says which
    parts may call it (HELPER_USE). A built-in lookup name, a Python keyword, a name starting with '_' or a name that
    is already registered (with another function or other limits) is refused (ValueError). Registering the very same
    helper twice changes nothing."""
    kws = tuple(keywords)
    if not isinstance(name, str) or not _IDENT.match(name) or name.startswith("_") or keyword.iskeyword(name):
        raise ValueError(f"helper name {name!r}: must be a plain name (letters, digits, '_'; not starting with '_')")
    if name in L.FUNCTIONS or name in L.VALUES or name in ("get", ITEM) or name.upper() in COMBINE_WORDS:
        raise ValueError(f"helper name {name!r} is a built-in name of the lookup format; only new names are added")
    if not callable(func):
        raise ValueError(f"helper {name!r}: func is not callable")
    if (not isinstance(min_args, int) or not isinstance(max_args, int) or isinstance(min_args, bool)
            or isinstance(max_args, bool) or not 0 <= min_args <= max_args):
        raise ValueError(f"helper {name!r}: need 0 <= min_args <= max_args (got {min_args!r}, {max_args!r})")
    for k in kws:
        if not isinstance(k, str) or not _IDENT.match(k) or keyword.iskeyword(k):
            raise ValueError(f"helper {name!r}: bad keyword {k!r}")
    if len(set(kws)) != len(kws):
        raise ValueError(f"helper {name!r}: a keyword is listed twice")
    if source not in SOURCES:
        raise ValueError(f"helper {name!r}: source must be one of {SOURCES}, not {source!r}")
    h = Helper(name, func, min_args, max_args, kws, source, doc)
    old = _REGISTRY.get(name)
    if old is not None:
        if old == h:
            return old
        raise ValueError(f"helper {name!r} is already registered (source {old.source}); unregister it first")
    _REGISTRY[name] = h
    _STATE["version"] += 1
    return h


def unregister_name(name: str) -> None:
    """Remove a registered name (KeyError if it is not registered)."""
    del _REGISTRY[name]
    _STATE["version"] += 1


def registered_names() -> Dict[str, Helper]:
    """A copy of the registry: name -> Helper."""
    return dict(_REGISTRY)


# Scoped helpers (v5): extra names seen only inside `with scoped(scope):`, in this thread / context only. The global
# registry above is never touched, so v4 arms (and other threads) do not see them. Default: no scope -> v4 as before.
class HelperScope:
    """A fixed set of extra helpers (name -> Helper). Build it once (per O) and reuse it: its key is part of the
    compile cache key, so a new scope per check would compile again."""
    _ids = itertools.count(1)

    def __init__(self, helpers: Dict[str, Helper], override: Iterable[str] = ()):
        self.helpers = dict(helpers)
        self.override = frozenset(override)         # names that may replace a global one (v5 question runtime)
        self.key = next(HelperScope._ids)


_SCOPE: contextvars.ContextVar = contextvars.ContextVar("fact_eval_helper_scope", default=None)


@contextlib.contextmanager
def scoped(scope: HelperScope):
    """Make the scope's helpers usable (validate, compile, run) inside the with-block, in this context only. A name
    that is also in the global registry is refused (ValueError): a scope adds names, it never replaces one, except
    the names it lists in `override` (v5 replaces ask_first_yes inside its own scope)."""
    clash = sorted((set(scope.helpers) & set(_REGISTRY)) - scope.override)
    if clash:
        raise ValueError(f"scoped helpers clash with registered names: {clash}")
    token = _SCOPE.set(scope)
    try:
        yield scope
    finally:
        _SCOPE.reset(token)


def _active() -> Dict[str, Helper]:
    """The registry in force: the global one, plus the scoped helpers when a scope is active."""
    s = _SCOPE.get()
    return _REGISTRY if s is None else {**_REGISTRY, **s.helpers}


# Built-in helper modules, in the registry order of the live guard, and the functions in each that register its
# helpers. No module registers anything when it is imported: register_all() is called by the build paths (the guard,
# the tracker, the feedback, the offline drivers) and by the tests.
BUILTIN_HELPERS = (
    ("tracker.facts.helpers_db", ("register",)),
    ("tracker.view.message_view", ("register_all",)),
    ("tracker.questions.questions", ("register_helpers", "register_reask_helpers")),
    ("tracker.view.listing", ("register_helpers",)),
    ("tracker.facts.helpers_go_ahead", ("register_helpers",)),
    ("tracker.facts.helpers_code", ("register_helpers",)),
)
_ALL = {"done": False}
_ALL_LOCK = threading.RLock()


def register_all() -> None:
    """Register every built-in helper (BUILTIN_HELPERS). Runs once: a later call changes nothing, so a test double
    put in with unregister_name / register_name stays. The modules are imported here (not at the top) because they
    import this module; importing them registers nothing."""
    with _ALL_LOCK:
        if _ALL["done"]:
            return
        for mod, fns in BUILTIN_HELPERS:
            m = importlib.import_module(mod)
            for fn in fns:
                getattr(m, fn)()
        _ALL["done"] = True


# ----------------------------------------------------------------------------------------------- expressions

class _Validator(L._Validator):
    """The frozen lookup-format validator, plus the registered names. Every other check is the frozen one."""

    def __init__(self, kinds: Optional[Iterable[str]], registry: Dict[str, Helper], values: Iterable[str] = ()):
        super().__init__(kinds)
        self.registry = registry
        self.values = tuple(values)                  # extra value names (ITEM in a for_each fact)
        self.helpers: Set[str] = set()
        self.values_used: Set[str] = set()

    def visit(self, node: ast.AST, bound: frozenset) -> None:
        if (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id not in bound
                and node.id not in L.VALUES and node.id not in L.FUNCTIONS):
            if node.id in self.values:
                self.values_used.add(node.id)
                return None
            if node.id in self.registry:
                self.fail(node, f"function {node.id!r} may only be called")
            raise UnknownName(node.id, f"name {node.id!r} is not allowed: not in the lookup format and not registered"
                                       f" (at column {node.col_offset})")
        return super().visit(node, bound)

    def visit_call(self, node: ast.Call, bound: frozenset) -> None:
        f = node.func
        if isinstance(f, ast.Name) and f.id not in bound and f.id not in L.FUNCTIONS:
            h = self.registry.get(f.id)
            if h is None:
                raise UnknownName(f.id, f"call of {f.id!r} is not allowed: not in the lookup format and not "
                                        f"registered (at column {node.col_offset})")
            for a in node.args:
                if isinstance(a, ast.Starred):
                    self.fail(a, "'*args' is not allowed")
            for k in node.keywords:
                if k.arg is None:
                    self.fail(node, "'**kwargs' is not allowed")
                if k.arg not in h.keywords:
                    self.fail(node, f"{f.id}() has no keyword {k.arg!r}")
            if not h.min_args <= len(node.args) <= h.max_args:
                self.fail(node, f"{f.id}() takes {h.min_args}"
                          + (f" to {h.max_args}" if h.max_args != h.min_args else "") + " positional arguments")
            self.helpers.add(f.id)
            self.calls.add(f.id)
            for a in node.args:
                self.visit(a, bound)
            for k in node.keywords:
                self.visit(k.value, bound)
            return
        return super().visit_call(node, bound)

    def targets(self, t: ast.AST) -> frozenset:
        if isinstance(t, ast.Name) and (t.id in self.registry or t.id in self.values):
            self.fail(t, f"name {t.id!r} cannot be used as a loop variable")
        return super().targets(t)


def validate_expr(expr: str, kinds: Optional[Iterable[str]] = None, values: Iterable[str] = ()) -> dict:
    """Check one part expression: the frozen lookup format plus the registered names (and the extra value names
    `values`: ITEM in a for_each fact). Returns {"calls", "kinds", "helpers", "values"}. Raises LookupFormatError
    (UnknownName for a name that is not registered)."""
    tree = L.parse(expr)
    v = _Validator(kinds, _active(), values)
    v.visit(tree, frozenset())
    return {"calls": sorted(v.calls), "kinds": sorted(v.kinds_used), "helpers": sorted(v.helpers),
            "values": sorted(v.values_used)}


def helper_use_problems(part_source: str, helpers: Iterable[str]) -> List[str]:
    """Problems with the registered helpers a part calls, for the part's source (HELPER_USE)."""
    out = []
    reg = _active()
    used = [reg[h] for h in helpers if h in reg]
    for h in used:
        if part_source not in HELPER_USE[h.source]:
            out.append(f"{h.name}() is a {h.source} helper; a part with source {part_source!r} may not call it")
    if part_source == "question" and not any(h.source == "question" for h in used):
        out.append("a question part must call a registered question helper (p8)")
    return out


class _RewriteAccess(ast.NodeTransformer):
    """x.get(k[, d]) -> __get(x, k[, d]) and x[k] -> __sub(x, k): so a missing argument, a nonexistent object and a
    missing field are told apart."""

    def visit_Call(self, node: ast.Call) -> ast.AST:
        self.generic_visit(node)
        if isinstance(node.func, ast.Attribute) and node.func.attr == "get":
            return ast.copy_location(ast.Call(func=ast.Name(id=_GET, ctx=ast.Load()),
                                              args=[node.func.value] + node.args, keywords=[]), node)
        return node

    def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
        self.generic_visit(node)
        sym = L.ARITH_SYMBOLS[type(node.op)]
        return ast.copy_location(ast.Call(func=ast.Name(id=L.ARITH, ctx=ast.Load()),
                                          args=[ast.Constant(sym), node.left, node.right], keywords=[]), node)

    def visit_UnaryOp(self, node: ast.UnaryOp) -> ast.AST:
        self.generic_visit(node)
        lit = (isinstance(node.operand, ast.Constant) and isinstance(node.operand.value, (int, float))
               and not isinstance(node.operand.value, bool))
        if isinstance(node.op, ast.USub) and not lit:       # -True, -'a', -None go through arith: type_error
            return ast.copy_location(ast.Call(func=ast.Name(id=L.ARITH, ctx=ast.Load()),
                                              args=[ast.Constant("neg"), node.operand], keywords=[]), node)
        return node

    def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
        self.generic_visit(node)
        return ast.copy_location(ast.Call(func=ast.Name(id=_SUB, ctx=ast.Load()), args=[node.value, node.slice],
                                          keywords=[]), node)


_COMPILED: Dict[tuple, tuple] = {}


def compile_expr(expr: str, kinds: Optional[Iterable[str]] = None, values: Iterable[str] = ()) -> tuple:
    """(code, validate_expr info). Validated first; cached by text, kinds, extra values and registry version."""
    values = tuple(values)
    scope = _SCOPE.get()
    key = (expr, tuple(sorted(kinds)) if kinds else None, values, _STATE["version"], scope.key if scope else 0)
    if key not in _COMPILED:
        info = validate_expr(expr, kinds, values)
        tree = ast.fix_missing_locations(_RewriteAccess().visit(L.parse(expr)))
        _COMPILED[key] = (compile(tree, "<fact part>", "eval"), info)
    return _COMPILED[key]


class _ArgDict(dict):
    """The pending call's arguments (a plain dict that knows it holds arguments)."""


class _ArgList(list):
    """A list inside the pending call's arguments."""


def wrap_args(x: Any) -> Any:
    """A copy of the call's arguments in which every dict and list knows it is an argument."""
    if isinstance(x, dict):
        return _ArgDict((k, wrap_args(v)) for k, v in x.items())
    if isinstance(x, list):
        return _ArgList(wrap_args(v) for v in x)
    return x


def _sub(obj: Any, key: Any) -> Any:
    if isinstance(obj, (_ArgDict, _ArgList)):
        try:
            return obj[key]
        except (KeyError, IndexError):
            raise MissingArgument(f"the call has no argument [{key!r}]") from None
    if obj is None:
        raise MissingObject(f"[{key!r}] read on None: the object does not exist")
    try:
        return obj[key]
    except (KeyError, IndexError) as e:
        raise MissingField(f"{type(e).__name__}: [{key!r}] on an existing {type(obj).__name__}") from None


def _get(obj: Any, key: Any, default: Any = None) -> Any:
    if obj is None:
        raise MissingObject(f".get({key!r}) on None: the object does not exist")
    if not isinstance(obj, dict):
        raise TypeError(f".get on a {type(obj).__name__}, not a dict")
    return obj.get(key, default)


# ----------------------------------------------------------------------------------------------- combine

_TOKEN = re.compile(r"\s*(?:(\()|(\))|([A-Za-z_][A-Za-z0-9_]*))")


def _tokens(text: str) -> List[str]:
    out, pos = [], 0
    text = text.rstrip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            raise CombineError(f"unexpected character {text[pos:].lstrip()[:1]!r} at {pos}")
        out.append(m.group(1) or m.group(2) or m.group(3))
        pos = m.end()
    return out


class _CombineParser:
    """or := and ('OR' and)* ; and := not ('AND' not)* ; not := 'NOT' not | atom ; atom := part id | '(' or ')'.
    AND and OR mixed at one level without parentheses is refused (write (A AND B) OR C)."""

    def __init__(self, text: str):
        if not isinstance(text, str) or not text.strip():
            raise CombineError("combine must be a non-empty text")
        self.toks = _tokens(text)
        self.i = 0

    def peek(self) -> Optional[str]:
        return self.toks[self.i] if self.i < len(self.toks) else None

    def take(self) -> str:
        t = self.peek()
        if t is None:
            raise CombineError("unexpected end")
        self.i += 1
        return t

    def parse(self) -> tuple:
        tree = self.parse_or()
        if self.peek() is not None:
            raise CombineError(f"unexpected {self.peek()!r} after a complete expression")
        return _strip_groups(tree)

    def parse_or(self) -> tuple:
        terms = [self.parse_and()]
        while self.peek() == "OR":
            self.take()
            terms.append(self.parse_and())
        if len(terms) == 1:
            return terms[0]
        if any(t[0] == "AND" for t in terms):
            raise CombineError("AND and OR mixed without parentheses; write e.g. (a AND b) OR c")
        return ("OR", terms)

    def parse_and(self) -> tuple:
        terms = [self.parse_not()]
        while self.peek() == "AND":
            self.take()
            terms.append(self.parse_not())
        return terms[0] if len(terms) == 1 else ("AND", terms)

    def parse_not(self) -> tuple:
        if self.peek() == "NOT":
            self.take()
            return ("NOT", self.parse_not())
        return self.parse_atom()

    def parse_atom(self) -> tuple:
        t = self.take()
        if t == "(":
            inner = self.parse_or()
            if self.take() != ")":
                raise CombineError("')' expected")
            return ("GROUP", inner)
        if t == ")" or t in COMBINE_WORDS:
            raise CombineError(f"a part id or '(' expected, got {t!r}")
        if t.upper() in COMBINE_WORDS:
            raise CombineError(f"{t!r}: write AND, OR, NOT in capitals")
        return ("ID", t)


def _strip_groups(t: tuple) -> tuple:
    if t[0] == "GROUP":
        return _strip_groups(t[1])
    if t[0] == "NOT":
        return ("NOT", _strip_groups(t[1]))
    if t[0] in ("AND", "OR"):
        return (t[0], [_strip_groups(x) for x in t[1]])
    return t


_COMBINE_CACHE: Dict[str, tuple] = {}


def parse_combine(text: str) -> tuple:
    """The tree of a combine text: ("ID", part id) | ("NOT", t) | ("AND", [t, ...]) | ("OR", [t, ...]).
    Raises CombineError."""
    if not isinstance(text, str):
        raise CombineError("combine must be a non-empty text")
    if text not in _COMBINE_CACHE:
        _COMBINE_CACHE[text] = _CombineParser(text).parse()
    return _COMBINE_CACHE[text]


def combine_ids(tree: tuple) -> List[str]:
    """The part ids of a combine tree, in left-to-right order, without repeats."""
    out: List[str] = []

    def walk(t):
        if t[0] == "ID":
            if t[1] not in out:
                out.append(t[1])
        elif t[0] == "NOT":
            walk(t[1])
        else:
            for x in t[1]:
                walk(x)

    walk(tree)
    return out


def combine_value(tree: tuple, values: Dict[str, Optional[bool]]) -> Optional[bool]:
    """The value of a combine tree. A part id missing from `values` (or None) is not known yet; the result is then
    None unless the known parts already decide it (AND with a false part, OR with a true part)."""
    op = tree[0]
    if op == "ID":
        v = values.get(tree[1])
        return v if v is None else bool(v)
    if op == "NOT":
        v = combine_value(tree[1], values)
        return None if v is None else not v
    vals = [combine_value(x, values) for x in tree[1]]
    if op == "AND":
        return False if any(v is False for v in vals) else (True if all(v is True for v in vals) else None)
    return True if any(v is True for v in vals) else (False if all(v is False for v in vals) else None)


# ----------------------------------------------------------------------------------------------- the evaluator

_INITIAL_DB: Dict[str, dict] = {}


def initial_db(domain: str) -> dict:
    """τ-bench's data at the start of a conversation (one copy per process, never changed)."""
    if domain not in _INITIAL_DB:
        from tracker.state.state import load_db
        _INITIAL_DB[domain] = load_db(domain)
    return _INITIAL_DB[domain]


def must(obj: Any, what: str) -> Any:
    """obj, or MissingObject (the part takes the value of `if_nonexistent`) when it is None."""
    if obj is None:
        raise MissingObject(f"{what} does not exist")
    return obj


class CheckContext:
    """The one interface a fact helper gets as its first argument (helpers read nothing else of the check).
    Attributes:
      fact, part_id, part   the fact name, the part id and the part entry (None outside evaluate())
      item                  the current item in a for_each fact (else None)
      domain                the domain (given, else the state's, else the view's)
      state                 the part's recording state (RecordingState: reads are recorded); given, else the
                            view's state; None when neither has one
      args                  the pending call's arguments as evaluate() got them (a dict, maybe empty)
      notes                 the evidence notes so far
    Methods:
      note(x)               add an evidence note (shown by the messages, p10)
      arg(key)              an argument, or MissingArgument (the fact takes its blocking value)
      call_args()           args when it is a non-empty dict, else the view's pending call arguments
      view()                the message view, or MissingInput;  maybe_view(): the view or None
      answers()             the answers hook (has ask()), or MissingInput
      tool()                the pending call's tool: the view's, else the state's (needs the view)
      db(kind, id)          a database record through the recording state (None for a non-string id; no state:
                            MissingInput)
      initial_db()          τ-bench's data of the domain at the start of a conversation
      ask_first_yes(qid, candidates, **kw)   the registered question helper ask_first_yes_v4 (late-bound through
                            the registry, so a test double put in the registry is the one asked)"""

    def __init__(self, fact: Optional[str] = None, part_id: Optional[str] = None, part: Optional[dict] = None,
                 state: Any = None, args: Optional[dict] = None, view: Any = None, answers: Any = None,
                 item: Any = None, domain: Optional[str] = None):
        self.fact = fact
        self.part_id = part_id
        self.part = part
        self.state = state if state is not None else getattr(view, "state", None)
        self.args = args
        self.item = item
        self.domain = domain or getattr(state, "domain", None) or getattr(view, "domain", None)
        self.notes: List[Any] = []
        self._view = view
        self._answers = answers

    @classmethod
    def of(cls, state: Any = None, view: Any = None, args: Optional[dict] = None, domain: Optional[str] = None,
           answers: Any = None) -> "CheckContext":
        """A context outside evaluate() (the guard's own reads, scoring, tests); args None: the view's pending
        call arguments."""
        if args is None:
            args = dict(getattr(view, "pending_args", None) or {})
        return cls(state=state, args=args, view=view, answers=answers, domain=domain)

    def note(self, x: Any) -> None:
        self.notes.append(x)

    def arg(self, key: str) -> Any:
        if not isinstance(self.args, dict) or key not in self.args:
            raise MissingArgument(f"the call has no argument [{key!r}]")
        return self.args[key]

    def call_args(self) -> Dict[str, Any]:
        a = self.args
        if isinstance(a, dict) and a:
            return a
        return dict(self.view().pending_args or {})

    def view(self) -> Any:
        if self._view is None:
            raise MissingInput(f"{self.fact}: part {self.part_id!r} needs the message view (view=...)")
        return self._view

    def maybe_view(self) -> Any:
        return self._view

    def answers(self) -> Any:
        if self._answers is None:
            raise MissingInput(f"{self.fact}: part {self.part_id!r} needs the answers hook (answers=...)")
        if not callable(getattr(self._answers, "ask", None)):
            raise MissingInput(f"{self.fact}: the answers hook has no ask()")
        return self._answers

    def tool(self) -> Optional[str]:
        v = self.view()
        if v.pending_tool is not None:
            return v.pending_tool
        st = self.state
        return ((getattr(st, "pending", None) or {}).get("tool")) if st is not None else None

    def db(self, kind: str, oid: Any) -> Any:
        if self.state is None:
            raise MissingInput("this helper needs the state (database)")
        return self.state.db_get(kind, oid) if isinstance(oid, str) else None

    def initial_db(self) -> dict:
        return initial_db(self.domain)

    def ask_first_yes(self, qid: str, candidates: Any, **kw: Any) -> bool:
        h = _REGISTRY.get("ask_first_yes_v4")
        if h is None:
            raise NotDefinedYet("ask_first_yes_v4 is not registered (fact_eval.register_all())")
        return h.func(self, qid, candidates, **kw)





def _bind(h: Helper, ctx: CheckContext, none_blocks: bool = False) -> Callable:
    """The helper as the expression calls it. none_blocks (v5 scoped helpers only): a None argument is a record that
    does not exist -> MissingObject (the part takes its if_nonexistent value) and the helper does not run. Absence is
    tested outside the helper (exists(x), x is None). The global (v4) helpers are called as before."""
    def call(*a, **kw):
        if none_blocks and (any(x is None for x in a) or any(x is None for x in kw.values())):
            raise MissingObject(f"{h.name}(): an argument is None: the record does not exist")
        return h.func(ctx, *a, **kw)
    call.__name__ = h.name
    return call


def compile_entry(entry: dict, name: str = "<fact>", kinds: Optional[Iterable[str]] = None) -> Dict[str, tuple]:
    """part id -> (code, info) for every part. Raises NotDefinedYet (expr null, or a name not registered yet) or
    LookupFormatError. Every part is checked before any part runs, so an unfinished fact never runs. In a fact with
    for_each the parts may read ITEM."""
    values = (ITEM,) if entry.get("for_each") else ()
    out = {}
    for pid, part in entry["parts"].items():
        expr = part.get("expr")
        if expr is None:
            raise NotDefinedYet(f"{name}: part {pid!r} ({part.get('source')}) has no expression yet "
                                f"(p6: database, event, arguments; p7: structure; p8: question)")
        try:
            code, info = compile_expr(expr, kinds, values)
        except UnknownName as e:
            raise NotDefinedYet(f"{name}: part {pid!r} uses {e.name!r}, which is not registered (yet): {e}") from None
        bad = helper_use_problems(part.get("source"), info["helpers"])
        if bad:
            raise L.LookupFormatError(f"{name}: part {pid!r}: " + "; ".join(bad))
        out[pid] = (code, info)
    return out


_NO_ITEM = object()


def effective_who(entry: dict, part: dict) -> Optional[str]:
    """The part's own `who` when it has one, else the fact's."""
    return part.get("who") or entry.get("who")


def _blank_part(entry: dict, part: dict) -> dict:
    return {"value": None, "source": part["source"], "who": effective_who(entry, part), "reads": [],
            "how": "not_run", "detail": None, "notes": []}


def _run_part(name: str, pid: str, entry: dict, code: Any, info: dict, state: Any, wargs: dict, item: Any,
              view: Any, answers: Any, recording: type) -> dict:
    """One part, once: {"value", "source", "who", "reads", "how", "detail", "notes"} and maybe "problem"."""
    part = entry["parts"][pid]
    rs = recording(state)
    ctx = CheckContext(name, pid, part, rs, wargs, view, answers, None if item is _NO_ITEM else item)
    env = L.bindings(rs, wargs)
    env[_GET] = _get
    env[_SUB] = _sub
    env[L.ARITH] = L.arith
    if item is not _NO_ITEM:
        env[ITEM] = item
    reg = _active()
    scope = _SCOPE.get()
    o_helpers = frozenset(scope.helpers) - scope.override if scope is not None else frozenset()
    for h in info["helpers"]:
        env[h] = _bind(reg[h], ctx, h in o_helpers)
    out = dict(_blank_part(entry, part), reads=rs.reads, how="value", notes=ctx.notes)
    try:
        raw = eval(code, env)                     # noqa: S307 - validated expression, no builtins
    except MissingObject as e:
        out.update(value=bool(part.get("if_nonexistent") or False), how="nonexistent", detail=str(e))
        return out
    except UseBlockingValue as e:
        out.update(how="problem", detail=e.detail or str(e), problem=e.kind)
        return out
    except (KeyError, IndexError) as e:          # inside a helper or a built-in: a missing field
        out.update(how="problem", detail=f"{type(e).__name__}: {e}", problem="missing_field")
        return out
    except TypeError as e:
        out.update(how="problem", detail=f"TypeError: {e}", problem="type_error")
        return out
    if raw is not True and raw is not False:        # None, a number, a dict ...: the blocking value, never a raise
        out.update(how="problem", problem="not_boolean",
                   detail=f"gave a {type(raw).__name__} ({str(raw)[:80]}), not True or False (two values only)")
        return out
    out["value"] = raw
    return out


SOFT_KIND = "unclear"        # the problem kind that gives only its question part the blocking value (p12 fix)


class _Pass:
    """The parts of a fact, evaluated once (once per item in a for_each fact)."""

    def __init__(self, name: str, entry: dict, compiled: Dict[str, tuple], tree: tuple, state: Any, wargs: dict,
                 item: Any, index: Optional[int], view: Any, answers: Any, recording: type):
        self.name, self.entry, self.compiled, self.tree = name, entry, compiled, tree
        self.state, self.wargs, self.item, self.index = state, wargs, item, index
        self.view, self.answers, self.recording = view, answers, recording
        self.parts = {pid: _blank_part(entry, p) for pid, p in entry["parts"].items()}
        self.problems: List[dict] = []
        self.known: Dict[str, bool] = {}
        self.soft: List[str] = []                # question parts whose "unclear" gave them the blocking value
        self.value: Optional[bool] = None

    def run(self, pid: str) -> None:
        code, info = self.compiled[pid]
        r = _run_part(self.name, pid, self.entry, code, info, self.state, self.wargs, self.item, self.view,
                      self.answers, self.recording)
        kind = r.pop("problem", None)
        if kind is not None:
            self.problems.append({"kind": kind, "part": pid, "item": self.index, "detail": r["detail"]})
            if kind == SOFT_KIND and self.entry["parts"][pid]["source"] == "question":
                self.known[pid] = bool(self.entry["blocking_value"])      # this part only (p12 fix)
                self.soft.append(pid)
        else:
            self.known[pid] = r["value"]
        self.parts[pid] = r

    def hard_problems(self) -> List[dict]:
        """The problems that give the whole fact its blocking value (all but a question part's unclear)."""
        return [x for x in self.problems if x["part"] not in self.soft]

    def rests_on_soft(self) -> bool:
        """True when the value would differ (or be undecided) with any soft part's other value."""
        for pid in self.soft:
            flipped = dict(self.known, **{pid: not self.known[pid]})
            if combine_value(self.tree, flipped) != self.value:
                return True
        return False

    def run_code(self) -> None:
        """Every code part (database, event, arguments, structure)."""
        for pid, p in self.entry["parts"].items():
            if p["source"] != "question":
                self.run(pid)

    def resolve(self) -> Optional[bool]:
        """Run the question parts that combine still needs, one at a time; the value, or None after a problem that
        gives the whole fact its blocking value (a question part's unclear gives only that part the blocking value)."""
        order = combine_ids(self.tree)
        while not self.hard_problems():
            v = combine_value(self.tree, self.known)
            if v is not None:
                self.value = v
                return v
            unknown = [p for p in order if p not in self.known]
            pick = next((p for p in unknown if combine_value(self.tree, dict(self.known, **{p: True}))
                         != combine_value(self.tree, dict(self.known, **{p: False}))), unknown[0])
            self.run(pick)
        return None

    def mark_not_needed(self) -> None:
        for r in self.parts.values():
            if r["how"] == "not_run":
                r["how"] = "not_needed"


def _arg_path(wargs: Any, path: str) -> Any:
    x = wargs
    for key in path.split("."):
        x = _sub(x, key)
    return x


def _result(name: str, entry: dict, value: bool, how: str, parts: dict, items: Optional[list],
            deciding: Optional[int], passes: Sequence[_Pass], problems: List[dict],
            ignored: Optional[List[dict]] = None) -> dict:
    reads: List[dict] = []
    notes: List[dict] = []
    for p in passes:
        for pid, r in p.parts.items():
            for x in r["reads"]:
                if x not in reads:
                    reads.append(x)
            notes += [{"part": pid, "item": p.index, "note": n} for n in r["notes"]]
    return {
        "fact": name,
        "value": bool(value),
        "source": list(entry.get("sources") or []),
        "how": how,
        "parts": parts,
        "items": items,
        "deciding_item": deciding,
        "evidence": {"text": entry.get("evidence"), "notes": notes},
        "reads": reads,
        "problems": problems,
        "problems_ignored": list(ignored or []),
        "blocking_value": entry["blocking_value"],
    }


# ----------------------------------------------------------------------------------------------- recording state

class RecordingState:
    """Wraps a State and records what a lookup reads: db / shown objects (kind, id, found), db_all / shown_all
    (kind, count), events (filter and the indices of the events returned). Everything else is passed through.
    Fact expressions are evaluated on this wrapper (evaluate(); was tracker/state/replay.py, deleted in P7)."""

    def __init__(self, state: Any):
        self._st = state
        self.reads: List[dict] = []

    def __getattr__(self, name: str) -> Any:
        return getattr(self._st, name)

    def _note(self, entry: dict) -> None:
        if entry not in self.reads:
            self.reads.append(entry)

    def db_get(self, kind: str, oid: Any) -> Any:
        obj = self._st.db_get(kind, oid)
        self._note({"read": "db", "kind": kind, "id": oid, "found": obj is not None})
        return obj

    def shown_get(self, kind: str, oid: Any) -> Any:
        obj = self._st.shown_get(kind, oid)
        self._note({"read": "shown", "kind": kind, "id": oid, "found": obj is not None})
        return obj

    def db_all(self, kind: str) -> List[Any]:
        out = self._st.db_all(kind)
        self._note({"read": "db_all", "kind": kind, "n": len(out)})
        return out

    def shown_all(self, kind: str) -> List[Any]:
        out = self._st.shown_all(kind)
        self._note({"read": "shown_all", "kind": kind, "n": len(out)})
        return out

    def events_where(self, tool: Any = None, ok: Optional[bool] = None) -> List[dict]:
        out = self._st.events_where(tool=tool, ok=ok)
        tools = None if tool is None else ([tool] if isinstance(tool, str) else sorted(tool))
        self._note({"read": "events", "tool": tools, "ok": ok, "indices": [e["index"] for e in out]})
        return out


def evaluate(entry: dict, state: Any, args: Optional[dict] = None, view: Any = None, answers: Any = None, *,
             name: Optional[str] = None) -> dict:
    """The value of one fact (an entry of a fact file) on a State (state.py) for the pending call's arguments
    (`args`; None: the state's pending call). See the module text for the result and the rules."""
    name = name or "<fact>"
    blocking = entry.get("blocking_value")
    if not isinstance(blocking, bool):
        raise ValueError(f"{name}: blocking_value must be true or false")
    kinds = getattr(state, "_kinds", None)
    compiled = compile_entry(entry, name, sorted(kinds) if kinds else None)
    tree = parse_combine(entry["combine"])
    if args is None:
        args = (getattr(state, "pending", None) or {}).get("args") or {}
    wargs = wrap_args(args)
    fe = entry.get("for_each")
    problems: List[dict] = []
    passes: List[_Pass] = []

    def new(item: Any, index: Optional[int]) -> _Pass:
        return _Pass(name, entry, compiled, tree, state, wargs, item, index, view, answers, RecordingState)

    if fe:
        try:
            items = _arg_path(wargs, fe["arg"])
        except (MissingArgument, MissingObject):
            problems.append({"kind": "missing_argument", "part": None, "item": None,
                             "detail": f"for_each: the call has no list argument {fe['arg']!r}"})
        except TypeError as e:                           # a step of the path is not an object
            problems.append({"kind": "type_error", "part": None, "item": None,
                             "detail": f"for_each: argument path {fe['arg']!r}: {e}"})
        else:
            if isinstance(items, list):
                passes = [new(x, i) for i, x in enumerate(items)]
            else:
                problems.append({"kind": "type_error", "part": None, "item": None,
                                 "detail": f"for_each: argument {fe['arg']!r} is a {type(items).__name__}, not a list"})
    else:
        passes = [new(_NO_ITEM, None)]
    for p in passes:                                     # every code part of every item
        p.run_code()
        problems += p.problems
    value: Optional[bool] = None
    deciding: Optional[_Pass] = None
    if problems:
        deciding = next((p for p in passes if p.problems), None)
    elif not passes:                                     # for_each over an empty list
        value = bool(fe["if_empty"])
    else:
        value = True
        for p in passes:                                 # the questions, item by item, while they matter
            deciding = p
            v = p.resolve()
            problems += p.problems
            if v is None:
                break
            if v is False:
                value = False
                break
        if not any(p.hard_problems() for p in passes):
            for p in passes:
                p.mark_not_needed()
    hard = [x for x in problems if not any(x in p.problems and x["part"] in p.soft for p in passes)]
    ignored: List[dict] = []
    if hard:
        value, how = blocking, "blocking_value"
    elif problems and any(p.value is not None and p.rests_on_soft() for p in passes
                          if p is deciding or value is True):
        how = "blocking_value"           # the value rests on a question part's unclear answer: it is the blocking value
    elif problems:                       # the other branch decided: the unclear answers did not matter (p12 fix)
        how, ignored, problems = "combine", problems, []
    else:
        how = "combine"
    parts = deciding.parts if deciding is not None else {}
    items_out = [{"index": p.index, "value": p.value, "parts": p.parts} for p in passes] if fe else None
    return _result(name, entry, value, how, parts, items_out, deciding.index if (fe and deciding) else None, passes,
                   problems, ignored)


def blocking_result(entry: dict, kind: str, detail: str = "", *, name: Optional[str] = None) -> dict:
    """The result shape of evaluate() for a fact that takes its blocking value because of an error found outside the
    evaluator (p9: a replay mismatch, a parse problem). The problem is recorded; no part runs."""
    name = name or "<fact>"
    if not isinstance(entry.get("blocking_value"), bool):
        raise ValueError(f"{name}: blocking_value must be true or false")
    parts = {pid: _blank_part(entry, p) for pid, p in entry["parts"].items()}
    return _result(name, entry, entry["blocking_value"], "blocking_value", parts,
                   [] if entry.get("for_each") else None, None, [],
                   [{"kind": kind, "part": None, "item": None, "detail": detail}])
