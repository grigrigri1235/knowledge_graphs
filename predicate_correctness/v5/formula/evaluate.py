"""formula.evaluate: evaluator with blocking-value rules. Contract: formula B-table 2."""
from __future__ import annotations

import ast
import math
import re

from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Mapping, Protocol

from v5.formula.check import FUNCTIONS, Scope, check_expr, parse_expr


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


class _Block(Exception):
    def __init__(self, kind: str, detail: str) -> None:
        super().__init__(detail)
        self.kind = kind
        self.detail = detail


_HELPER_KINDS = {
    "none_arg": "helper_none_arg", "raised": "type_error", "unknown": "type_error",
    "arg_count": "type_error", "not_runnable": "type_error",
    "non_plain": "non_plain_result", "non_finite": "non_finite",
}
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}\Z")
_DATETIME_RE = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\Z")


def _is_num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _finite(v: object, what: str) -> None:
    if isinstance(v, float) and not math.isfinite(v):
        raise _Block("non_finite", f"{what} is not finite")


def _deep_finite(v: object, what: str) -> None:
    """[T21][T39][B42] a NaN or inf anywhere inside a list, tuple or dict blocks."""
    stack = [v]
    seen: set[int] = set()
    while stack:
        x = stack.pop()
        if isinstance(x, float):
            _finite(x, what)
        elif isinstance(x, (list, tuple, dict)):
            if id(x) in seen:
                continue
            seen.add(id(x))
            if isinstance(x, dict):
                stack.extend(x.keys())
                stack.extend(x.values())
            else:
                stack.extend(x)


def _safe_repr(v: object) -> str:
    """[F2-5] repr for a detail text; never raises (a huge int has no repr)."""
    try:
        return repr(v)
    except Exception:  # noqa: BLE001
        return f"of type {type(v).__name__}"


def _need_bool(v: object, what: str) -> bool:
    if type(v) is not bool:
        raise _Block("not_bool", f"{what} is {type(v).__name__}, not True/False")
    return v


def _date(v: object) -> "datetime | None":
    if not isinstance(v, str):
        return None
    try:
        if _DATE_RE.match(v):
            return datetime.strptime(v, "%Y-%m-%d")
        if _DATETIME_RE.match(v):
            return datetime.strptime(v, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None
    return None


def _hours_time(v: object) -> "datetime | None":
    if not isinstance(v, str):
        return None
    try:
        if _DATE_RE.match(v):
            return datetime.strptime(v, "%Y-%m-%d")
        if _DATETIME_RE.match(v):
            return datetime.strptime(v, "%Y-%m-%d %H:%M:%S")
        if re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$", v):
            return datetime.strptime(v, "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None
    return None


def _has_none(v: object) -> bool:
    if v is None:
        return True
    if isinstance(v, (list, tuple)):
        return any(_has_none(x) for x in v)
    return False


def _plain(v: object) -> None:
    if v is None or isinstance(v, (bool, str)):
        return
    if _is_num(v):
        _finite(v, "helper result")
        return
    if isinstance(v, list):
        for x in v:
            _plain(x)
        return
    if isinstance(v, dict):
        for k, x in v.items():
            if not isinstance(k, str):
                raise _Block("non_plain_result", "helper result has a non-text dict key")
            _plain(x)
        return
    raise _Block("non_plain_result", f"helper result holds a {type(v).__name__}")


def _seq(v: object, fname: str) -> list:
    if isinstance(v, (list, tuple)):
        return list(v)
    raise _Block("bad_argument", f"{fname} needs a list, got {type(v).__name__}")


def _nums(xs: list, fname: str) -> list:
    for x in xs:
        if not _is_num(x):
            raise _Block("bad_argument", f"{fname} needs numbers, got {type(x).__name__}")
    for x in xs:
        _finite(x, f"{fname} argument")
    return xs


class _Run:
    def __init__(self, env: Env) -> None:
        self.env = env

    # ------------------------------------------------------------ reads
    def read(self, fn: Callable, *a, **kw):
        try:
            return fn(*a, **kw)
        except ReadUnknown as e:
            raise _Block("read_unknown", f"reader cannot answer: {e}") from None

    def ev(self, node: ast.AST, loc: dict) -> object:
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return self.name(node.id, loc)
        if isinstance(node, ast.List):
            return [self.ev(e, loc) for e in node.elts]
        if isinstance(node, ast.Tuple):
            return tuple(self.ev(e, loc) for e in node.elts)
        if isinstance(node, ast.Subscript):
            return self.subscript(self.ev(node.value, loc), self.ev(node.slice, loc))
        if isinstance(node, ast.Call):
            return self.call(node, loc)
        if isinstance(node, ast.Compare):
            return self.compare(node, loc)
        if isinstance(node, ast.BoolOp):
            is_and = isinstance(node.op, ast.And)
            for part in node.values:
                v = _need_bool(self.ev(part, loc), "an and/or part")
                if is_and and not v:
                    return False
                if not is_and and v:
                    return True
            return is_and
        if isinstance(node, ast.UnaryOp):
            v = self.ev(node.operand, loc)
            if isinstance(node.op, ast.Not):
                return not _need_bool(v, "the operand of not")
            if isinstance(node.op, ast.USub):
                if not _is_num(v):
                    raise _Block("bad_operand", f"unary minus on {type(v).__name__}")
                _finite(v, "operand")
                return -v
            raise _Block("unsupported", type(node.op).__name__)
        if isinstance(node, ast.BinOp):
            return self.binop(node.op, self.ev(node.left, loc), self.ev(node.right, loc))
        if isinstance(node, (ast.ListComp, ast.GeneratorExp)):
            return self.comp(node, loc)
        raise _Block("unsupported", type(node).__name__)

    def name(self, ident: str, loc: dict) -> object:
        if ident in loc:
            return loc[ident]
        if ident == "args":
            return self.env.args
        if ident == "today":
            return self.env.today
        if ident in self.env.names:
            return self.env.names[ident]
        raise _Block("unbound_name", f"no value for {ident}")

    def subscript(self, obj: object, key: object) -> object:
        if obj is None:
            raise _Block("missing_record", "subscript of a missing record")
        if isinstance(obj, dict):
            try:
                if key in obj:
                    return obj[key]
            except TypeError:
                raise _Block("bad_index", f"bad key type {type(key).__name__}") from None
            raise _Block("missing_field", f"missing field {_safe_repr(key)}")
        if isinstance(obj, (list, tuple, str)):
            if type(key) is not int:
                raise _Block("bad_index", f"index of type {type(key).__name__}")
            if not -len(obj) <= key < len(obj):
                raise _Block("bad_index", "index out of range")
            return obj[key]
        raise _Block("bad_operand", f"subscript of {type(obj).__name__}")

    # ------------------------------------------------------------ compare
    def compare(self, node: ast.Compare, loc: dict) -> bool:
        left = self.ev(node.left, loc)
        for op, cnode in zip(node.ops, node.comparators):
            right = self.ev(cnode, loc)
            if not self.cmp(op, left, right):
                return False
            left = right
        return True

    def cmp(self, op: ast.cmpop, a: object, b: object) -> bool:
        if isinstance(op, (ast.In, ast.NotIn)):
            _deep_finite(a, "compare operand")
            _deep_finite(b, "compare operand")
            r = self.contains(b, a)
            return r if isinstance(op, ast.In) else not r
        _deep_finite(a, "compare operand")
        _deep_finite(b, "compare operand")
        if isinstance(op, ast.Eq):
            return self.eq(a, b)
        if isinstance(op, ast.NotEq):
            return not self.eq(a, b)
        if isinstance(op, (ast.Is, ast.IsNot)):
            singles = (None, True, False)
            if not any(a is s for s in singles) and not any(b is s for s in singles):
                raise _Block("bad_operand", "'is' needs None, True or False on one side")
            r = a is b
            return r if isinstance(op, ast.Is) else not r
        if a is None or b is None:
            raise _Block("none_compare", "order compare with None")
        ok = ((_is_num(a) and _is_num(b)) or (isinstance(a, str) and isinstance(b, str))
              or (isinstance(a, datetime) and isinstance(b, datetime)))
        if not ok:
            raise _Block("bad_operand", f"order compare of {type(a).__name__} and {type(b).__name__}")
        try:
            if isinstance(op, ast.Lt):
                return a < b
            if isinstance(op, ast.LtE):
                return a <= b
            if isinstance(op, ast.Gt):
                return a > b
            if isinstance(op, ast.GtE):
                return a >= b
        except TypeError as e:
            raise _Block("bad_operand", str(e)) from None
        raise _Block("unsupported", type(op).__name__)

    @staticmethod
    def eq(a: object, b: object) -> bool:
        try:
            r = a == b
        except Exception as e:  # noqa: BLE001
            raise _Block("bad_operand", f"equality failed: {type(e).__name__}") from None
        if type(r) is not bool:
            raise _Block("bad_operand", "equality gave no bool")
        return r

    @staticmethod
    def contains(container: object, item: object) -> bool:
        if container is None:
            raise _Block("none_in", "'in' on None")
        if isinstance(container, (list, tuple)):
            for x in container:
                if x is item or _Run.eq(x, item):
                    return True
            return False
        if isinstance(container, dict):
            try:
                return item in container
            except TypeError:
                raise _Block("bad_operand", f"unhashable {type(item).__name__} in dict") from None
        if isinstance(container, str):
            if not isinstance(item, str):
                raise _Block("bad_operand", f"{type(item).__name__} in text")
            return item in container
        raise _Block("bad_operand", f"'in' on {type(container).__name__}")

    # ------------------------------------------------------------ arithmetic
    @staticmethod
    def binop(op: ast.operator, a: object, b: object) -> object:
        if not (_is_num(a) and _is_num(b)):
            raise _Block("bad_operand", f"arithmetic on {type(a).__name__} and {type(b).__name__}")
        _finite(a, "operand")
        _finite(b, "operand")
        try:
            if isinstance(op, ast.Add):
                r = a + b
            elif isinstance(op, ast.Sub):
                r = a - b
            elif isinstance(op, ast.Mult):
                r = a * b
            elif isinstance(op, ast.Div):
                r = a / b
            elif isinstance(op, ast.Mod):
                r = a % b
            elif isinstance(op, ast.FloorDiv):
                r = a // b
            elif isinstance(op, ast.Pow):
                r = a ** b
            else:
                raise _Block("unsupported", type(op).__name__)
        except ZeroDivisionError:
            raise _Block("zero_division", "division by zero") from None
        except OverflowError:
            raise _Block("overflow", "number too large") from None
        if isinstance(r, complex):
            raise _Block("complex_result", "result is a complex number")
        _finite(r, "result")
        return r

    # ------------------------------------------------------------ comprehension
    def comp(self, node: ast.ListComp | ast.GeneratorExp, loc: dict) -> list:
        out: list = []

        def go(i: int, scope: dict) -> None:
            if i == len(node.generators):
                out.append(self.ev(node.elt, scope))
                return
            g = node.generators[i]
            it = self.ev(g.iter, scope)
            if not isinstance(it, (list, tuple)):
                raise _Block("bad_operand", f"loop over {type(it).__name__}")
            for x in it:
                inner = dict(scope)
                inner[g.target.id] = x
                if all(_need_bool(self.ev(c, inner), "a comprehension if") for c in g.ifs):
                    go(i + 1, inner)

        go(0, loc)
        return out

    # ------------------------------------------------------------ calls
    def call(self, node: ast.Call, loc: dict) -> object:
        f = node.func
        if isinstance(f, ast.Attribute):
            if f.attr != "get":
                raise _Block("unsupported", f"method {f.attr}")
            obj = self.ev(f.value, loc)
            a = [self.ev(x, loc) for x in node.args]
            if obj is None:
                raise _Block("missing_record", ".get on a missing record")
            if not isinstance(obj, dict):
                raise _Block("bad_operand", f".get on {type(obj).__name__}")
            if a:
                _deep_finite(a[0], ".get key")  # [T39]
            try:
                return obj.get(*a)
            except TypeError:
                raise _Block("bad_argument", "bad key for .get") from None
        fname = f.id
        if fname in self.env.scope.helpers and fname not in FUNCTIONS:
            return self.helper(fname, [self.ev(x, loc) for x in node.args])
        a = [self.ev(x, loc) for x in node.args]
        kw = {k.arg: self.ev(k.value, loc) for k in node.keywords}
        r = self.env.reader
        if fname in ("db", "shown") and len(a) == 2:
            _deep_finite(a[1], f"{fname} id")  # [T39]
        if fname == "db":
            return self.read(r.db, a[0], a[1])
        if fname == "db_all":
            return self.read(r.db_all, a[0])
        if fname == "shown":
            return self.read(r.shown, a[0], a[1])
        if fname == "shown_all":
            return self.read(r.shown_all, a[0])
        if fname == "events":
            tool = a[0] if a else kw.get("tool")
            return self.read(r.events, tool=tool, ok=kw.get("ok"))
        if fname == "date":
            _deep_finite(a[0], "date argument")  # [T39]
            return _date(a[0])
        if fname == "hours_since":
            if self.env.today is None:
                raise _Block("bad_operand", "hours_since needs today")
            t = _hours_time(a[0])
            if t is None:
                raise _Block("bad_operand", "hours_since needs text YYYY-MM-DD[ T]HH:MM:SS")
            return (self.env.today - t).total_seconds() / 3600.0
        if fname == "exists":
            _deep_finite(a[0], "exists argument")
            return a[0] is not None
        if fname == "len":
            if not isinstance(a[0], (list, tuple, str)):
                raise _Block("bad_argument", f"len of {type(a[0]).__name__}")
            return len(a[0])
        if fname == "sum":
            xs = _seq(a[0], "sum")
            for x in xs:
                if not isinstance(x, (int, float)):
                    raise _Block("bad_argument", f"sum of {type(x).__name__}")
                _finite(x, "sum element")
            total = sum(xs)  # [T44][T47] Python's sum (compensated float adding); bools count 1/0
            _finite(total, "sum")
            return total
        if fname in ("any", "all"):
            xs = _seq(a[0], fname)
            vals = [_need_bool(x, f"an element of {fname}") for x in xs]
            return any(vals) if fname == "any" else all(vals)
        if fname in ("min", "max"):
            xs = _seq(a[0], fname) if len(a) == 1 else list(a)
            _nums(xs, fname)
            if not xs:
                raise _Block("empty_sequence", f"{fname} of an empty list")
            return min(xs) if fname == "min" else max(xs)
        if fname == "abs":
            _nums([a[0]], "abs")
            return abs(a[0])
        if fname == "round":
            _nums([a[0]], "round")
            if len(a) == 2:
                if type(a[1]) is not int:
                    raise _Block("bad_argument", f"round digits of type {type(a[1]).__name__}")
                try:
                    res = round(a[0], a[1])
                except OverflowError:
                    raise _Block("overflow", "round overflow") from None
            else:
                res = round(a[0])
            _finite(res, "round result")
            return res
        raise _Block("unsupported", f"function {fname}")

    def helper(self, fname: str, a: list) -> object:
        if any(_has_none(x) for x in a):
            raise _Block("helper_none_arg", f"None passed to helper {fname}")
        for x in a:
            _deep_finite(x, "helper argument")  # [T39] a NaN or inf into a helper blocks; helper not run
        fn = self.env.helpers.get(fname) if self.env.helpers is not None else None
        if fn is None:
            raise _Block("type_error", f"helper {fname} is not available")
        try:
            res = fn(*a)
        except ReadUnknown as e:
            raise _Block("read_unknown", f"reader cannot answer: {e}") from None
        except BaseException as e:  # noqa: BLE001 - any helper error blocks [F4.121]
            if isinstance(e, (KeyboardInterrupt, SystemExit)):
                raise
            hk = getattr(e, "kind", None)
            kind = _HELPER_KINDS.get(hk, "type_error") if _is_helper_error(e) else "type_error"
            raise _Block(kind, f"helper {fname} failed: {type(e).__name__}") from None
        _plain(res)
        return res


def _is_helper_error(e: BaseException) -> bool:
    try:
        from v5.helpers import HelperError
    except Exception:  # noqa: BLE001
        return False
    return isinstance(e, HelperError)


def evaluate(expr: str, env: Env, *, allow_value: bool = False) -> EvalResult:
    """Check, then run. Never raises. Any fault gives blocked=True. No FormulaFault exists; fact_eval turns blocked=True into its own Fault(kind, ...). [S17]"""
    try:
        problems = check_expr(expr, env.scope)
        if problems:
            text = "; ".join(f"{p.kind}: {p.detail}" for p in problems)
            return EvalResult(None, True, "refused", text)
        tree = parse_expr(expr)
        v = _Run(env).ev(tree.body, {})
        if allow_value and v is not None and type(v) in (int, float, str):
            return EvalResult(v, False, None, "")
        if type(v) is not bool:
            return EvalResult(None, True, "not_bool", f"final value is {type(v).__name__}, not True/False")
        return EvalResult(v, False, None, "")
    except _Block as b:
        return EvalResult(None, True, b.kind, b.detail)
    except ReadUnknown as e:
        return EvalResult(None, True, "read_unknown", f"reader cannot answer: {e}")
    except ZeroDivisionError:
        return EvalResult(None, True, "zero_division", "division by zero")
    except OverflowError:
        return EvalResult(None, True, "overflow", "number too large")
    except RecursionError:
        return EvalResult(None, True, "internal", "recursion limit")
    except MemoryError:
        return EvalResult(None, True, "internal", "out of memory")
    except Exception as e:  # noqa: BLE001
        return EvalResult(None, True, "internal", f"{type(e).__name__}: {e}")
