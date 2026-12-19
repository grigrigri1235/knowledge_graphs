"""helpers: helper static check; run with deep copies; any error is a blocking value. Contract: helpers B1-B26."""
from __future__ import annotations

import ast
import builtins
import copy
import datetime as _dt
import math
from math import isfinite as _isfinite
from typing import Any, Iterable, Mapping, Sequence

_ALLOWED_MOD_OBJS = {"datetime": _dt, "math": math}
MAX_LINES: int = 80
MAX_CHARS: int = 4000
MAX_NODES: int = 600
ALLOWED_MODULES: tuple[str, ...] = ("datetime", "math")
ALLOWED_BUILTINS: frozenset[str] = frozenset(
    "abs all any bool dict divmod enumerate filter float int isinstance len list map max min "
    "range reversed round set sorted str sum tuple zip".split()
)
ALLOWED_EXCEPTIONS: frozenset[str] = frozenset(
    "Exception ValueError TypeError KeyError IndexError AttributeError OverflowError ZeroDivisionError".split()
)
REFUSED_NAMES: frozenset[str] = frozenset(
    "__import__ breakpoint builtins compile delattr dir eval exec exit getattr globals help id "
    "importlib input locals memoryview object open os print quit setattr subprocess super sys "
    "type vars".split()
)
REFUSED_ATTRS: frozenset[str] = frozenset(
    "choice choices ctime format format_map func_closure func_code func_globals getrandbits gmtime "
    "localtime monotonic mro now os perf_counter process_time randint random randrange shuffle "
    "sleep strftime_now subprocess sys time time_ns today uniform urandom utcnow with_traceback".split()
)
REFUSED_ATTR_PREFIXES: tuple[str, ...] = ("_", "co_", "f_", "gi_", "cr_", "ag_", "tb_")


_REFUSED_SYNTAX = (
    (ast.ClassDef, "class"), (ast.Global, "global"), (ast.Nonlocal, "nonlocal"), (ast.Lambda, "lambda"),
    (ast.FunctionDef, "nested def"), (ast.AsyncFunctionDef, "async def"), (ast.While, "while"),
    (ast.With, "with"), (ast.AsyncWith, "async with"), (ast.AsyncFor, "async for"), (ast.Await, "await"),
    (ast.Yield, "yield"), (ast.YieldFrom, "yield from"), (ast.Delete, "del"),
    (ast.Import, "nested import"), (ast.ImportFrom, "nested import"), (ast.AnnAssign, "annotation"),
)


def _bad_attr(a: str) -> bool:
    return a in REFUSED_ATTRS or a.startswith(REFUSED_ATTR_PREFIXES)


def _bad_name(n: str) -> bool:
    return n in REFUSED_NAMES or (n.startswith("__") and n.endswith("__"))


def _pos(n: ast.AST) -> tuple[int, int]:
    return (getattr(n, "lineno", 0), getattr(n, "col_offset", 0))


def _root(n: ast.AST) -> str | None:
    while isinstance(n, (ast.Attribute, ast.Subscript)):
        n = n.value
    return n.id if isinstance(n, ast.Name) else None


def _check(src: Any, name: Any, params: Any) -> list[str]:
    probs: list[tuple[tuple[int, int], str]] = []

    def add(pos, code, detail):
        probs.append((pos, f"{code}: {detail}"))

    if not isinstance(src, str):
        return ["syntax: source is not text"]
    if len(src.splitlines()) > MAX_LINES:
        add((0, 0), "size_lines", f"more than {MAX_LINES} lines")
    if len(src) > MAX_CHARS:
        add((0, 0), "size_chars", f"more than {MAX_CHARS} characters")
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
        return [f"syntax: {e}"] if not probs else [p for _, p in probs] + [f"syntax: {e}"]
    if len(list(ast.walk(tree))) > MAX_NODES:
        add((0, 0), "size_nodes", f"more than {MAX_NODES} nodes")

    body = list(tree.body)
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        body = body[1:]
    funcs: list[ast.FunctionDef] = []
    aliases: set[str] = set()
    seen_func = False
    for st in body:
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if isinstance(st, ast.AsyncFunctionDef):
                add(_pos(st), "refused_syntax", "async def")
            funcs.append(st)
            seen_func = True
        elif isinstance(st, (ast.Import, ast.ImportFrom)):
            if seen_func:
                add(_pos(st), "import", "import after the function")
            if isinstance(st, ast.Import):
                for a in st.names:
                    if "." in a.name or a.name not in ALLOWED_MODULES:
                        add(_pos(st), "import", f"module {a.name!r} not allowed")
                    elif a.asname and _bad_name(a.asname):
                        add(_pos(st), "refused_name", a.asname)
                    else:
                        aliases.add(a.asname or a.name)
            else:
                if st.level or st.module not in ALLOWED_MODULES:
                    add(_pos(st), "import", f"module {'.' * st.level}{st.module or ''} not allowed")
                for a in st.names:
                    if a.name == "*":
                        add(_pos(st), "import", "star import")
                    elif _bad_name(a.name) or _bad_attr(a.name) or a.name in ("sys", "os"):
                        add(_pos(st), "import", f"name {a.name!r} not allowed")
                    elif a.asname and _bad_name(a.asname):
                        add(_pos(st), "refused_name", a.asname)
                    else:
                        if st.module in ALLOWED_MODULES and not st.level and not hasattr(_ALLOWED_MOD_OBJS[st.module], a.name):
                            add(_pos(st), "import", f"name {a.name!r} not in module {st.module!r}")
                        aliases.add(a.asname or a.name)
        else:
            add(_pos(st), "top_level", type(st).__name__)
    if len(funcs) != 1:
        add((0, 0), "function", f"expected exactly one function, found {len(funcs)}")
    if not funcs:
        return _fin(probs)
    fn = funcs[0]
    if not isinstance(name, str) or fn.name != name:
        add(_pos(fn), "function", f"function must be named {name!r}, got {fn.name!r}")
    a = fn.args
    ok_params = isinstance(params, (list, tuple)) and all(isinstance(p, str) and p.isidentifier() for p in params) and len(set(params)) == len(params)
    if not ok_params:
        add(_pos(fn), "params", "params must be unique identifiers")
    if a.vararg or a.kwarg or a.kwonlyargs or a.posonlyargs or a.defaults or a.kw_defaults:
        add(_pos(fn), "params", "only plain arguments allowed")
    allargs = a.posonlyargs + a.args + a.kwonlyargs + [x for x in (a.vararg, a.kwarg) if x]
    if any(x.annotation for x in allargs):
        add(_pos(fn), "params", "annotation")
    if fn.returns:
        add(_pos(fn), "refused_syntax", "annotation")
    if fn.decorator_list:
        add(_pos(fn), "refused_syntax", "decorator")
    if [x.arg for x in a.args] != (list(params) if ok_params else None):
        add(_pos(fn), "params", f"arguments must be exactly {params!r}")

    bound: set[str] = {x.arg for x in allargs} | aliases
    stmts = fn.body
    nodes = [n for s in stmts for n in ast.walk(s)]
    for n in nodes:
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            bound.add(n.id)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            bound.add(n.name)
        elif isinstance(n, (ast.MatchAs, ast.MatchStar)) and n.name:
            bound.add(n.name)
        elif isinstance(n, ast.MatchMapping) and n.rest:
            bound.add(n.rest)
    known = bound | ALLOWED_BUILTINS | ALLOWED_EXCEPTIONS
    for n in nodes:
        p = _pos(n)
        for cls, label in _REFUSED_SYNTAX:
            if type(n) is cls:
                add(p, "refused_syntax", label)
        if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef) and n.decorator_list:
            add(p, "refused_syntax", "decorator")
        if isinstance(n, ast.Name):
            if _bad_name(n.id):
                add(p, "refused_name", n.id)
            elif n.id == fn.name:
                add(p, "recursion", n.id)
            elif isinstance(n.ctx, ast.Load) and n.id not in known:
                add(p, "unknown_name", n.id)
        elif isinstance(n, ast.Attribute):
            if _bad_attr(n.attr):
                add(p, "refused_attr", n.attr)
            if isinstance(n.ctx, (ast.Store, ast.Del)):
                add(p, "module_attr_write", n.attr)
        elif isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and _root(n) in aliases:
            add(p, "module_attr_write", "subscript of module name")
        elif isinstance(n, ast.MatchClass):
            for k in n.kwd_attrs:
                if _bad_attr(k):
                    add(p, "refused_attr", k)
    return _fin(probs)


def _fin(probs):
    out: list[str] = []
    for _, t in sorted(probs, key=lambda x: x[0]):
        if t not in out:
            out.append(t)
    return out


def check_helper(src: str, name: str, params: list[str]) -> list[str]:
    """Static problems of one helper source, [] when fine. AST only, nothing runs, never raises."""
    try:
        return _check(src, name, params)
    except Exception as e:  # never raises
        return [f"syntax: checker failure {type(e).__name__}"]


class HelperError(TypeError):
    """Raised by HelperSet.call for every failure. `.kind` is one of: none_arg, raised, non_plain, non_finite, unknown, arg_count, not_runnable. [A2-X39]"""

    def __init__(self, message: str = "", kind: str = "raised") -> None:
        super().__init__(message)
        self.kind = kind


_HELPER_NS_NAME = "<v5 helper>"
_RUNTIME_STDLIB = frozenset({"datetime", "math", "time", "_strptime", "locale", "_locale", "calendar"})


def _import_hook(name, globals=None, locals=None, fromlist=(), level=0):
    if globals is not None and globals.get("__name__") != _HELPER_NS_NAME:
        if name in _RUNTIME_STDLIB:  # after load: only stdlib C code reaches here
            return __import__(name, globals, locals, fromlist, level)
        raise ImportError(f"import of {name!r} not allowed")
    if level or name not in ALLOWED_MODULES:
        raise ImportError(f"import of {name!r} not allowed")
    return __import__(name, None, None, fromlist, 0)


def _builtins_ns() -> dict:
    ns = {n: getattr(builtins, n) for n in (ALLOWED_BUILTINS | ALLOWED_EXCEPTIONS)}
    ns["__import__"] = _import_hook
    return ns


def _check_plain(v: Any) -> None:
    t = type(v)
    if v is None or t in (bool, int, str):
        return
    if t is float:
        if not _isfinite(v):
            raise HelperError("non-finite number in result", "non_finite")
        return
    if t is list:
        for x in v:
            _check_plain(x)
        return
    if t is dict:
        for k, x in v.items():
            if type(k) is not str:
                raise HelperError("dict key is not text", "non_plain")
            _check_plain(x)
        return
    raise HelperError(f"result is not a plain value: {t.__name__}", "non_plain")


def _field(it: Any, key: str) -> Any:
    if isinstance(it, Mapping):
        return it.get(key)
    v = getattr(it, key, None)
    if v is None:
        ex = getattr(it, "extra", None)
        if isinstance(ex, Mapping):
            v = ex.get(key)
            if v is None and isinstance(ex.get("helper"), Mapping):
                v = ex["helper"].get(key)
    return v


class HelperSet:
    def __init__(self, items: Iterable[Mapping] = ()) -> None:
        self._names: list[str] = []
        self._params: dict[str, tuple[str, ...]] = {}
        self._problems: dict[str, list[str]] = {}
        self._funcs: dict[str, Any] = {}
        for it in items:
            name = _field(it, "name")
            raw = _field(it, "params")
            src = _field(it, "python")
            bad = []
            if not isinstance(name, str):
                bad.append("function: name is not text")
                name = str(name)
            if raw is None:
                raw = []
            if isinstance(raw, (list, tuple)):
                params = list(raw)
            else:
                params = []
                bad.append("params: params is not a list")
            if name not in self._params:
                self._names.append(name)
            self._params[name] = tuple(params)
            probs = bad or check_helper(src, name, params)
            if probs:
                self._problems[name] = probs
                self._funcs.pop(name, None)
                continue
            self._problems.pop(name, None)
            try:
                ns: dict = {"__builtins__": _builtins_ns(), "__name__": _HELPER_NS_NAME}
                exec(compile(src, f"<helper {name}>", "exec"), ns)
                ns["__name__"] = "<v5 helper loaded>"
                self._funcs[name] = ns[name]
            except Exception as e:
                self._problems[name] = [f"function: cannot load: {type(e).__name__}: {e}"]

    @classmethod
    def from_o(cls, o) -> "HelperSet":
        """Build from the `helper` items of an O object."""
        return cls([it for it in o.items if _field(it, "kind") == "helper"])

    @classmethod
    def from_items(cls, items: Iterable[Mapping]) -> "HelperSet":
        """Build from dicts with keys name, params, python."""
        return cls(items)

    def names(self) -> list[str]:
        return list(self._names)

    def has(self, name: str) -> bool:
        return name in self._params

    def params(self, name: str) -> tuple[str, ...]:
        return self._params[name]

    def problems(self) -> dict[str, list[str]]:
        return {k: list(v) for k, v in self._problems.items()}

    def call(self, name: str, args: Sequence[Any]) -> Any:
        """Run one helper on deep copies of args; any failure raises HelperError."""
        if not isinstance(name, str) or name not in self._params:
            raise HelperError(f"unknown helper {name!r}", "unknown")
        if len(args) != len(self._params[name]):
            raise HelperError(f"{name} takes {len(self._params[name])} arguments, got {len(args)}", "arg_count")
        fn = self._funcs.get(name)
        if fn is None:
            raise HelperError(f"helper {name!r} is not runnable", "not_runnable")
        if any(a is None for a in args):
            raise HelperError(f"helper {name!r} got a missing record", "none_arg")
        try:
            res = fn(*copy.deepcopy(list(args)))
        except Exception as e:
            raise HelperError(f"{type(e).__name__}: {e}", "raised") from e
        try:
            _check_plain(res)
        except RecursionError as e:
            raise HelperError("result too deep", "non_plain") from e
        return res
