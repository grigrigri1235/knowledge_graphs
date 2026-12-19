"""fact_eval, slice B (FE-031..FE-077): laziness, faults, twins, environment, helpers, empty_db.

Blind: contract + cases only. Other groups' modules are faked (monkeypatch seams).
"""
from __future__ import annotations

import re
import sys
from types import SimpleNamespace

import pytest

import v5.fact_eval  # noqa: F401
import v5.formula
import v5.helpers
import v5.questions
import v5.stage2
from v5.backends import AnswerPending
from v5.fact_eval import EvalContext, FactBook, FactResult, Fault
from v5.formula import Env, EvalResult, FormulaSyntaxError, ReadUnknown, Scope
from v5.helpers import HelperError
from v5.paid_gate import PaidCallRefused
from v5.questions import QResult
from v5.window import Pending


# ---------------------------------------------------------------- fakes
def blk(kind, detail="d"):
    return EvalResult(value=None, blocked=True, kind=kind, detail=detail)


def ok(value):
    return EvalResult(value=value, blocked=False, kind=None, detail="")


class FakeDb:
    def __init__(self, label="live", rows=None):
        self.label = label
        self.today = "2026-01-01"
        self.rows = rows or {}
        self.calls = []

    def db(self, kind, oid):
        self.calls.append(("db", kind, oid))
        if self.label == "empty_db":
            raise ReadUnknown("empty db")
        return self.rows.get((kind, oid))

    def db_all(self, kind):
        self.calls.append(("db_all", kind))
        if self.label == "empty_db":
            raise ReadUnknown("empty db")
        return []

    def shown(self, kind, oid):
        self.calls.append(("shown", kind, oid))
        return None

    def shown_all(self, kind):
        self.calls.append(("shown_all", kind))
        return []

    def events(self, tool=None, ok=None):
        self.calls.append(("events", tool, ok))
        return []


class FakeHelpers:
    def __init__(self, missing=()):
        self.missing = set(missing)
        self.calls = []
        self.raises = {}

    def names(self):
        return []

    def has(self, name):
        return name not in self.missing

    def params(self, name):
        return ("x",)

    def call(self, name, args):
        self.calls.append((name, list(args)))
        if name in self.raises:
            raise self.raises[name]
        return "helper-result"


def _tokens(text):
    return re.findall(r"\(|\)|\w+", text)


def fake_parse_condition(text):
    toks = _tokens(text)
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        t = peek()
        pos[0] += 1
        return t

    def p_or():
        n = p_and()
        while peek() == "OR":
            take()
            n = ("or", n, p_and())
        return n

    def p_and():
        n = p_not()
        while peek() == "AND":
            take()
            n = ("and", n, p_not())
        return n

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
        if t is None or t in ("OR", "AND", ")"):
            raise FormulaSyntaxError("bad atom")
        take()
        return ("atom", t)

    tree = p_or()
    if peek() is not None:
        raise FormulaSyntaxError("trailing")
    return tree


def fake_eval_condition(tree, values):
    kind = tree[0]
    if kind == "atom":
        v = values[tree[1]]
        return v() if callable(v) else v
    if kind == "not":
        return not fake_eval_condition(tree[1], values)
    if kind == "and":
        return fake_eval_condition(tree[1], values) and fake_eval_condition(tree[2], values)
    return fake_eval_condition(tree[1], values) or fake_eval_condition(tree[2], values)


def fake_atoms(tree):
    if tree[0] == "atom":
        return [tree[1]]
    out = []
    for sub in tree[1:]:
        for a in fake_atoms(sub):
            if a not in out:
                out.append(a)
    return out


class Runtime:
    """Holds the fake formula state: scripts, the evaluation log, the recorded envs."""

    def __init__(self):
        self.scripts = {}
        self.log = []
        self.envs = []
        self.helpers = FakeHelpers()
        self.ask_script = None
        self.ask_calls = []

    def evaluate(self, expr, env):
        self.log.append(expr)
        self.envs.append(env)
        script = self.scripts[expr]
        try:
            r = script(env)
        except PaidCallRefused:
            raise
        except KeyError as e:
            return blk("unbound_name", str(e))
        except ReadUnknown as e:
            return blk("read_unknown", str(e))
        except HelperError as e:
            k = getattr(e, "kind", "raised")
            kind = {"none_arg": "helper_none_arg", "non_plain": "non_plain_result",
                    "non_finite": "non_finite"}.get(k, "type_error")
            return blk(kind, str(e))
        except Exception as e:  # noqa: BLE001
            return blk("internal", repr(e))
        if isinstance(r, EvalResult):
            return r
        return ok(r)

    def ask(self, entry, pending, windows, backend, *, set_answer=None, cache=None):
        self.ask_calls.append(entry)
        r = self.ask_script(entry)
        return r


def _set(monkeypatch, obj, name, value, raising=True):
    monkeypatch.setattr(obj, name, value, raising=raising)


def install_formula(monkeypatch, evaluate_fn):
    fe = sys.modules["v5.formula.evaluate"]
    fc = sys.modules["v5.formula.condition"]
    for mod in (v5.formula, fe):
        _set(monkeypatch, mod, "evaluate", evaluate_fn)
    for mod in (v5.formula, fc):
        _set(monkeypatch, mod, "parse_condition", fake_parse_condition)
        _set(monkeypatch, mod, "eval_condition", fake_eval_condition)
        _set(monkeypatch, mod, "atoms", fake_atoms)
    for name, fn in (("evaluate", evaluate_fn), ("parse_condition", fake_parse_condition),
                     ("eval_condition", fake_eval_condition), ("atoms", fake_atoms)):
        _set(monkeypatch, sys.modules["v5.fact_eval"], name, fn, raising=False)
    scope = Scope(types=frozenset(), names=frozenset(), helpers={}, actions=frozenset())
    monkeypatch.setattr(Scope, "from_o", classmethod(lambda cls, o: scope))


def fake_o():
    o = SimpleNamespace(types=[], subtypes=[], items=[], tools=[])
    o.item = lambda n: None
    o.kind = lambda n: None
    o.type = lambda n: None
    o.subtype = lambda n: None
    o.tool = lambda n: None
    o.tool_by_real = lambda n: None
    o.actions = lambda: []
    return o


def part(expr, source="database", bv=False):
    return {"source": source, "expr": expr, "question": None, "if_nonexistent": bv,
            "about": None, "log_event": None}


def fact(parts, combine=None, bv=False):
    """parts: {id: expr}. Default combine: the single part id."""
    if combine is None:
        combine = next(iter(parts))
    return {"blocking_value": bv, "combine": combine,
            "parts": {k: part(v, bv=bv) for k, v in parts.items()},
            "rules": [], "policy": []}


def plain(expr, bv=False):
    return fact({"a": expr}, "a", bv)


@pytest.fixture
def rt(monkeypatch):
    r = Runtime()
    install_formula(monkeypatch, r.evaluate)
    _set(monkeypatch, v5.questions, "ask", r.ask)
    _set(monkeypatch, sys.modules["v5.fact_eval"], "ask", r.ask, raising=False)
    _set(monkeypatch, v5.stage2, "bind_sources", lambda o, a, t: [], raising=True)
    return r


def build(rt, facts, scripts, questions=None):
    rt.scripts.update(scripts)
    compiled = SimpleNamespace(facts={"facts": facts}, questions={"questions": questions or {}})
    return FactBook(compiled, fake_o(), rt.helpers)


def ctx(db=None, args=None, windows=None):
    return EvalContext(db=db or FakeDb(), pending=Pending("act", args or {}, None),
                       windows=windows, backend=None)


ALL_KINDS = ["none_compare", "none_in", "bad_operand", "zero_division", "overflow", "non_finite",
             "complex_result", "not_bool", "missing_record", "missing_field", "bad_index",
             "bad_argument", "empty_sequence", "helper_none_arg", "type_error",
             "non_plain_result", "unbound_name", "read_unknown", "refused", "unsupported",
             "internal"]


# ---------------------------------------------------------------- laziness
def test_fe_031_or_short_circuits(rt):
    book = build(rt, {"f": fact({"a": "A", "b": "B"}, "a OR b")},
                 {"A": lambda e: True, "B": lambda e: True})
    r = book.evaluate(["f"], ctx())["f"]
    assert rt.log == ["A"]
    assert dict(r.parts) == {"a": True, "b": None}
    assert r.value is True


def test_fe_032_or_both_evaluated(rt):
    book = build(rt, {"f": fact({"a": "A", "b": "B"}, "a OR b")},
                 {"A": lambda e: False, "B": lambda e: True})
    r = book.evaluate(["f"], ctx())["f"]
    assert rt.log == ["A", "B"]
    assert r.value is True


def test_fe_033_and_short_circuits(rt):
    book = build(rt, {"f": fact({"a": "A", "b": "B"}, "a AND b")},
                 {"A": lambda e: False, "B": lambda e: True})
    r = book.evaluate(["f"], ctx())["f"]
    assert rt.log == ["A"]
    assert r.parts["b"] is None
    assert r.value is False


def test_fe_034_and_both_true(rt):
    book = build(rt, {"f": fact({"a": "A", "b": "B"}, "a AND b")},
                 {"A": lambda e: True, "B": lambda e: True})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.value is True
    assert rt.log == ["A", "B"]


def test_fe_035_not(rt):
    book = build(rt, {"f": fact({"a": "A"}, "NOT a")}, {"A": lambda e: False})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.value is True
    assert r.parts["a"] is False


def test_fe_036_parens_not(rt):
    book = build(rt, {"f": fact({"a": "A", "b": "B", "c": "C"}, "(a OR b) AND NOT c")},
                 {"A": lambda e: False, "B": lambda e: True, "C": lambda e: False})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.value is True
    assert rt.log == ["A", "B", "C"]


def test_fe_037_precedence(rt):
    book = build(rt, {"f": fact({"a": "A", "b": "B", "c": "C"}, "a OR b AND c")},
                 {"A": lambda e: True, "B": lambda e: True, "C": lambda e: True})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.value is True
    assert rt.log == ["A"]


def test_fe_038_unreached_faulty_part(rt):
    book = build(rt, {"f": fact({"a": "A", "b": "B"}, "a OR b")},
                 {"A": lambda e: True, "B": lambda e: blk("internal")})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.fault is None
    assert r.parts["b"] is None


# ---------------------------------------------------------------- faults
def test_fe_039_fault_in_first_part(rt):
    book = build(rt, {"f": fact({"a": "A", "b": "B"}, "a OR b", bv=True)},
                 {"A": lambda e: blk("missing_record"), "B": lambda e: True})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.value is True
    assert r.how == "blocking_value"
    assert rt.log == ["A"]


def test_fe_040_fault_wins_over_decision(rt):
    book = build(rt, {"f": fact({"a": "A", "b": "B"}, "a AND b")},
                 {"A": lambda e: blk("none_compare"), "B": lambda e: True})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.how == "blocking_value"
    assert r.value is False
    assert r.fault.kind == "none_compare"
    assert rt.log == ["A"]


def test_fe_041_fault_in_second_part(rt):
    book = build(rt, {"f": fact({"a": "A", "b": "B"}, "a OR b")},
                 {"A": lambda e: False, "B": lambda e: blk("missing_field", "nofield")})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.fault == Fault(kind="missing_field", part="b", detail="nofield")
    assert r.parts["a"] is False
    assert r.value is False


def test_fe_042_fault_fields(rt):
    book = build(rt, {"f": plain("A")}, {"A": lambda e: blk("bad_index", "idx 9")})
    r = book.evaluate(["f"], ctx())["f"]
    assert isinstance(r, FactResult)
    assert (r.fault.kind, r.fault.part, r.fault.detail) == ("bad_index", "a", "idx 9")


def test_fe_043_fault_does_not_stop_other_facts(rt):
    book = build(rt, {"x": plain("X"), "y": plain("Y", bv=True)},
                 {"X": lambda e: blk("internal"), "Y": lambda e: False})
    out = book.evaluate(["x", "y"], ctx())
    assert out["x"].how == "blocking_value"
    assert out["y"].how == "combine"
    assert out["y"].value is False


def test_fe_044_missing_record(rt):
    book = build(rt, {"f": plain("A", bv=False)},
                 {"A": lambda e: blk("missing_record", "no row")})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.fault == Fault(kind="missing_record", part="a", detail="no row")
    assert r.value is False


@pytest.mark.parametrize("bv", [False, True])
@pytest.mark.parametrize("kind", ALL_KINDS)
def test_fe_045_every_formula_kind(rt, kind, bv):
    book = build(rt, {"f": plain("A", bv=bv)}, {"A": lambda e: blk(kind)})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.fault.kind == kind
    assert r.value is bv
    assert r.how == "blocking_value"


def test_fe_046_formula_raises_runtime_error(monkeypatch, rt):
    def boom(expr, env):
        raise RuntimeError("x")
    install_formula(monkeypatch, boom)
    book = build(rt, {"f": plain("A")}, {"A": lambda e: True})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.fault.kind == "internal"
    assert r.value is False
    assert r.how == "blocking_value"


def test_fe_047_paid_call_refused_propagates(monkeypatch, rt):
    exc = PaidCallRefused("no")

    def boom(expr, env):
        raise exc
    install_formula(monkeypatch, boom)
    book = build(rt, {"f": plain("A")}, {"A": lambda e: True})
    with pytest.raises(PaidCallRefused) as ei:
        book.evaluate(["f"], ctx())
    assert ei.value is exc


def test_fe_048_fault_with_bv_true(rt):
    book = build(rt, {"f": plain("A", bv=True)}, {"A": lambda e: blk("internal")})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.value is True
    assert r.how == "blocking_value"


def _question_fixture(rt, skip=False):
    entry = {"id": "K1", "item": "q", "facts": ["f"], "question": "?", "second": None,
             "quote_from": None, "key_args": [], "on_unclear": "block",
             "skip": "args['x'] == 0" if skip else None,
             "skip_value": False if skip else None, "allow": {"f": True},
             "text_sha256": "x"}
    parts = {"a": {"source": "question", "expr": None, "question": "K1", "if_nonexistent": False,
                   "about": None, "log_event": None}}
    combine = "a"
    if skip:
        parts["b"] = part("SKIP")
        combine = "NOT b AND a"
    return {"blocking_value": False, "combine": combine, "parts": parts,
            "rules": [], "policy": []}, {"K1": entry}


def _qres(outcome):
    return QResult(qid="K1", outcome=outcome, answer=None, branch="yes_first", calls=(),
                   quote=None, window_kind="w", detail="")


def test_fe_049_fault_none_on_non_fault_paths(rt):
    import copy
    qfact, qs = _question_fixture(rt)
    sfact, sqs = _question_fixture(rt, skip=True)
    pfact = copy.deepcopy(qfact)
    pfact["parts"]["a"]["question"] = "K2"
    sfact["parts"]["a"]["question"] = "K3"
    k1 = qs["K1"]
    k1.update(skip=None, facts=["allowf"], allow={"allowf": True})
    k2 = copy.deepcopy(k1)
    k2.update(id="K2", facts=["pendf"], allow={"pendf": True})
    k3 = sqs["K1"]
    k3.update(id="K3", facts=["skipf"], skip="SKIP", skip_value=False, allow={"skipf": True})
    questions = {"K1": k1, "K2": k2, "K3": k3}
    facts = {"plain": plain("P"), "skipf": sfact, "allowf": qfact, "pendf": pfact}
    scripts = {"P": lambda e: True, "SKIP": lambda e: True}
    book = build(rt, facts, scripts, questions)

    def ask(entry):
        if entry["id"] == "K1":
            return _qres("unclear_allow")
        assert entry["id"] == "K2"
        e = AnswerPending("k", __import__("pathlib").Path("/tmp/dummy_req.json"))
        e.key = "k"
        raise e
    rt.ask_script = ask
    c = EvalContext(db=FakeDb(), pending=Pending("act", {}, None),
                    windows=lambda: SimpleNamespace(), backend=object())
    out = book.evaluate(["plain", "skipf", "allowf", "pendf"], c)
    assert [out[n].how for n in ("plain", "skipf", "allowf", "pendf")] == \
        ["combine", "skip", "allow", "pending"]
    assert all(out[n].fault is None for n in out)


def test_fe_050_twin_blocked(rt):
    book = build(rt, {"x": plain("A", bv=False), "x__bv_true": plain("A", bv=True)},
                 {"A": lambda e: blk("none_compare")})
    out = book.evaluate(["x", "x__bv_true"], ctx())
    assert out["x"].value is False
    assert out["x__bv_true"].value is True
    assert out["x"].how == out["x__bv_true"].how == "blocking_value"


def test_fe_051_twin_true(rt):
    book = build(rt, {"x": plain("A", bv=False), "x__bv_true": plain("A", bv=True)},
                 {"A": lambda e: True})
    out = book.evaluate(["x", "x__bv_true"], ctx())
    assert out["x"].value is True and out["x__bv_true"].value is True
    assert out["x"].how == out["x__bv_true"].how == "combine"


def test_fe_052_twin_false(rt):
    book = build(rt, {"x": plain("A", bv=False), "x__bv_true": plain("A", bv=True)},
                 {"A": lambda e: False})
    out = book.evaluate(["x", "x__bv_true"], ctx())
    assert out["x"].value is False and out["x__bv_true"].value is False


# ---------------------------------------------------------------- environment
def test_fe_060_env_reader_and_today(rt):
    db = FakeDb()

    def script(env):
        env.reader.db("t", "1")
        env.reader.db_all("t")
        env.reader.shown("t", "1")
        env.reader.shown_all("t")
        env.reader.events()
        return True
    book = build(rt, {"f": plain("A")}, {"A": script})
    book.evaluate(["f"], ctx(db=db))
    env = rt.envs[0]
    assert isinstance(env, Env)
    assert env.today == db.today
    kinds = [c[0] for c in db.calls]
    assert kinds == ["db", "db_all", "shown", "shown_all", "events"]


def test_fe_061_env_args(rt):
    book = build(rt, {"f": plain("A")}, {"A": lambda e: True})
    book.evaluate(["f"], ctx(args={"x": 5}))
    assert rt.envs[0].args == {"x": 5}


def test_fe_062_each_source_reaches_formula(rt):
    facts = {}
    for n, src in (("fa", "arguments"), ("fs", "structure"), ("fd", "database")):
        f = plain("E_" + n)
        f["parts"]["a"]["source"] = src
        facts[n] = f
    book = build(rt, facts, {"E_fa": lambda e: True, "E_fs": lambda e: True, "E_fd": lambda e: True})
    book.evaluate(["fa", "fs", "fd"], ctx())
    assert rt.log == ["E_fa", "E_fs", "E_fd"]


def test_fe_063_helper_call_through_env(rt):
    seen = []

    def script(env):
        seen.append(env.helpers["h"](1, 2))
        return True
    book = build(rt, {"f": plain("h(args['x'])")}, {"h(args['x'])": script})
    book.evaluate(["f"], ctx())
    assert rt.helpers.calls == [("h", [1, 2])]
    assert seen == ["helper-result"]


def test_fe_064_helper_error_is_type_error(rt):
    rt.helpers.raises["h"] = HelperError("boom")
    book = build(rt, {"f": plain("h(args['x'])")},
                 {"h(args['x'])": lambda env: bool(env.helpers["h"](1))})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.fault.kind == "type_error"
    assert r.value is False


def test_fe_065_helper_none_arg(rt):
    rt.helpers.raises["h"] = HelperError("none", kind="none_arg")
    book = build(rt, {"f": plain("h(args['x'])")},
                 {"h(args['x'])": lambda env: bool(env.helpers["h"](None))})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.fault.kind == "helper_none_arg"


def test_fe_066_helper_plain_exception(rt):
    rt.helpers.raises["h"] = ValueError("v")
    book = build(rt, {"f": plain("h(args['x'])")},
                 {"h(args['x'])": lambda env: bool(env.helpers["h"](1))})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.fault.kind in {"type_error", "internal"}
    assert r.how == "blocking_value"


def test_fe_067_no_helper_state(rt):
    def script(env):
        env.helpers["h"](1)
        env.helpers["h"](1)
        return True
    book = build(rt, {"f": plain("h(args['x'])")}, {"h(args['x'])": script})
    book.evaluate(["f"], ctx())
    assert len(rt.helpers.calls) == 2


# ---------------------------------------------------------------- empty_db
def _db_read(env):
    env.reader.db("t", "1")
    return True


def test_fe_068_empty_db_read(rt):
    book = build(rt, {"f": plain("A")}, {"A": _db_read})
    r = book.evaluate(["f"], ctx(db=FakeDb("empty_db")))["f"]
    assert r.fault.kind == "read_unknown"
    assert r.value is False
    assert r.how == "blocking_value"


def test_fe_069_empty_db_db_all(rt):
    book = build(rt, {"f": plain("A")}, {"A": lambda env: bool(env.reader.db_all("t")) or True})
    r = book.evaluate(["f"], ctx(db=FakeDb("empty_db")))["f"]
    assert r.fault.kind == "read_unknown"


def test_fe_070_empty_db_absence_test(rt):
    book = build(rt, {"f": plain("A")}, {"A": lambda env: env.reader.db("t", "1") is None})
    r = book.evaluate(["f"], ctx(db=FakeDb("empty_db")))["f"]
    assert r.fault.kind == "read_unknown"
    assert r.value is False
    assert r.how == "blocking_value"


def test_fe_071_empty_db_exists(rt):
    book = build(rt, {"f": plain("A")}, {"A": lambda env: env.reader.db("t", "1") is not None})
    r = book.evaluate(["f"], ctx(db=FakeDb("empty_db")))["f"]
    assert r.fault.kind == "read_unknown"


def test_fe_072_empty_db_shown_ok(rt):
    book = build(rt, {"f": plain("A")}, {"A": lambda env: env.reader.shown("t", "1") is None})
    r = book.evaluate(["f"], ctx(db=FakeDb("empty_db")))["f"]
    assert r.fault is None
    assert r.value is True


def test_fe_073_empty_db_events_ok(rt):
    book = build(rt, {"f": plain("A")}, {"A": lambda env: env.reader.events() == []})
    r = book.evaluate(["f"], ctx(db=FakeDb("empty_db")))["f"]
    assert r.fault is None
    assert r.value is True


def test_fe_074_empty_db_mixed_facts(rt):
    book = build(rt, {"d": plain("DB", bv=True), "s": plain("SH", bv=True)},
                 {"DB": _db_read, "SH": lambda env: env.reader.shown("t", "1") is None})
    out = book.evaluate(["d", "s"], ctx(db=FakeDb("empty_db")))
    assert out["d"].fault.kind == "read_unknown" and out["d"].value is True
    assert out["s"].fault is None and out["s"].how == "combine"


def test_fe_075_live_db_no_fault(rt):
    book = build(rt, {"f": plain("A")}, {"A": _db_read})
    r = book.evaluate(["f"], ctx(db=FakeDb("live")))["f"]
    assert r.fault is None
    assert r.value is True


# ---------------------------------------------------------------- unknown-effect tool
def test_fe_076_unbound_name(rt):
    book = build(rt, {"f": plain("reservation__status == 'paid'")},
                 {"reservation__status == 'paid'": lambda e: blk("unbound_name", "reservation__status")})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.fault.kind == "unbound_name"
    assert r.value is False
    assert r.how == "blocking_value"


def test_fe_077_unbound_name_bv_true(rt):
    book = build(rt, {"f": plain("reservation__status == 'paid'", bv=True)},
                 {"reservation__status == 'paid'": lambda e: blk("unbound_name")})
    r = book.evaluate(["f"], ctx())["f"]
    assert r.value is True
    assert r.how == "blocking_value"
