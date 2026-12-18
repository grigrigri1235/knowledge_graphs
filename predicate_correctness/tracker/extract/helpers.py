"""Helper items of O: small pure Python functions written by the Stage 1 model, callable from O expressions.

A helper item (O kind "helper") holds `name`, `params` (argument names), `docstring` and `python` (the source of ONE
pure function named `name` with exactly `params` as its arguments). Spec: specs/O_format.md, "Helper items".

    from tracker.extract import helpers as H
    H.check(name, params, python)     # static safety problems, [] when fine; never raises
    scope = H.scope_for(o)            # compiles O's helpers once -> fact_eval.HelperScope (cached per O object)
    with H.bound(o):                  # helpers usable in v4 fact expressions, in this context (thread) only
        fact_eval.evaluate(...)

Static check (AST, no run): imports only from `datetime` and `math`; no `open eval exec compile __import__ globals
locals vars getattr setattr delattr input breakpoint` (and other names outside an allow-list); no `__x__` name and no
attribute starting with "_"; no attribute or name `os sys subprocess`; no `.format` / `.format_map` (they can read
attributes from a text); no while loop (for loops only); no nested def, lambda or class; no with, global, nonlocal,
yield, async; no decorators, default values or annotations; no `**` (a power operator hangs on 10**10**9); no int literal above
MAX_LITERAL (10**6) and no range() whose literal-only bound is above it (a helper cannot loop 10**9 times); no frame/code/traceback attributes (gi_frame, f_back,
f_globals, co_* ...) and no clock or random access (now, utcnow, today, time, random ...); a size limit. A name read in the body must be an argument, a local, an
import, or an allowed builtin.

Run time: the source is executed once in a namespace with only the allowed builtins and an import hook that serves
`datetime` and `math`. The wrapper drops v4's ctx, passes deep copies of the arguments (a helper cannot change DB rows),
materializes lazy results (map, filter, zip, generators, any iterator, range) into lists INSIDE the error catch, then
requires a plain result (int float str bool None, list, tuple, dict of those; else TypeError), so a late error cannot
escape as a raw exception. It turns ANY exception into TypeError, so fact_eval's existing path applies (problem type_error -> blocking value).

Scoping: nothing is put in fact_eval's global registry. `bound(o)` enters fact_eval.scoped(), a ContextVar overlay:
only code running inside the with-block, in the same thread/context, sees the helpers. v4 arms never do.

Standard library only. No LLM call, no network. Generic: no domain names in this file.
"""
from __future__ import annotations

import ast
import builtins
import collections.abc
import contextlib
import copy
import importlib
from typing import Any, Callable, Dict, Iterable, List, Optional

from tracker.facts import fact_eval as FE

ALLOWED_MODULES = ("datetime", "math")
MAX_CHARS = 4000
MAX_LINES = 80
MAX_NODES = 600
MAX_LITERAL = 10 ** 6                # largest int literal, and largest literal range() bound, in a helper
HELPER_SOURCE = "arguments"          # fact_eval source: callable from any part kind (HELPER_USE)

SAFE_BUILTINS = ("abs", "all", "any", "bool", "dict", "divmod", "enumerate", "filter", "float", "int", "isinstance",
                 "len", "list", "map", "max", "min", "range", "reversed", "round", "set", "sorted", "str", "sum",
                 "tuple", "zip", "Exception", "ValueError", "TypeError", "KeyError", "IndexError", "AttributeError",
                 "OverflowError", "ZeroDivisionError",
                 "True", "False", "None")
DENY_NAMES = frozenset({"open", "eval", "exec", "compile", "__import__", "globals", "locals", "vars", "getattr",
                        "setattr", "delattr", "input", "breakpoint", "help", "exit", "quit", "memoryview", "type",
                        "object", "super", "dir", "id", "print", "os", "sys", "subprocess", "importlib", "builtins"})
DENY_ATTRS = frozenset({
    "os", "sys", "subprocess", "format", "format_map",
    # frame / code / traceback introspection (any "_x" attribute is refused separately)
    "gi_frame", "gi_code", "gi_yieldfrom", "cr_frame", "cr_code", "ag_frame", "ag_code", "f_back", "f_globals",
    "f_locals", "f_builtins", "f_code", "f_trace", "tb_frame", "tb_next", "tb_lasti", "tb_lineno", "func_globals",
    "func_code", "func_closure", "mro", "with_traceback",
    # clock and randomness: helpers are pure, time comes in as an argument
    "now", "utcnow", "today", "time", "time_ns", "monotonic", "perf_counter", "process_time", "sleep", "random",
    "randint", "randrange", "choice", "choices", "shuffle", "uniform", "urandom", "getrandbits", "ctime",
    "localtime", "gmtime", "strftime_now"})
DENY_ATTR_PREFIXES = ("co_", "f_", "gi_", "cr_", "ag_", "tb_")
BAD_NODES = {
    ast.While: "a while loop (only for loops are allowed)",
    ast.FunctionDef: "a nested function definition",
    ast.AsyncFunctionDef: "an async function",
    ast.ClassDef: "a class definition",
    ast.Lambda: "a lambda (a nested function)",
    ast.With: "a with statement",
    ast.AsyncWith: "an async with statement",
    ast.AsyncFor: "an async for loop",
    ast.Await: "await",
    ast.Global: "a global statement",
    ast.Nonlocal: "a nonlocal statement",
    ast.Yield: "yield",
    ast.YieldFrom: "yield from",
}


# ----------------------------------------------------------------------------------------------- static check

def _import_problems(node: ast.AST) -> List[str]:
    if isinstance(node, ast.Import):
        bad = [a.name for a in node.names if a.name not in ALLOWED_MODULES]
        return [f"import of {bad}: only {list(ALLOWED_MODULES)} may be imported"] if bad else []
    if isinstance(node, ast.ImportFrom):
        if node.level or node.module not in ALLOWED_MODULES:
            return [f"import from {node.module!r}: only {list(ALLOWED_MODULES)} may be imported"]
        if any(a.name == "*" or a.name.startswith("_") for a in node.names):
            return ["import of '*' or of a private name"]
    return []


def _bound_names(fn: ast.FunctionDef) -> set:
    """Arguments, locals (any stored name), loop / comprehension / except names, import aliases."""
    out = {a.arg for a in fn.args.args}
    for n in ast.walk(fn):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            out.add(n.id)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            out.add(n.name)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            out.update((a.asname or a.name).split(".")[0] for a in n.names)
    return out


def _literal_value(e: ast.AST) -> Optional[int]:
    """Value of an expression made only of int literals and + - * // % (else None). Used for range() bounds."""
    if isinstance(e, ast.Constant):
        return e.value if type(e.value) is int else None
    if isinstance(e, ast.UnaryOp) and isinstance(e.op, (ast.USub, ast.UAdd)):
        v = _literal_value(e.operand)
        return None if v is None else (-v if isinstance(e.op, ast.USub) else v)
    if isinstance(e, ast.BinOp) and isinstance(e.op, (ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Mod)):
        a, b = _literal_value(e.left), _literal_value(e.right)
        if a is None or b is None:
            return None
        try:
            return {ast.Add: a + b, ast.Sub: a - b, ast.Mult: a * b}.get(type(e.op)) if not isinstance(
                e.op, (ast.FloorDiv, ast.Mod)) else (a // b if isinstance(e.op, ast.FloorDiv) else a % b)
        except ZeroDivisionError:
            return None
    return None


def check(name: Any, params: Any, python: Any) -> List[str]:
    """Static safety problems of one helper. [] when fine. Never raises."""
    if not isinstance(python, str) or not python.strip():
        return ["python must be a non-empty text"]
    if not isinstance(params, list) or not all(isinstance(p, str) for p in params):
        return ["params must be a list of names"]
    if len(python) > MAX_CHARS or python.count("\n") + 1 > MAX_LINES:
        return [f"source too long (limit {MAX_CHARS} chars, {MAX_LINES} lines)"]
    try:
        tree = ast.parse(python, mode="exec")
    except Exception as e:                                     # SyntaxError, ValueError (null byte), RecursionError
        return [f"source does not parse: {type(e).__name__}: {e}"]
    p: List[str] = []
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        return [f"source too big (more than {MAX_NODES} syntax nodes)"]
    fns = [s for s in tree.body if isinstance(s, ast.FunctionDef)]
    for s in tree.body:
        if isinstance(s, (ast.Import, ast.ImportFrom)):
            p += _import_problems(s)
        elif not isinstance(s, ast.FunctionDef):
            p.append(f"line {s.lineno}: only imports and one function definition may be at the top")
    if len(fns) != 1:
        return p + [f"the source must define exactly one function (found {len(fns)})"]
    fn = fns[0]
    if fn.name != name:
        p.append(f"the function is named {fn.name!r}, not {name!r}")
    if fn.decorator_list:
        p.append("decorators are not allowed")
    a = fn.args
    if a.posonlyargs or a.vararg or a.kwarg or a.kwonlyargs or a.defaults or a.kw_defaults:
        p.append("arguments must be plain names: no defaults, *args, **kwargs, keyword-only or positional-only")
    if [x.arg for x in a.args] != list(params):
        p.append(f"the function's arguments {[x.arg for x in a.args]} must equal params {list(params)}")
    top = {(a.asname or a.name).split(".")[0] for s in tree.body if isinstance(s, (ast.Import, ast.ImportFrom))
           for a in s.names}
    known = _bound_names(fn) | set(SAFE_BUILTINS) | top
    for n in ast.walk(fn):
        if n is fn:
            continue
        what = next((w for t, w in BAD_NODES.items() if isinstance(n, t)), None)
        if what:
            p.append(f"line {getattr(n, 'lineno', '?')}: {what} is not allowed")
            continue
        p += [f"line {n.lineno}: {x}" for x in _import_problems(n)]
        if isinstance(n, ast.Name):
            if n.id in DENY_NAMES or (n.id.startswith("__") and n.id.endswith("__")):
                p.append(f"line {n.lineno}: name {n.id!r} is not allowed")
            elif n.id.startswith("_"):
                p.append(f"line {n.lineno}: names starting with '_' are not allowed ({n.id!r})")
            elif n.id == name:
                p.append(f"line {n.lineno}: the helper may not call itself")
            elif isinstance(n.ctx, ast.Load) and n.id not in known:
                p.append(f"line {n.lineno}: unknown name {n.id!r} (not an argument, local, import or allowed builtin)")
        elif isinstance(n, ast.Attribute):
            if n.attr.startswith("_"):
                p.append(f"line {n.lineno}: attribute {n.attr!r} is not allowed (no '_' or '__x__' attributes)")
            elif n.attr in DENY_ATTRS or n.attr.startswith(DENY_ATTR_PREFIXES):
                p.append(f"line {n.lineno}: attribute {n.attr!r} is not allowed")
        elif isinstance(n, ast.Constant):
            if type(n.value) is int and abs(n.value) > MAX_LITERAL:
                p.append(f"line {n.lineno}: int literal above {MAX_LITERAL} is not allowed")
        elif isinstance(n, (ast.BinOp, ast.AugAssign)) and isinstance(n.op, ast.Pow):
            p.append(f"line {n.lineno}: the power operator ** is not allowed")
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "range":
            p += [f"line {n.lineno}: range() bound above {MAX_LITERAL}" for a_ in n.args if _literal_value(a_) is not None
                  and abs(_literal_value(a_)) > MAX_LITERAL]
        elif isinstance(n, ast.arg):
            if n.arg.startswith("_"):
                p.append(f"line {n.lineno}: argument names may not start with '_'")
            if n.annotation is not None:
                p.append(f"line {n.lineno}: annotations are not allowed")
    if fn.returns is not None:
        p.append(f"line {fn.lineno}: annotations are not allowed")
    p += [f"line {n.lineno}: annotations are not allowed" for n in ast.walk(fn) if isinstance(n, ast.AnnAssign)]
    return p


# ----------------------------------------------------------------------------------------------- loading

class HelperError(ValueError):
    """A helper item fails the static check or cannot be loaded."""


def _guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
    if level or name not in ALLOWED_MODULES:
        raise ImportError(f"import of {name!r} is not allowed in a helper")
    return importlib.import_module(name)


def _namespace() -> dict:
    b = {k: getattr(builtins, k) for k in SAFE_BUILTINS if k not in ("True", "False", "None")}
    b["__import__"] = _guarded_import
    return {"__builtins__": b, "__name__": "o_helper"}


def compile_helper(name: str, params: List[str], python: str) -> Callable:
    """The plain Python function of one helper (static check first; HelperError on a problem)."""
    p = check(name, params, python)
    if p:
        raise HelperError(f"helper {name!r}: " + "; ".join(p))
    ns = _namespace()
    try:
        exec(compile(python, f"<helper {name}>", "exec"), ns)    # noqa: S102 - checked source, restricted builtins
        fn = ns[name]
    except BaseException as e:                                   # ImportError, NameError, any error at load time
        if isinstance(e, (KeyboardInterrupt, SystemExit)):
            raise
        raise HelperError(f"helper {name!r}: cannot be loaded: {type(e).__name__}: {e}") from None
    return fn


def load_problems(name: Any, params: Any, python: Any) -> List[str]:
    """Static check, then a trial load (runs the top level once, in the restricted namespace). Never raises."""
    p = check(name, params, python)
    if p:
        return p
    try:
        compile_helper(name, list(params), python)
    except HelperError as e:
        return [str(e)]
    except Exception as e:
        return [f"cannot be loaded: {type(e).__name__}: {e}"]
    return []


_PLAIN_SCALARS = (int, float, str, bool, type(None))


def _plain(v: Any, depth: int = 0) -> Any:
    """v itself when it is plain data (scalars; list, tuple, dict of plain data), else TypeError."""
    if isinstance(v, _PLAIN_SCALARS):
        return v
    if depth > 20:
        raise TypeError("result nested too deep")
    if type(v) in (list, tuple):
        for x in v:
            _plain(x, depth + 1)
        return v
    if type(v) is dict:
        for k, x in v.items():
            if not isinstance(k, _PLAIN_SCALARS):
                raise TypeError(f"dict key of type {type(k).__name__}")
            _plain(x, depth + 1)
        return v
    raise TypeError(f"result of type {type(v).__name__} is not plain data")


def _materialize(v: Any) -> Any:
    """Lazy results (iterators, generators, range) become lists now, so their errors happen inside wrap's catch."""
    if isinstance(v, (collections.abc.Iterator, range)):
        v = list(v)
    return _plain(v)


def wrap(name: str, fn: Callable) -> Callable:
    """fact_eval calls helpers as func(ctx, *args). Drop ctx, copy the arguments, any exception -> TypeError."""
    def call(ctx: Any, *args: Any) -> Any:
        try:
            return _materialize(fn(*copy.deepcopy(args)))
        except Exception as e:                                   # every error goes down the type_error path
            raise TypeError(f"helper {name}: {type(e).__name__}: {e}") from None
    call.__name__ = name
    return call


def helper_items(o: Any) -> List[Any]:
    return [i for i in o.items if i.kind == "helper"]


def static_registry(items: Iterable[Any]) -> Dict[str, FE.Helper]:
    """name -> Helper with a stand-in function: enough for the expression validator (arity), no code is run."""
    def never(*a: Any, **k: Any) -> Any:
        raise TypeError("static stand-in: helpers are run only through helpers.bound()")
    out = {}
    for i in items:
        n = len(i.params) if isinstance(i.params, list) else 0
        out[i.name] = FE.Helper(i.name, never, n, n, (), HELPER_SOURCE, i.docstring or "")
    return out


def scope_for(o: Any) -> FE.HelperScope:
    """O's helpers, compiled once per O object (rebuilt when the helper items change). HelperError on a bad helper."""
    sig = tuple((i.name, tuple(i.params or ()), i.python) for i in helper_items(o))
    hit = getattr(o, "_helper_scope", None)
    if hit is not None and hit[0] == sig:
        return hit[1]
    hs = {}
    for i in helper_items(o):
        fn = compile_helper(i.name, list(i.params or []), i.python)
        hs[i.name] = FE.Helper(i.name, wrap(i.name, fn), len(i.params), len(i.params), (), HELPER_SOURCE,
                               i.docstring or "")
    scope = FE.HelperScope(hs)
    o._helper_scope = (sig, scope)                              # cached on the O object
    return scope


@contextlib.contextmanager
def bound(o_or_scope: Any):
    """with bound(o): v4 fact expressions may call O's helpers, in this context only (P9: per check, per thread)."""
    scope = o_or_scope if isinstance(o_or_scope, FE.HelperScope) else scope_for(o_or_scope)
    with FE.scoped(scope):
        yield scope
