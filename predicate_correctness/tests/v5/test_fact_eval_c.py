"""fact_eval, slice C (FE-078..FE-114): bare names, log_event, stubs. Blind: contract + cases only."""
from __future__ import annotations

import ast
import copy
import re
import sys
import types

import pytest

import v5.fact_eval
import v5.formula
import v5.questions
import v5.stage2
from v5.fact_eval import EvalContext, FactBook, FactResult
from v5.formula import EvalResult, FormulaSyntaxError, ReadUnknown, Scope
from v5.helpers import HelperError
from v5.ontology import Arg, Field, Item, Subtype, Tool, Type
from v5.paid_gate import PaidCallRefused
from v5.questions import QResult
from v5.stage2 import Bind
from v5.window import Pending

import v5.formula.check  # noqa: F401  (submodules registered in sys.modules)
import v5.formula.condition  # noqa: F401
import v5.formula.evaluate  # noqa: F401


# ---------- fake o ----------
def _item(name, kind, **extra):
    return Item(name=name, kind=kind, provenance="t", sentences=[], derived_from=[], extra=extra)


class FakeO:
    def __init__(self):
        self.types = [
            Type("reservation", "id", [Field("status", "string"), Field("user_id", "string")], {"user_id": "user"}),
            Type("user", "id", [Field("tier", "string")], {}),
        ]
        self.subtypes = [Subtype("is_basic_economy", "reservation", {}, "t", [])]
        self.tools = [
            Tool("cancel", True, "write", [Arg("reservation_id", "string", refers_to="reservation")]),
            Tool("modify", True, "write", [Arg("reservation_id", "string", refers_to="reservation")]),
        ]
        self.items = [
            _item("reservation__status", "db_field", type="reservation", path="status"),
            _item("user__tier", "db_field", type="user", path="tier"),
            _item("refund_total", "code", expr="args['n'] * 2"),
            _item("cancel_done", "log_event", tool="cancel", arg=None, ok=True),
        ]

    def item(self, name):
        return next((i for i in self.items if i.name == name), None)

    def type(self, name):
        return next((t for t in self.types if t.name == name), None)

    def subtype(self, name):
        return next((s for s in self.subtypes if s.name == name), None)

    def tool(self, name):
        return next((t for t in self.tools if t.name == name), None)

    def tool_by_real(self, real):
        return self.tool(real)

    def actions(self):
        return list(self.tools)

    def kind(self, name):
        i = self.item(name)
        if i is not None:
            return i.kind
        if self.subtype(name) is not None:
            return "subtype"
        if self.type(name) is not None:
            return "type"
        return None


# ---------- fake helpers ----------
class FakeHelpers:
    def __init__(self, missing=()):
        self.missing = set(missing)
        self.calls = []

    def names(self):
        return []

    def has(self, name):
        return name not in self.missing

    def params(self, name):
        return ()

    def call(self, name, args):
        self.calls.append((name, args))
        raise HelperError("scripted", kind="raised")


# ---------- fake db ----------
class FakeDb:
    def __init__(self, rows=None, events=None, label="live", strict=True):
        self.rows = dict(rows or {})
        self._events = list(events or [])
        self.label = label
        self.today = None
        self.strict = strict
        self.reads = []

    def db(self, kind, oid):
        self.reads.append((kind, oid))
        if self.label == "empty_db" and self.strict:
            raise ReadUnknown("empty_db")
        return copy.deepcopy(self.rows.get((kind, oid)))

    def db_all(self, kind):
        if self.label == "empty_db" and self.strict:
            raise ReadUnknown("empty_db")
        return [copy.deepcopy(v) for (k, _), v in self.rows.items() if k == kind]

    def shown(self, kind, oid):
        return None

    def shown_all(self, kind):
        return []

    def events(self, tool=None, ok=None):
        out = []
        for e in self._events:
            if tool is not None and e["tool"] != tool:
                continue
            if ok is not None and e["ok"] is not ok:
                continue
            out.append(copy.deepcopy(e))
        return out


# ---------- fake condition parser ----------
def fake_parse_condition(text):
    toks = re.findall(r"\(|\)|\w+", text)
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        t = peek()
        pos[0] += 1
        return t

    def p_or():
        parts = [p_and()]
        while peek() == "OR":
            take()
            parts.append(p_and())
        return parts[0] if len(parts) == 1 else ("or", parts)

    def p_and():
        parts = [p_not()]
        while peek() == "AND":
            take()
            parts.append(p_not())
        return parts[0] if len(parts) == 1 else ("and", parts)

    def p_not():
        t = peek()
        if t == "NOT":
            take()
            return ("not", p_not())
        if t == "(":
            take()
            n = p_or()
            if take() != ")":
                raise FormulaSyntaxError("missing )")
            return n
        if t is None or t in ("AND", "OR", ")"):
            raise FormulaSyntaxError("bad condition")
        take()
        return ("atom", t)

    tree = p_or()
    if peek() is not None:
        raise FormulaSyntaxError("trailing")
    return tree


def fake_eval_condition(tree, values):
    def val(n):
        v = values[n]
        return v() if callable(v) else v

    kind = tree[0]
    if kind == "atom":
        return val(tree[1])
    if kind == "not":
        return not fake_eval_condition(tree[1], values)
    if kind == "and":
        for sub in tree[1]:
            if not fake_eval_condition(sub, values):
                return False
        return True
    for sub in tree[1]:
        if fake_eval_condition(sub, values):
            return True
    return False


def fake_names_used(expr, scope):
    found = {n.id for n in ast.walk(ast.parse(expr, mode="eval")) if isinstance(n, ast.Name)}
    return sorted(found & set(scope.names))


# ---------- harness ----------
FORMULA_KINDS = {"none_arg": "helper_none_arg", "non_plain": "non_plain_result", "non_finite": "non_finite"}


class Harness:
    def __init__(self, mp):
        self.mp = mp
        self.o = FakeO()
        self.scripts = {}
        self.eval_log = []
        self.binds = []
        self.bind_log = []
        self.ask_log = []
        self.helpers = FakeHelpers()
        self.raising_eval = None
        scope = Scope(
            types=frozenset(t.name for t in self.o.types),
            names=frozenset([i.name for i in self.o.items] + [s.name for s in self.o.subtypes]),
            helpers={},
            actions=frozenset(t.name for t in self.o.tools),
        )
        mp.setattr(Scope, "from_o", classmethod(lambda cls, o: scope))
        self._patch("evaluate", self._evaluate, ["v5.formula", "v5.formula.evaluate"])
        self._patch("parse_condition", fake_parse_condition, ["v5.formula", "v5.formula.condition"])
        self._patch("eval_condition", fake_eval_condition, ["v5.formula", "v5.formula.condition"])
        self._patch("names_used", fake_names_used, ["v5.formula", "v5.formula.check"])
        self._patch("ask", self._ask, ["v5.questions"])
        self._patch("bind_sources", self._bind_sources, ["v5.stage2"])

    def _patch(self, name, fn, modules):
        for m in modules:
            self.mp.setattr(sys.modules[m], name, fn)
        self.mp.setattr(v5.fact_eval, name, fn, raising=False)

    def _bind_sources(self, o, action, type_name):
        self.bind_log.append((o, action, type_name))
        return list(self.binds)

    def _ask(self, entry, pending, windows, backend, *, set_answer=None, cache=None):
        self.ask_log.append(entry)
        return QResult("K1", "yes", None, "yes_first", (), None, "w", "")

    def _evaluate(self, expr, env, **_kw):
        self.eval_log.append((expr, env))
        if self.raising_eval is not None:
            raise self.raising_eval
        script = self.scripts[expr]
        try:
            v = script(env)
        except PaidCallRefused:
            raise
        except KeyError as e:
            return EvalResult(None, True, "unbound_name", str(e))
        except ReadUnknown as e:
            return EvalResult(None, True, "read_unknown", str(e))
        except HelperError as e:
            return EvalResult(None, True, FORMULA_KINDS.get(e.kind, "type_error"), str(e))
        except Exception as e:  # noqa: BLE001
            return EvalResult(None, True, "internal", repr(e))
        if isinstance(v, EvalResult):
            return v
        return EvalResult(v, False, None, "")

    def book(self, facts):
        compiled = types.SimpleNamespace(facts={"facts": facts}, questions={"questions": {}})
        return FactBook(compiled, self.o, self.helpers)

    def ctx(self, db, action="cancel", args=None):
        return EvalContext(db=db, pending=Pending(action, dict(args or {}), None),
                           windows=None, backend=None)


@pytest.fixture
def h(monkeypatch):
    return Harness(monkeypatch)


def plain(expr, bv=False):
    return {"blocking_value": bv, "combine": "a", "rules": [], "policy": [],
            "parts": {"a": {"source": "database", "expr": expr, "question": None,
                            "if_nonexistent": bv, "about": None, "log_event": None}}}


def event_fact(tool="cancel", arg=None, ok=True, bv=False):
    return {"blocking_value": bv, "combine": "a", "rules": [], "policy": [],
            "parts": {"a": {"source": "event", "expr": None, "question": None,
                            "if_nonexistent": bv, "about": None,
                            "log_event": {"tool": tool, "arg": arg, "ok": ok}}}}


def stub_fact(bv=False):
    return {"blocking_value": bv, "combine": "a", "rules": [], "policy": [],
            "parts": {"a": {"source": "structure", "expr": "v5_broken('x')", "question": None,
                            "if_nonexistent": bv, "about": None, "log_event": None}}}


def ev(tool="cancel", args=None, ok=True, real="x"):
    return {"tool": tool, "real": real, "args": args, "ok": ok, "output": ""}


def run(h, facts, name, db, **kw):
    return h.book(facts).evaluate([name], h.ctx(db, **kw))[name]


def reservation_row(**kw):
    row = {"status": "paid", "user_id": "U1"}
    row.update(kw)
    return row


EXPR_STATUS = "reservation__status == 'paid'"


def read_status(seen=None):
    def s(env):
        v = env.names["reservation__status"]
        if seen is not None:
            seen.append(v)
        return v == "paid"
    return s


# ---------- bare names: db_field ----------
def test_fe_078_db_field_arg_bind_resolves(h):
    seen = []
    h.scripts[EXPR_STATUS] = read_status(seen)
    h.binds = [Bind(via="arg", arg="reservation_id", field=None)]
    db = FakeDb({("reservation", "R1"): reservation_row()})
    r = run(h, {"f": plain(EXPR_STATUS)}, "f", db, args={"reservation_id": "R1"})
    assert seen == ["paid"]
    assert h.bind_log == [(h.o, "cancel", "reservation")]
    assert db.reads == [("reservation", "R1")]
    assert r.value is True and r.how == "combine"


def test_fe_079_db_field_missing_record(h):
    h.scripts[EXPR_STATUS] = read_status()
    h.binds = [Bind(via="arg", arg="reservation_id", field=None)]
    db = FakeDb({})
    r = run(h, {"f": plain(EXPR_STATUS, bv=True)}, "f", db, args={"reservation_id": "zz"})
    assert r.fault is not None and r.fault.kind == "missing_record"
    assert r.value is True and r.how == "blocking_value"


def test_fe_080_db_field_missing_field(h):
    h.scripts[EXPR_STATUS] = read_status()
    h.binds = [Bind(via="arg", arg="reservation_id", field=None)]
    db = FakeDb({("reservation", "R1"): {"user_id": "U1"}})
    r = run(h, {"f": plain(EXPR_STATUS, bv=True)}, "f", db, args={"reservation_id": "R1"})
    assert r.fault is not None and r.fault.kind == "missing_field"
    assert r.value is True and r.how == "blocking_value"


EXPR_TIER = "user__tier == 'gold'"


def read_tier(env):
    return env.names["user__tier"] == "gold"


def test_fe_081_fk_bind_reads_target_row_then_fk_row(h):
    h.scripts[EXPR_TIER] = read_tier
    h.binds = [Bind(via="fk", arg="reservation_id", field="user_id")]
    db = FakeDb({("reservation", "R1"): reservation_row(user_id="U1"), ("user", "U1"): {"tier": "gold"}})
    r = run(h, {"f": plain(EXPR_TIER)}, "f", db, args={"reservation_id": "R1"})
    assert db.reads == [("reservation", "R1"), ("user", "U1")]
    assert r.value is True and r.how == "combine"


def test_fe_082_fk_bind_target_record_missing(h):
    h.scripts[EXPR_TIER] = read_tier
    h.binds = [Bind(via="fk", arg="reservation_id", field="user_id")]
    db = FakeDb({})
    r = run(h, {"f": plain(EXPR_TIER, bv=True)}, "f", db, args={"reservation_id": "R1"})
    assert r.fault is not None and r.fault.kind == "missing_record"
    assert r.value is True and r.how == "blocking_value"


def test_fe_083_fk_field_absent_from_target_row(h):
    h.scripts[EXPR_TIER] = read_tier
    h.binds = [Bind(via="fk", arg="reservation_id", field="user_id")]
    db = FakeDb({("reservation", "R1"): {"status": "paid"}})
    r = run(h, {"f": plain(EXPR_TIER, bv=True)}, "f", db, args={"reservation_id": "R1"})
    assert r.fault is not None and r.fault.kind == "missing_field"
    assert r.value is True and r.how == "blocking_value"


def test_fe_084_no_binds_is_unbound_source(h):
    h.scripts[EXPR_STATUS] = read_status()
    h.binds = []
    db = FakeDb({("reservation", "R1"): reservation_row()})
    r = run(h, {"f": plain(EXPR_STATUS, bv=True)}, "f", db, args={"reservation_id": "R1"})
    assert r.fault is not None and r.fault.kind == "unbound_source"
    assert r.value is True and r.how == "blocking_value"


def test_fe_085_two_binds_is_unbound_source(h):
    h.scripts[EXPR_STATUS] = read_status()
    h.binds = [Bind("arg", "reservation_id", None), Bind("arg", "other_id", None)]
    db = FakeDb({("reservation", "R1"): reservation_row()})
    r = run(h, {"f": plain(EXPR_STATUS, bv=True)}, "f", db, args={"reservation_id": "R1", "other_id": "R1"})
    assert r.fault is not None and r.fault.kind == "unbound_source"
    assert r.value is True and r.how == "blocking_value"


# ---------- bare names: subtype, code item ----------
def test_fe_086_subtype_name_is_its_fact_value(h):
    seen = []
    h.scripts["args['x'] == 1"] = lambda env: env.args["x"] == 1
    h.scripts["is_basic_economy"] = lambda env: (seen.append(env.names["is_basic_economy"]), seen[-1])[1]
    facts = {"is_basic_economy": plain("args['x'] == 1"), "refer": plain("is_basic_economy")}
    r = run(h, facts, "refer", FakeDb(), args={"x": 1})
    assert seen == [True]
    assert r.value is True and r.how == "combine"


def test_fe_087_subtype_fact_faults_referrer_takes_blocking_value(h):
    h.scripts["1 / 0"] = lambda env: EvalResult(None, True, "zero_division", "d")
    h.scripts["is_basic_economy"] = lambda env: env.names["is_basic_economy"]
    facts = {"is_basic_economy": plain("1 / 0", bv=False), "refer": plain("is_basic_economy", bv=True)}
    r = run(h, facts, "refer", FakeDb())
    assert r.value is True and r.how == "blocking_value"
    assert r.fault is not None


def test_fe_088_code_item_name_runs_expr_in_same_env(h):
    seen = []
    h.scripts["args['n'] * 2"] = lambda env: env.args["n"] * 2
    h.scripts["refund_total == 10"] = lambda env: (seen.append(env.names["refund_total"]), seen[-1] == 10)[1]
    r = run(h, {"f": plain("refund_total == 10")}, "f", FakeDb(), args={"n": 5})
    assert seen == [10]
    assert r.value is True and r.how == "combine"
    inner = [env for expr, env in h.eval_log if expr == "args['n'] * 2"]
    assert inner and inner[0].args == {"n": 5}


def test_fe_089_name_never_resolves_to_none(h):
    seen = []
    h.scripts[EXPR_STATUS] = read_status(seen)
    h.binds = [Bind(via="arg", arg="reservation_id", field=None)]
    r = run(h, {"f": plain(EXPR_STATUS, bv=True)}, "f", FakeDb({}), args={"reservation_id": "zz"})
    assert None not in seen
    assert r.fault is not None and r.value is True


def test_fe_090_names_resolve_lazily(h):
    expr = "args['x'] == 1 or reservation__status == 'paid'"
    h.scripts[expr] = lambda env: env.args["x"] == 1
    h.binds = [Bind(via="arg", arg="reservation_id", field=None)]
    db = FakeDb({("reservation", "R1"): reservation_row()})
    r = run(h, {"f": plain(expr)}, "f", db, args={"x": 1, "reservation_id": "R1"})
    assert h.bind_log == []
    assert db.reads == []
    assert r.value is True


# ---------- log_event ----------
def test_fe_091_log_event_match(h):
    db = FakeDb(events=[ev("cancel", {}, True, real="x")])
    r = run(h, {"f": event_fact(ok=True)}, "f", db)
    assert r.parts == {"a": True}
    assert r.value is True and r.how == "combine"


def test_fe_092_log_event_no_events(h):
    r = run(h, {"f": event_fact(ok=True)}, "f", FakeDb(events=[]))
    assert r.value is False and r.how == "combine"


def test_fe_093_matches_tool_not_real(h):
    db = FakeDb(events=[ev(tool="modify", args={}, ok=True, real="cancel")])
    r = run(h, {"f": event_fact(tool="cancel", ok=True)}, "f", db)
    assert r.value is False and r.how == "combine"


def test_fe_094_ok_true_event_failed(h):
    r = run(h, {"f": event_fact(ok=True)}, "f", FakeDb(events=[ev(ok=False)]))
    assert r.value is False


def test_fe_095_ok_false_event_failed(h):
    r = run(h, {"f": event_fact(ok=False)}, "f", FakeDb(events=[ev(ok=False)]))
    assert r.value is True and r.how == "combine"


def test_fe_096_ok_false_event_succeeded(h):
    r = run(h, {"f": event_fact(ok=False)}, "f", FakeDb(events=[ev(ok=True)]))
    assert r.value is False


@pytest.mark.parametrize("event_ok", [True, False])
def test_fe_097_ok_none_matches_either(h, event_ok):
    r = run(h, {"f": event_fact(ok=None)}, "f", FakeDb(events=[ev(ok=event_ok)]))
    assert r.value is True and r.how == "combine"


def test_fe_098_only_third_event_matches(h):
    db = FakeDb(events=[ev("modify"), ev("other"), ev("cancel")])
    r = run(h, {"f": event_fact(tool="cancel")}, "f", db)
    assert r.value is True


def arg_fact(ok=True, bv=False):
    return event_fact(tool="cancel", arg="reservation_id", ok=ok, bv=bv)


def test_fe_099_arg_matches_pending_value(h):
    h.binds = [Bind("arg", "reservation_id", None)]
    db = FakeDb(events=[ev("cancel", {"reservation_id": "R1"})])
    r = run(h, {"f": arg_fact()}, "f", db, args={"reservation_id": "R1"})
    assert r.value is True and r.how == "combine"


def test_fe_100_arg_differs(h):
    h.binds = [Bind("arg", "reservation_id", None)]
    db = FakeDb(events=[ev("cancel", {"reservation_id": "R2"})])
    r = run(h, {"f": arg_fact()}, "f", db, args={"reservation_id": "R1"})
    assert r.value is False and r.how == "combine" and r.fault is None


def test_fe_101_event_args_none_no_match(h):
    h.binds = [Bind("arg", "reservation_id", None)]
    r = run(h, {"f": arg_fact()}, "f", FakeDb(events=[ev("cancel", None)]), args={"reservation_id": "R1"})
    assert r.value is False and r.how == "combine" and r.fault is None


def test_fe_102_event_args_lack_arg(h):
    h.binds = [Bind("arg", "reservation_id", None)]
    r = run(h, {"f": arg_fact()}, "f", FakeDb(events=[ev("cancel", {"other": 1})]),
            args={"reservation_id": "R1"})
    assert r.value is False and r.how == "combine" and r.fault is None


def test_fe_103_arg_set_zero_binds(h):
    h.binds = []
    db = FakeDb(events=[ev("cancel", {"reservation_id": "R1"})])
    r = run(h, {"f": arg_fact(bv=True)}, "f", db, args={"reservation_id": "R1"})
    assert r.fault is not None and r.fault.kind == "event_context"
    assert r.value is True and r.how == "blocking_value"


def test_fe_104_arg_set_two_binds(h):
    h.binds = [Bind("arg", "reservation_id", None), Bind("arg", "other_id", None)]
    db = FakeDb(events=[ev("cancel", {"reservation_id": "R1"})])
    r = run(h, {"f": arg_fact(bv=True)}, "f", db, args={"reservation_id": "R1", "other_id": "R1"})
    assert r.fault is not None and r.fault.kind == "event_context"
    assert r.value is True and r.how == "blocking_value"


def test_fe_105_bound_arg_absent_from_pending(h):
    h.binds = [Bind("arg", "reservation_id", None)]
    db = FakeDb(events=[ev("cancel", {"reservation_id": "R1"})])
    r = run(h, {"f": arg_fact(bv=True)}, "f", db, args={})
    assert r.fault is not None and r.fault.kind == "event_context"
    assert r.fault.part == "a"
    assert r.value is True and r.how == "blocking_value"


def test_fe_106_arg_none_needs_no_bind(h):
    r = run(h, {"f": event_fact(arg=None)}, "f", FakeDb(events=[ev("cancel", {})]))
    assert h.bind_log == []
    assert r.fault is None and r.value is True


def test_fe_107_event_part_never_calls_formula(h):
    r = run(h, {"f": event_fact()}, "f", FakeDb(events=[ev("cancel", {})]))
    assert r.value is True
    assert h.eval_log == []


def test_fe_111_event_part_expr_none_never_evaluated(h):
    r = run(h, {"f": event_fact()}, "f", FakeDb(events=[]))
    assert r.value is False
    assert all(expr is not None for expr, _ in h.eval_log)
    assert h.eval_log == []


# ---------- stubs ----------
def test_fe_108_stub_fact_broken_item(h):
    h.helpers = FakeHelpers(missing={"v5_broken"})
    h.scripts["v5_broken('x')"] = lambda env: EvalResult(None, True, "broken_item", "stub")
    r = run(h, {"f": stub_fact(bv=False)}, "f", FakeDb())
    assert r.fault is not None and r.fault.kind == "broken_item"
    assert r.value is False and r.how == "blocking_value"


def test_fe_109_stub_fact_asks_nothing(h):
    h.helpers = FakeHelpers(missing={"v5_broken"})
    h.scripts["v5_broken('x')"] = lambda env: EvalResult(None, True, "broken_item", "stub")
    r = run(h, {"f": stub_fact()}, "f", FakeDb())
    assert r.question is None
    assert h.ask_log == []


def test_fe_110_stub_kind_broken_item_on_either_path(h):
    h.helpers = FakeHelpers(missing={"v5_broken"})

    def script(env):
        if "v5_broken" in env.helpers:
            env.helpers["v5_broken"]("x")
            return False
        return EvalResult(None, True, "refused", "unknown function")

    h.scripts["v5_broken('x')"] = script
    r = run(h, {"f": stub_fact(bv=False)}, "f", FakeDb())
    assert r.fault is not None
    assert r.fault.kind == "broken_item"
    assert r.fault.part == "a"
    assert r.value is False and r.how == "blocking_value"


def test_fe_112_empty_db_label_makes_reads_unknown(h):
    expr = "db('t', '1')['x'] == 1"
    h.scripts[expr] = lambda env: env.reader.db("t", "1")["x"] == 1
    db = FakeDb({("t", "1"): {"x": 1}}, label="empty_db", strict=False)
    r = run(h, {"f": plain(expr, bv=True)}, "f", db)
    assert r.fault is not None and r.fault.kind == "read_unknown"
    assert r.value is True and r.how == "blocking_value"


def test_fe_113_stub_fact_blocking_value_true(h):
    h.helpers = FakeHelpers(missing={"v5_broken"})
    h.scripts["v5_broken('x')"] = lambda env: EvalResult(None, True, "broken_item", "stub")
    r = run(h, {"f": stub_fact(bv=True)}, "f", FakeDb())
    assert r.value is True and r.how == "blocking_value"
    assert r.fault is not None and r.fault.kind == "broken_item"


def test_fe_114_formula_evaluate_raises_helper_error(h):
    h.raising_eval = HelperError("x")
    r = run(h, {"f": plain("args['x'] == 1", bv=True)}, "f", FakeDb(), args={"x": 1})
    assert r.fault is not None and r.fault.kind == "type_error"
    assert r.value is True and r.how == "blocking_value"
    assert isinstance(r, FactResult)
