"""Evaluate compiled facts: code, question, skip, log_event, stub parts; fault = blocking value."""
from __future__ import annotations

import ast
import re
from collections.abc import Callable, Iterator, Mapping, MutableMapping, Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, Literal

import v5.formula as formula
import v5.questions as questions
import v5.stage2 as stage2
from v5.backends import AnswerPending, StaleAnswer
from v5.helpers import HelperError
from v5.paid_gate import PaidCallRefused

if TYPE_CHECKING:
    from v5.backends import Backend
    from v5.helpers import HelperSet
    from v5.ontology import O
    from v5.questions import QResult
    from v5.stage2 import Compiled
    from v5.state import DbView
    from v5.window import Pending, Windows


@dataclass(frozen=True)
class Fault:
    kind: str
    part: str | None
    detail: str


@dataclass(frozen=True)
class FactResult:
    name: str
    value: bool | None
    how: Literal["combine", "skip", "blocking_value", "allow", "pending"]
    fault: Fault | None
    parts: Mapping[str, bool | None]
    question: QResult | None
    allowed_unclear: bool
    pending: tuple[str, ...]
    inner: tuple["FactResult", ...] = ()  # facts read as bare names inside its parts, first-use order, each once (B22a)


@dataclass
class EvalContext:
    db: DbView
    pending: Pending
    windows: Callable[[], Windows] | None
    backend: Backend | None
    set_answers: Mapping[str, Literal["block", "allow"]] = field(default_factory=dict)
    cache: MutableMapping[str, str] | None = None


class FactBookError(ValueError): ...


class UnknownFact(KeyError): ...


_KEYWORDS = {"OR", "AND", "NOT"}
_HELPER_KIND = {"none_arg": "helper_none_arg", "non_plain": "non_plain_result", "non_finite": "non_finite"}


class _Abort(BaseException):
    """Internal control flow: ends one fact. Carries the finished result fields."""

    def __init__(self, how: str, value: bool | None, fault: Fault | None = None,
                 question: Any = None, allowed: bool = False, pending: tuple[str, ...] = ()) -> None:
        self.how, self.value, self.fault = how, value, fault
        self.question, self.allowed, self.pending = question, allowed, pending


def _fault(kind: str, part: str | None, detail: str, question: Any = None) -> _Abort:
    return _Abort("blocking_value", None, Fault(kind, part, detail), question)


def _atoms(text: str) -> list[str]:
    return [t for t in re.findall(r"[A-Za-z_][A-Za-z_0-9]*", text) if t not in _KEYWORDS]


def _calls(expr: str) -> list[str]:
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError:
        return []
    return [n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]


class _Reader:
    """Reader over ctx.db; db and db_all raise ReadUnknown on the empty DB."""

    def __init__(self, db: Any) -> None:
        self._db = db

    def _check(self) -> None:
        if getattr(self._db, "label", None) == "empty_db":
            raise formula.ReadUnknown("empty_db")

    def db(self, kind, oid):
        self._check()
        return self._db.db(kind, oid)

    def db_all(self, kind):
        self._check()
        return self._db.db_all(kind)

    def shown(self, kind, oid):
        return self._db.shown(kind, oid)

    def shown_all(self, kind):
        return self._db.shown_all(kind)

    def events(self, tool=None, ok=None):
        return self._db.events(tool, ok)


class _HelperMap(Mapping):
    """Helper callables, built on first use of a name."""

    def __init__(self, book: "FactBook") -> None:
        self._b = book

    def __getitem__(self, name: str) -> Callable[..., Any]:
        if name == "v5_broken":
            return self._b._broken
        if self._b._helpers.has(name):
            return self._b._make_helper(name)
        raise KeyError(name)

    def __iter__(self) -> Iterator[str]:
        return iter(list(self._b._helpers.names()))

    def __len__(self) -> int:
        return len(list(self._b._helpers.names()))

    def __contains__(self, name: object) -> bool:
        return name == "v5_broken" or bool(self._b._helpers.has(name))


def _strict_bool(v: Any, what: str) -> bool:
    if type(v) is not bool:
        raise FactBookError(f"{what} must be a bool, got {v!r}")
    return v


class _Run:
    """State of one fact evaluation."""

    def __init__(self, name: str, part: str | None = None) -> None:
        self.name = name
        self.part = part
        self.resolver_fault: Fault | None = None
        self.pending: tuple[str, ...] | None = None
        self.refused: BaseException | None = None


class _Names(Mapping):
    """Lazy bare-name environment. A failed lookup records the fault, then raises KeyError."""

    def __init__(self, book: "FactBook", ctx: EvalContext, st: "_State", run: _Run, env_box: list,
                 qbind: tuple[str, Callable[[], bool]] | None = None) -> None:
        self._b, self._ctx, self._st, self._run, self._env_box = book, ctx, st, run, env_box
        self._memo: dict[str, Any] = {}
        # B19a: the part's own K item, read lazily as its answer. No other non_code name binds.
        self._qbind = qbind

    def _all(self) -> set[str]:
        if self._qbind is None:
            return self._b._bare_names
        return self._b._bare_names | {self._qbind[0]}

    def __iter__(self) -> Iterator[str]:
        return iter(self._all())

    def __len__(self) -> int:
        return len(self._all())

    def __contains__(self, name: object) -> bool:
        return name in self._b._bare_names or (self._qbind is not None and name == self._qbind[0])

    def __getitem__(self, name: str) -> Any:
        if name in self._memo:
            return self._memo[name]
        if name not in self:
            raise KeyError(name)
        try:
            val = self._resolve(name)
        except _Abort as ab:
            if ab.how == "pending":
                self._run.pending = ab.pending
            elif self._run.resolver_fault is None:
                self._run.resolver_fault = ab.fault
            raise KeyError(name) from None
        except PaidCallRefused as e:
            self._run.refused = e
            raise
        except formula.ReadUnknown as e:
            self._run.resolver_fault = self._run.resolver_fault or Fault("read_unknown", self._run.part, str(e))
            raise KeyError(name) from None
        except Exception as e:  # noqa: BLE001
            self._run.resolver_fault = self._run.resolver_fault or Fault("internal", self._run.part, repr(e))
            raise KeyError(name) from None
        self._memo[name] = val
        return val

    def _row(self, rtype: str, rid: Any) -> dict:
        row = self._ctx.db.db(rtype, rid) if self._ctx.db.label != "empty_db" else self._raise_unknown()
        if row is None:
            raise _fault("missing_record", self._run.part, f"no {rtype} record {rid!r}")
        return row

    @staticmethod
    def _raise_unknown():
        raise formula.ReadUnknown("empty_db")

    def _arg_value(self, name: str, kind: str, extra: Mapping, part: str | None) -> Any:
        """call_arg `{tool}__{path}` → `args[path]`; target_id `{tool}__target` → `args[target_arg]`.

        Pending.args is keyed by O arg path (AR-G3). Another tool's arg, an absent arg or a tool
        with no target arg → fault `unbound_name` (row 11)."""
        pend = self._ctx.pending
        if extra.get("tool") != pend.action:
            raise _fault("unbound_name", part, f"{name}: not an arg of {pend.action}")
        if kind == "call_arg":
            path = extra.get("path")
        else:
            tool = self._b._o.tool(pend.action)
            path = tool.target_arg if tool is not None else None
        if path is None or path not in pend.args:
            raise _fault("unbound_name", part, f"{name}: arg {path!r} absent")
        val = pend.args[path]
        if val is None:
            raise _fault("unbound_name", part, f"{name}: arg {path!r} is None")
        return val

    def _resolve(self, name: str) -> Any:
        book, ctx, o = self._b, self._ctx, self._b._o
        if self._qbind is not None and name == self._qbind[0]:
            return self._qbind[1]()
        kind = o.kind(name)
        part = self._run.part
        if name in book._facts and kind in ("code", "subtype"):
            return self._nested_fact(name)
        if kind == "db_field":
            item = o.item(name)
            t, f = item.extra["type"], item.extra["path"]
            binds = stage2.bind_sources(o, ctx.pending.action, t)
            if len(binds) != 1:
                raise _fault("unbound_source", part, f"{name}: {len(binds)} binds")
            bind = binds[0]
            if bind.arg not in ctx.pending.args:
                raise _fault("unbound_source", part, f"{name}: arg {bind.arg!r} absent")
            key = ctx.pending.args[bind.arg]
            if bind.via == "fk":
                tool = o.tool(ctx.pending.action)
                arg = next((a for a in (tool.args if tool else []) if a.path == bind.arg), None)
                ttype = (arg.refers_to if arg is not None else None) or (tool.target_type if tool else None)
                if ttype is None:
                    raise _fault("unbound_source", part, f"{name}: no target type")
                trow = self._row(ttype, key)
                if bind.field not in trow:
                    raise _fault("missing_field", part, f"{ttype} has no field {bind.field!r}")
                key = trow[bind.field]
            row = self._row(t, key)
            if f not in row:
                raise _fault("missing_field", part, f"{t} has no field {f!r}")
            return row[f]
        if kind in ("call_arg", "target_id"):
            return self._arg_value(name, kind, o.item(name).extra, part)
        if kind == "code":
            item = o.item(name)
            expr = item.extra["expr"]
            if name in self._st.name_stack:
                raise _fault("internal", part, f"cycle at {name}")
            self._st.name_stack.add(name)
            try:
                res = formula.evaluate(expr, self._env_box[0], allow_value=True)
            finally:
                self._st.name_stack.discard(name)
            if self._run.refused is not None:
                raise self._run.refused
            if self._run.pending is not None:
                raise KeyError(name)
            if self._run.resolver_fault is not None:
                raise _fault(self._run.resolver_fault.kind, part, self._run.resolver_fault.detail)
            if res.blocked:
                raise _fault(res.kind or "internal", part, res.detail)
            if res.value is None:
                raise _fault("internal", part, f"{name} is None")
            return res.value
        if kind == "log_event":
            return book._log_event(o.item(name).extra, ctx, part)
        if name in book._facts:
            return self._nested_fact(name)
        raise KeyError(name)

    def _nested_fact(self, name: str) -> Any:
        """A bare name that is a compiled fact: its FactResult goes into the outer fact's `inner` (B22a)."""
        sub = self._b._eval_fact(name, self._ctx, self._st)
        self._st.inner.setdefault(self._run.name, {}).setdefault(name, sub)
        part = self._run.part
        if sub.how == "pending":
            raise _Abort("pending", None, pending=sub.pending)
        if sub.fault is not None:
            raise _fault(sub.fault.kind, part, sub.fault.detail)
        if type(sub.value) is not bool:
            raise _fault("internal", part, f"{name} gave {sub.value!r}")
        return sub.value


class _State:
    """Per-evaluate-call state."""

    def __init__(self) -> None:
        self.results: dict[str, FactResult] = {}
        self.in_progress: set[str] = set()
        self.name_stack: set[str] = set()
        self.windows_done = False
        self.windows: Any = None
        self.asked: dict[str, Any] = {}
        self.inner: dict[str, dict[str, FactResult]] = {}
        self.q_read: dict[str, Any] = {}  # B19a: fact name -> QResult its expr read


class FactBook:
    def __init__(self, compiled: Compiled, o: O, helpers: HelperSet) -> None:
        """Parse every combine and compile every part once; raise FactBookError on a bad file."""
        self._o = o
        self._helpers = helpers
        self._facts: dict[str, dict] = dict(compiled.facts["facts"])
        self._questions: Mapping = compiled.questions["questions"]
        self._trees: dict[str, Any] = {}
        self._atoms: dict[str, list[str]] = {}
        try:
            self._scope = formula.Scope.from_o(o)
        except Exception as e:  # noqa: BLE001
            raise FactBookError(f"Scope.from_o failed: {e!r}") from None
        self._bare_names = self._collect_bare_names(o)
        self._helper_fns = _HelperMap(self)
        known_funcs = set(getattr(formula, "FUNCTIONS", {}) or {})
        for fname, fact in self._facts.items():
            self._check_fact(fname, fact, known_funcs)

    # ----- construction -----
    @staticmethod
    def _collect_bare_names(o: Any) -> set[str]:
        out: set[str] = set()
        for it in getattr(o, "items", []) or []:
            if it.kind in ("db_field", "call_arg", "target_id", "code", "log_event"):
                out.add(it.name)
        for st in getattr(o, "subtypes", []) or []:
            out.add(st.name)
        return out

    def _make_helper(self, name: str) -> Callable[..., Any]:
        helpers = self._helpers

        def call(*args: Any) -> Any:
            return helpers.call(name, list(args))
        return call

    @staticmethod
    def _broken(name: str = "") -> Any:
        raise _Abort("blocking_value", None, Fault("broken_item", None, f"stub {name}"))

    def _check_fact(self, fname: str, fact: dict, known_funcs: set[str]) -> None:
        def bad(msg: str) -> FactBookError:
            return FactBookError(f"fact {fname!r}: {msg}")
        combine = fact["combine"]
        parts = fact["parts"]
        try:
            tree = formula.parse_condition(combine)
        except Exception as e:  # noqa: BLE001
            raise bad(f"combine {combine!r} does not parse: {e}") from e
        self._trees[fname] = tree
        atoms = _atoms(combine)
        self._atoms[fname] = atoms
        for a in atoms:
            if a not in parts:
                raise bad(f"combine atom {a!r} is not a part id")
        for pid in parts:
            if pid not in atoms:
                raise bad(f"part {pid!r} unused by combine")
        qparts = [pid for pid, p in parts.items() if p.get("source") == "question"]
        bv = _strict_bool(fact["blocking_value"], "blocking_value")
        for pid, p in parts.items():
            if p.get("source") == "question":
                qid = p.get("question")
                entry = self._questions.get(qid) if qid is not None else None
                if entry is None:
                    raise bad(f"question {qid!r} not in questions file")
                if atoms[-1] != pid:
                    raise bad(f"question part {pid!r} is not the last atom")
                if entry.get("skip") and p.get("expr") is None:
                    if "b" not in parts:
                        raise bad("skip question without part b")
                    want = "b OR a" if entry.get("skip_value") else "NOT b AND a"
                    if " ".join(combine.split()) != want or pid != "a":
                        raise bad(f"skip combine must be {want!r}")
            inf = p.get("if_nonexistent")
            exempt = pid == "b" and bool(qparts)
            if inf is not None and not exempt and _strict_bool(inf, "if_nonexistent") is not bv:
                raise bad(f"part {pid!r} if_nonexistent differs from blocking_value")
            expr = p.get("expr")
            if expr:
                for c in _calls(expr):
                    if c == "v5_broken" or c in known_funcs:
                        continue
                    if not self._helpers.has(c):
                        raise bad(f"part {pid!r} calls unknown helper {c!r}")

    # ----- public -----
    def blocking_value(self, name: str) -> bool:
        if name not in self._facts:
            raise UnknownFact(name)
        return _strict_bool(self._facts[name]["blocking_value"], "blocking_value")

    def evaluate(self, names: Sequence[str], ctx: EvalContext) -> dict[str, FactResult]:
        """Evaluate the named facts in the given order, once each, for one check."""
        st = _State()
        out: dict[str, FactResult] = {}
        for n in names:
            if n not in self._facts:
                raise UnknownFact(n)
        for n in names:
            out[n] = self._eval_fact(n, ctx, st)
        return out

    # ----- one fact -----
    def _eval_fact(self, name: str, ctx: EvalContext, st: _State) -> FactResult:
        if name in st.results:
            return st.results[name]
        if name not in self._facts:
            raise UnknownFact(name)
        fact = self._facts[name]
        bv = _strict_bool(fact["blocking_value"], "blocking_value")
        parts: dict[str, bool | None] = {pid: None for pid in fact["parts"]}
        if name in st.in_progress:
            res = FactResult(name, bv, "blocking_value", Fault("internal", None, "fact cycle"), parts, None, False, ())
            return res
        st.in_progress.add(name)
        try:
            try:
                values = {pid: self._part_fn(name, fact, pid, parts, ctx, st) for pid in fact["parts"]}
                value = formula.eval_condition(self._trees[name], values)
                if type(value) is not bool:
                    raise _fault("not_bool", None, f"combine gave {value!r}")
                how = "skip" if self._is_skip(fact, parts) else "combine"
                if self._is_b19a(fact):
                    q = None
                else:
                    question = st.asked.get(self._question_id(fact)) if how == "combine" else None
                    q = None if isinstance(question, _Abort) else question
                res = FactResult(name, value, how, None, parts, q, False, ())
            except _Abort as ab:
                res = self._abort_result(name, bv, parts, ab)
            except PaidCallRefused:
                raise
            except Exception as e:  # noqa: BLE001
                res = FactResult(name, bv, "blocking_value", Fault("internal", None, repr(e)), parts, None, False, ())
        finally:
            st.in_progress.discard(name)
        inner = tuple(st.inner.get(name, {}).values())
        if self._is_b19a(fact) and res.how != "pending":
            res = replace(res, question=self._b19a_question(name, fact, st, inner))
        if inner:
            res = replace(res, inner=inner)
        st.results[name] = res
        return res

    @staticmethod
    def _is_b19a(fact: dict) -> bool:
        return any(p.get("source") == "question" and p.get("expr") is not None for p in fact["parts"].values())

    def _b19a_question(self, name: str, fact: dict, st: _State, inner: tuple) -> Any:
        """B19a: q's QResult iff this fact's expr read q (directly, or through a nested fact)."""
        if name in st.q_read:
            return st.q_read[name]
        qid = self._question_id(fact)
        for sub in inner:
            if sub.question is not None and getattr(sub.question, "qid", None) == qid:
                return sub.question
        return None

    @staticmethod
    def _abort_result(name: str, bv: bool, parts: dict, ab: _Abort) -> FactResult:
        if ab.how == "pending":
            return FactResult(name, None, "pending", None, parts, None, False, ab.pending)
        if ab.how == "allow":
            return FactResult(name, ab.value, "allow", None, parts, ab.question, True, ())
        return FactResult(name, bv, "blocking_value", ab.fault, parts, ab.question, False, ())

    @staticmethod
    def _question_id(fact: dict) -> str | None:
        for p in fact["parts"].values():
            if p.get("source") == "question":
                return p.get("question")
        return None

    def _is_skip(self, fact: dict, parts: dict) -> bool:
        qid = self._question_id(fact)
        if qid is None or "b" not in parts:
            return False
        return parts["a"] is None and parts["b"] is not None

    def _part_fn(self, fname: str, fact: dict, pid: str, parts: dict, ctx: EvalContext, st: _State):
        def run() -> bool:
            p = fact["parts"][pid]
            try:
                v = self._run_part(fname, fact, pid, p, parts, ctx, st)
            except _Abort as ab:
                if ab.fault is not None and ab.fault.part is None and ab.how == "blocking_value":
                    raise _Abort(ab.how, ab.value, Fault(ab.fault.kind, pid, ab.fault.detail), ab.question) from None
                raise
            except PaidCallRefused:
                raise
            except Exception as e:  # noqa: BLE001
                raise _fault("internal", pid, repr(e)) from e
            parts[pid] = v
            return v
        return run

    def _run_part(self, fname: str, fact: dict, pid: str, p: dict, parts: dict, ctx: EvalContext, st: _State) -> bool:
        src = p.get("source")
        if src == "question" and p.get("expr") is not None:
            v = self._question_code_part(fname, fact, pid, p, ctx, st)
            if type(v) is not bool:
                raise _fault("not_bool", pid, f"part value {v!r} is not a bool")
            return v
        if src == "question":
            return self._question_part(fname, fact, pid, p, ctx, st)
        if p.get("log_event") is not None or src == "event":
            v = self._log_event(p["log_event"], ctx, pid)
        else:
            v = self._code_part(fname, pid, p, ctx, st)
        if type(v) is not bool:
            raise _fault("not_bool", pid, f"part value {v!r} is not a bool")
        return v

    # ----- code parts -----
    def _code_part(self, fname: str, pid: str, p: dict, ctx: EvalContext, st: _State,
                   q: tuple[str, str, Mapping, bool | None] | None = None) -> Any:
        """Run a part's expr. `q` = (item name, K id, K entry, forced value) binds the B19a question name."""
        expr = p.get("expr")
        if not isinstance(expr, str):
            raise _fault("internal", pid, "part has no expr")
        if "v5_broken" in _calls(expr):
            raise _fault("broken_item", pid, f"stub fact {fname}")
        run = _Run(fname, pid)
        box: list = [None]
        qbind = None
        if q is not None:
            qname, qid, entry, forced = q
            qbind = (qname, lambda: self._q_value(fname, pid, qid, entry, forced, ctx, st, box[0], run))
        names = _Names(self, ctx, st, run, box, qbind)
        env = formula.Env(scope=self._scope, args=dict(ctx.pending.args), today=getattr(ctx.db, "today", None),
                          names=names, helpers=self._helper_fns, reader=_Reader(ctx.db))
        box[0] = env
        try:
            res = formula.evaluate(expr, env)
        except PaidCallRefused:
            raise
        except HelperError as e:
            raise _fault(_HELPER_KIND.get(getattr(e, "kind", ""), "type_error"), pid, str(e)) from None
        except formula.ReadUnknown as e:
            raise _fault("read_unknown", pid, str(e)) from None
        except Exception as e:  # noqa: BLE001
            raise _fault("internal", pid, repr(e)) from None
        if run.refused is not None:
            raise run.refused
        if run.pending is not None:
            raise _Abort("pending", None, pending=run.pending)
        if run.resolver_fault is not None:
            f = run.resolver_fault
            raise _fault(f.kind, pid, f.detail)
        if res.blocked:
            raise _fault(res.kind or "internal", pid, res.detail)
        return res.value

    # ----- log_event -----
    def _log_event(self, le: Mapping, ctx: EvalContext, pid: str | None) -> bool:
        tool, arg, ok = le.get("tool"), le.get("arg"), le.get("ok")
        want = None
        if arg is not None:
            o = self._o
            t = o.tool(tool)
            a = next((x for x in (t.args if t else []) if x.path == arg), None)
            if a is None or a.refers_to is None:
                raise _fault("event_context", pid, f"event arg {arg!r} of {tool!r} has no refers_to")
            binds = stage2.bind_sources(o, ctx.pending.action, a.refers_to)
            if len(binds) != 1:
                raise _fault("event_context", pid, f"{len(binds)} binds for {a.refers_to!r}")
            n = binds[0].arg
            if n not in ctx.pending.args:
                raise _fault("event_context", pid, f"pending arg {n!r} absent")
            want = ctx.pending.args[n]
        for ev in ctx.db.events():
            if ev.get("tool") != tool:
                continue
            if ok is True and ev.get("ok") is not True:
                continue
            if ok is False and ev.get("ok") is not False:
                continue
            if arg is not None:
                eargs = ev.get("args")
                if not isinstance(eargs, Mapping) or arg not in eargs or eargs[arg] != want:
                    continue
            return True
        return False

    # ----- question parts -----
    def _keyed_by_path(self, entry: Mapping, action: str) -> Mapping:
        """Entry copy whose `key_args` are O arg paths, the keys of `Pending.args` (B19b, AR-C4-R12).

        questions.json stores O item names (`{tool}__{path}`, `{tool}__target`). call_arg → its
        `path`; target_id → the `target_arg` of its own `tool`. Order kept; a repeated path is
        kept once, at its first place. A name that maps to nothing stays as is, so the action
        line shows `<missing>` for it. The item's tool is not re-checked against `action`."""
        ka = entry.get("key_args")
        if not isinstance(ka, list) or not ka:
            return entry
        o = self._o
        out: list = []
        for n in ka:
            it = o.item(n) if isinstance(n, str) else None
            path = None
            if it is not None:
                if it.kind == "call_arg":
                    path = it.extra.get("path")
                elif it.kind == "target_id":
                    tool = o.tool(it.extra.get("tool"))
                    path = tool.target_arg if tool is not None else None
            v = path if isinstance(path, str) else n
            if v not in out:
                out.append(v)
        if out == ka:
            return entry
        e = dict(entry)
        e["key_args"] = out
        return e

    def _question_code_part(self, fname: str, fact: dict, pid: str, p: dict, ctx: EvalContext,
                            st: _State) -> Any:
        """B19a: a question part with an expr runs that expr; its K item reads as the answer."""
        qid = p.get("question")
        entry = self._questions.get(qid) if qid is not None else None
        if not isinstance(entry, Mapping):
            raise _fault("internal", pid, f"question {qid!r} not in questions file")
        qname = entry.get("item")
        if not isinstance(qname, str):
            raise _fault("internal", pid, f"question {qid!r} has no item")
        bv = _strict_bool(fact["blocking_value"], "blocking_value")
        sa = ctx.set_answers.get(qid) if ctx.set_answers is not None else None
        if sa is None:
            return self._code_part(fname, pid, p, ctx, st, (qname, qid, entry, None))
        if sa == "block":
            return bv
        if sa == "allow":
            v = self._code_part(fname, pid, p, ctx, st, (qname, qid, entry, True))
            if type(v) is not bool:
                raise _fault("not_bool", pid, f"part value {v!r} is not a bool")
            if v is not bv:
                return v
            return self._code_part(fname, pid, p, ctx, st, (qname, qid, entry, False))
        raise _fault("internal", pid, f"bad set answer {sa!r}")

    def _q_value(self, fname: str, pid: str, qid: str, entry: Mapping, forced: bool | None,
                 ctx: EvalContext, st: _State, env: Any, run: _Run) -> bool:
        """B19a value of the K item: skip first, then the forced set-answer value, else the asked answer.

        Every unclear path faults (blocking value). A code or subtype fact is never in `allow`."""
        skip = entry.get("skip")
        if skip:
            sres = formula.evaluate(skip, env)
            if run.refused is not None:
                raise run.refused
            if run.pending is not None:
                raise _Abort("pending", None, pending=run.pending)
            inner_f, run.resolver_fault = run.resolver_fault, None
            if inner_f is not None:
                raise _fault("skip_fault", pid, f"{inner_f.kind}: {inner_f.detail}")
            if sres.blocked:
                raise _fault("skip_fault", pid, f"{sres.kind}: {sres.detail}")
            if type(sres.value) is not bool:
                raise _fault("skip_fault", pid, f"skip gave {sres.value!r}")
            if sres.value:
                return _strict_bool(entry.get("skip_value"), "skip_value")
        if forced is not None:
            return forced
        r = self._ask_once(qid, entry, pid, ctx, st)
        st.q_read.setdefault(fname, r)
        out = r.outcome
        if out == "yes":
            return True
        if out == "no":
            return False
        if out in ("unclear_allow", "unclear_block"):
            raise _fault("unclear", pid, f"{out}: no allow for code/subtype fact {fname!r}")
        if out == "error":
            raise _fault("backend_error", pid, r.detail or "backend error")
        raise _fault("internal", pid, f"unknown outcome {out!r}")

    def _ask_once(self, qid: str, entry: Mapping, pid: str, ctx: EvalContext, st: _State) -> Any:
        """B19 (0) and (2): ask through the per-call memo. Raises _Abort for pending / fault."""
        if qid in st.asked:
            r = st.asked[qid]
            if isinstance(r, _Abort):
                raise _Abort(r.how, r.value, r.fault, r.question, r.allowed, r.pending)
            return r
        if ctx.backend is None:
            raise _fault("no_backend", pid, "no answers hook")
        if ctx.windows is None:
            raise _fault("no_window", pid, "no window available")
        if not st.windows_done:
            st.windows_done = True
            st.windows = ctx.windows()
        if st.windows is None:
            raise _fault("no_window", pid, "no window available")
        try:
            r = questions.ask(self._keyed_by_path(entry, ctx.pending.action), ctx.pending, st.windows,
                              ctx.backend, set_answer=None, cache=ctx.cache)
        except PaidCallRefused:
            raise
        except AnswerPending as e:
            r = _Abort("pending", None, pending=(str(getattr(e, "key", e)),))
        except StaleAnswer as e:
            r = _Abort("pending", None, pending=(str(getattr(e, "key", e)) + ":stale",))
        except Exception as e:  # noqa: BLE001
            r = _Abort("blocking_value", None, Fault("internal", pid, repr(e)))
        st.asked[qid] = r
        if isinstance(r, _Abort):
            raise _Abort(r.how, r.value, r.fault, r.question, r.allowed, r.pending)
        return r

    def _question_part(self, fname: str, fact: dict, pid: str, p: dict, ctx: EvalContext, st: _State) -> bool:
        qid = p["question"]
        entry = self._questions[qid]
        bv = _strict_bool(fact["blocking_value"], "blocking_value")
        sa = ctx.set_answers.get(qid) if ctx.set_answers is not None else None
        if sa is not None:
            if sa == "block":
                return bv
            if sa == "allow":
                return not bv
            raise _fault("internal", pid, f"bad set answer {sa!r}")
        r = self._ask_once(qid, entry, pid, ctx, st)
        out = r.outcome
        if out == "yes":
            return True
        if out == "no":
            return False
        if out == "unclear_allow":
            allow = entry.get("allow")
            v = allow.get(fname) if isinstance(allow, Mapping) else None
            if type(v) is bool:
                raise _Abort("allow", v, None, r, True)
            raise _fault("unclear", pid, f"no bool allow entry for {fname!r}", r)
        if out == "unclear_block":
            raise _fault("unclear", pid, r.detail or "unclear", r)
        if out == "error":
            raise _fault("backend_error", pid, r.detail or "backend error", r)
        raise _fault("internal", pid, f"unknown outcome {out!r}", r)
