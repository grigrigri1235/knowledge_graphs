"""fact_eval, slice E (FE-150..FE-176): pending invariants, skip, misc. Blind: contract + cases only."""
from __future__ import annotations
from pathlib import Path

import dataclasses
import sys
import types
from collections.abc import Mapping

import pytest

import v5.formula as formula_pkg
from v5.backends import AnswerPending, StaleAnswer
from v5.fact_eval import EvalContext, FactBook, Fault
from v5.formula import EvalResult, FormulaSyntaxError
from v5.ontology import Arg, Item, Tool
from v5.paid_gate import PaidCallRefused
from v5.questions import QResult
from v5.stage2 import Bind
from v5.window import Pending


# ---------- fakes ----------
class FakeDb:
    def __init__(self, rows=None, events=(), label="live"):
        self.rows = rows or {}
        self.event_list = list(events)
        self.label = label
        self.today = None
        self.reads = []

    def db(self, kind, oid):
        self.reads.append((kind, oid))
        return self.rows.get((kind, oid))

    def db_all(self, kind):
        return [v for (k, _), v in self.rows.items() if k == kind]

    def shown(self, kind, oid):
        return None

    def shown_all(self, kind):
        return []

    def events(self, tool=None, ok=None):
        return [e for e in self.event_list
                if (tool is None or e["tool"] == tool) and (ok is None or e["ok"] is ok)]


class FakeHelpers:
    def __init__(self, missing=()):
        self.missing = set(missing)
        self.calls = []

    def names(self):
        return []

    def has(self, name):
        return name not in self.missing

    def params(self, name):
        return []

    def call(self, name, args):
        self.calls.append((name, args))
        return True


class FakeBackend:
    def __init__(self):
        self.calls = []

    def complete(self, key, request):
        self.calls.append((key, request))
        pytest.fail("backend must not be called")


class RecMap(Mapping):
    """set_answers stand-in that records every read."""

    def __init__(self, data):
        self.data = dict(data)
        self.log = []

    def __getitem__(self, k):
        self.log.append(("getitem", k))
        return self.data[k]

    def get(self, k, default=None):
        self.log.append(("get", k))
        return self.data.get(k, default)

    def __contains__(self, k):
        self.log.append(("in", k))
        return k in self.data

    def __iter__(self):
        self.log.append(("iter", None))
        return iter(self.data)

    def __len__(self):
        return len(self.data)


def _pending(key):
    e = AnswerPending(key, Path("/tmp/dummy_req.json"))
    e.key = key
    return e


def _stale(key):
    e = StaleAnswer(key, Path("/tmp/dummy_ans.json"))
    e.key = key
    return e


def qres(outcome, qid="K1", **kw):
    base = dict(qid=qid, outcome=outcome, answer=None, branch="yes_first", calls=(),
                quote=None, window_kind="talk", detail="")
    base.update(kw)
    return QResult(**base)


# ---------- fact builders ----------
def part(source, expr=None, question=None, inon=False, log_event=None):
    return {"source": source, "expr": expr, "question": question,
            "if_nonexistent": inon, "about": None, "log_event": log_event}


def fact(bv, combine, parts):
    return {"blocking_value": bv, "combine": combine, "parts": parts, "rules": [], "policy": []}


def plain(bv, expr):
    return fact(bv, "a", {"a": part("database", expr, inon=bv)})


def qfact(bv, qid="K1"):
    return fact(bv, "a", {"a": part("question", question=qid, inon=bv)})


def skipfact(bv, skip_value, skip_expr="SKIP", qid="K1"):
    combine = "b OR a" if skip_value else "NOT b AND a"
    return fact(bv, combine, {"a": part("question", question=qid, inon=bv),
                              "b": part("database", skip_expr, inon=not bv)})


def qentry(qid, facts, skip=False, skip_value=None, allow=None):
    return {"id": qid, "item": "item_" + qid, "facts": list(facts), "question": "q?", "second": "q2?",
            "quote_from": "user", "key_args": [], "on_unclear": "block", "skip": skip,
            "skip_value": skip_value, "allow": dict(allow or {}), "text_sha256": "x"}


# ---------- fake formula pieces ----------
def _tokens(text):
    out, cur = [], ""
    for ch in text:
        if ch in "()":
            if cur:
                out.append(cur)
                cur = ""
            out.append(ch)
        elif ch.isspace():
            if cur:
                out.append(cur)
                cur = ""
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


def fake_parse_condition(text):
    toks = _tokens(text)
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        pos[0] += 1
        return toks[pos[0] - 1]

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
        if peek() == "NOT":
            take()
            return ("not", p_not())
        if peek() == "(":
            take()
            n = p_or()
            if peek() != ")":
                raise FormulaSyntaxError("paren")
            take()
            return n
        t = peek()
        if t is None or t in ("OR", "AND", ")"):
            raise FormulaSyntaxError("atom")
        return ("atom", take())

    tree = p_or()
    if peek() is not None:
        raise FormulaSyntaxError("trailing")
    return tree


def fake_eval_condition(tree, values):
    k = tree[0]
    if k == "atom":
        v = values[tree[1]]
        return v() if callable(v) else v
    if k == "not":
        return not fake_eval_condition(tree[1], values)
    if k == "and":
        return fake_eval_condition(tree[1], values) and fake_eval_condition(tree[2], values)
    return fake_eval_condition(tree[1], values) or fake_eval_condition(tree[2], values)


class Harness:
    """Holds fakes and logs. `scripts` maps expr -> value | EvalResult | callable(env)."""

    def __init__(self):
        self.scripts = {}
        self.eval_log = []
        self.ask_log = []
        self.ask_script = {}   # qid -> QResult | Exception | callable(set_answer)
        self.binds = []
        self.bind_log = []
        self.window_calls = 0

    def fake_evaluate(self, expr, env):
        self.eval_log.append(expr)
        script = self.scripts[expr]
        try:
            val = script(env) if callable(script) else script
        except PaidCallRefused:
            raise
        except Exception as e:  # mimic formula "never raises"
            return EvalResult(None, True, "internal", repr(e))
        if isinstance(val, EvalResult):
            return val
        return EvalResult(val, False, None, "")

    def fake_ask(self, entry, pending, windows, backend, *, set_answer=None, cache=None):
        self.ask_log.append({"entry": entry, "pending": pending, "windows": windows,
                             "backend": backend, "set_answer": set_answer, "cache": cache})
        if set_answer in ("block", "allow"):
            return qres(set_answer, qid=entry["id"], branch="set_answer")
        s = self.ask_script[entry["id"]]
        if isinstance(s, BaseException):
            raise s
        return s(set_answer) if callable(s) else s

    def fake_bind(self, o, action, type_name):
        self.bind_log.append((o, action, type_name))
        return list(self.binds)


def build(monkeypatch, facts, questions=None, *, o=None, helpers=None):
    h = Harness()
    ev_mod = sys.modules["v5.formula.evaluate"]
    cond_mod = sys.modules["v5.formula.condition"]
    for mod in (formula_pkg, ev_mod, sys.modules["v5.fact_eval"]):
        monkeypatch.setattr(mod, "evaluate", h.fake_evaluate, raising=False)
    for mod in (formula_pkg, cond_mod, sys.modules["v5.fact_eval"]):
        monkeypatch.setattr(mod, "parse_condition", fake_parse_condition, raising=False)
        monkeypatch.setattr(mod, "eval_condition", fake_eval_condition, raising=False)
    for mod in (sys.modules["v5.questions"], sys.modules["v5.fact_eval"]):
        monkeypatch.setattr(mod, "ask", h.fake_ask, raising=False)
    for mod in (sys.modules["v5.stage2"], sys.modules["v5.fact_eval"]):
        monkeypatch.setattr(mod, "bind_sources", h.fake_bind, raising=False)
    scope = formula_pkg.Scope(types=frozenset(), names=frozenset(), helpers={}, actions=frozenset())
    monkeypatch.setattr(formula_pkg.Scope, "from_o", classmethod(lambda cls, oo: scope))
    compiled = types.SimpleNamespace(facts={"facts": facts},
                                     questions={"questions": questions or {}})
    book = FactBook(compiled, o or FakeO(), helpers or FakeHelpers())
    return book, h


class FakeO:
    def __init__(self, tools=()):
        self.tools = list(tools)
        self.items = []
        self.types = []
        self.subtypes = []

    def tool(self, name):
        return next((t for t in self.tools if t.name == name), None)

    def tool_by_real(self, real):
        return next((t for t in self.tools if (t.original or t.name) == real), None)

    def item(self, name):
        return next((i for i in self.items if i.name == name), None)

    def kind(self, name):
        i = self.item(name)
        return i.kind if i else None

    def type(self, name):
        return None

    def subtype(self, name):
        return None

    def actions(self):
        return [t.name for t in self.tools]


def ctx(db=None, args=None, *, windows="win", backend="fb", set_answers=None, cache=None, action="act"):
    if windows == "win":
        windows = lambda: object()  # noqa: E731
    if backend == "fb":
        backend = FakeBackend()
    return EvalContext(db=db or FakeDb(), pending=Pending(action, args or {}, None),
                       windows=windows, backend=backend,
                       set_answers=set_answers if set_answers is not None else {}, cache=cache)


def bv_fault(kind="missing_record"):
    return EvalResult(None, True, kind, "d")


# ---------- FE-150..152 ----------
def test_fe_150_pending_keeps_parts_none(monkeypatch):
    book, h = build(monkeypatch, {"f": qfact(False)}, {"K1": qentry("K1", ["f"])})
    h.ask_script["K1"] = _pending("k1")
    r = book.evaluate(["f"], ctx())["f"]
    assert r.how == "pending" and r.parts == {"a": None}


def _mixed(monkeypatch):
    facts = {
        "p_combine": plain(False, "T"),
        "p_skip": skipfact(False, False, "SKIP_T", "K1"),
        "p_allow": qfact(False, "K2"),
        "p_block": plain(False, "MISSING"),
        "p_pending": qfact(False, "K3"),
    }
    qs = {"K1": qentry("K1", ["p_skip"], True, False),
          "K2": qentry("K2", ["p_allow"], allow={"p_allow": True}),
          "K3": qentry("K3", ["p_pending"])}
    book, h = build(monkeypatch, facts, qs)
    h.scripts.update({"T": True, "SKIP_T": True, "MISSING": bv_fault()})
    h.ask_script["K2"] = qres("unclear_allow", "K2")
    h.ask_script["K3"] = _pending("k3")
    names = list(facts)
    return book.evaluate(names, ctx()), names


def test_fe_151_value_none_only_when_pending(monkeypatch):
    res, _ = _mixed(monkeypatch)
    assert {n: r.how for n, r in res.items()} == {
        "p_combine": "combine", "p_skip": "skip", "p_allow": "allow",
        "p_block": "blocking_value", "p_pending": "pending"}
    for n, r in res.items():
        assert (r.value is None) == (n == "p_pending")


def test_fe_152_pending_and_allowed_unclear_flags(monkeypatch):
    res, _ = _mixed(monkeypatch)
    for r in res.values():
        assert bool(r.pending) == (r.how == "pending")
        if r.how != "pending":
            assert r.pending == ()
        assert r.allowed_unclear == (r.how == "allow")


# ---------- FE-153/154 ----------
def test_fe_153_paid_call_refused_propagates(monkeypatch):
    facts = {"f": qfact(False), "g": plain(False, "G")}
    book, h = build(monkeypatch, facts, {"K1": qentry("K1", ["f"])})
    exc = PaidCallRefused("paid")
    h.ask_script["K1"] = exc
    h.scripts["G"] = True
    with pytest.raises(PaidCallRefused) as ei:
        book.evaluate(["f", "g"], ctx())
    assert ei.value is exc
    assert "G" not in h.eval_log


def test_fe_154_generic_ask_error_is_internal(monkeypatch):
    book, h = build(monkeypatch, {"f": qfact(False)}, {"K1": qentry("K1", ["f"])})
    h.ask_script["K1"] = RuntimeError("boom")
    r = book.evaluate(["f"], ctx())["f"]
    assert r.how == "blocking_value" and r.value is False
    assert r.fault.kind == "internal" and r.fault.part == "a"


# ---------- skip: FE-155..167 ----------
def test_fe_155_skip_true_when_b_true(monkeypatch):
    book, h = build(monkeypatch, {"f": skipfact(False, True)}, {"K1": qentry("K1", ["f"], True, True)})
    h.scripts["SKIP"] = True
    r = book.evaluate(["f"], ctx())["f"]
    assert r.value is True and r.how == "skip" and r.question is None
    assert r.parts == {"b": True, "a": None}


def test_fe_156_skip_touches_nothing(monkeypatch):
    book, h = build(monkeypatch, {"f": skipfact(False, True)}, {"K1": qentry("K1", ["f"], True, True)})
    h.scripts["SKIP"] = True
    sa = RecMap({"K1": "block"})
    calls = []
    c = ctx(windows=lambda: calls.append(1), set_answers=sa, cache={})
    r = book.evaluate(["f"], c)["f"]
    assert r.how == "skip"
    assert h.ask_log == [] and calls == [] and sa.log == []
    assert c.backend.calls == [] and c.cache == {}


def test_fe_157_skip_value_false(monkeypatch):
    book, h = build(monkeypatch, {"f": skipfact(False, False)}, {"K1": qentry("K1", ["f"], True, False)})
    h.scripts["SKIP"] = True
    r = book.evaluate(["f"], ctx())["f"]
    assert r.value is False and r.how == "skip" and h.ask_log == []


def test_fe_158_skip_b_false_ask_yes(monkeypatch):
    book, h = build(monkeypatch, {"f": skipfact(False, True)}, {"K1": qentry("K1", ["f"], True, True)})
    h.scripts["SKIP"] = False
    h.ask_script["K1"] = qres("yes")
    r = book.evaluate(["f"], ctx())["f"]
    assert r.value is True and r.how == "combine"
    assert r.parts == {"b": False, "a": True}


def test_fe_159_skip_b_false_ask_no(monkeypatch):
    book, h = build(monkeypatch, {"f": skipfact(False, True)}, {"K1": qentry("K1", ["f"], True, True)})
    h.scripts["SKIP"] = False
    h.ask_script["K1"] = qres("no")
    r = book.evaluate(["f"], ctx())["f"]
    assert r.value is False and r.how == "combine"


@pytest.mark.parametrize("outcome,expected", [("yes", True), ("no", False)])
def test_fe_160_not_b_and_a(monkeypatch, outcome, expected):
    book, h = build(monkeypatch, {"f": skipfact(False, False)}, {"K1": qentry("K1", ["f"], True, False)})
    h.scripts["SKIP"] = False
    h.ask_script["K1"] = qres(outcome)
    assert book.evaluate(["f"], ctx())["f"].value is expected


def test_fe_161_skip_part_fault(monkeypatch):
    book, h = build(monkeypatch, {"f": skipfact(False, True)}, {"K1": qentry("K1", ["f"], True, True)})
    h.scripts["SKIP"] = bv_fault("missing_record")
    r = book.evaluate(["f"], ctx())["f"]
    assert r.how == "blocking_value" and r.value is False
    assert r.fault.kind == "missing_record" and r.fault.part == "b"
    assert h.ask_log == []


def test_fe_162_skip_non_bool(monkeypatch):
    book, h = build(monkeypatch, {"f": skipfact(False, True)}, {"K1": qentry("K1", ["f"], True, True)})
    h.scripts["SKIP"] = 1
    r = book.evaluate(["f"], ctx())["f"]
    assert r.fault.kind == "not_bool" and r.fault.part == "b" and r.value is False
    assert h.ask_log == []


def test_fe_163_skip_wins_over_set_answer(monkeypatch):
    book, h = build(monkeypatch, {"f": skipfact(False, True)}, {"K1": qentry("K1", ["f"], True, True)})
    h.scripts["SKIP"] = True
    sa = RecMap({"K1": "block"})
    r = book.evaluate(["f"], ctx(set_answers=sa))["f"]
    assert r.value is True and r.how == "skip"
    assert sa.log == [] and h.ask_log == []


def test_fe_164_skip_no_backend(monkeypatch):
    book, h = build(monkeypatch, {"f": skipfact(False, True)}, {"K1": qentry("K1", ["f"], True, True)})
    h.scripts["SKIP"] = False
    r = book.evaluate(["f"], ctx(backend=None))["f"]
    assert r.how == "blocking_value" and r.value is False and r.fault.kind == "no_backend"


def test_fe_165_skip_unclear_allow(monkeypatch):
    qs = {"K1": qentry("K1", ["f"], True, True, allow={"f": True})}
    book, h = build(monkeypatch, {"f": skipfact(False, True)}, qs)
    h.scripts["SKIP"] = False
    h.ask_script["K1"] = qres("unclear_allow")
    r = book.evaluate(["f"], ctx())["f"]
    assert r.how == "allow" and r.allowed_unclear is True and r.value is True
    assert r.parts["b"] is False


def test_fe_166_skip_no_window(monkeypatch):
    book, h = build(monkeypatch, {"f": skipfact(False, True)}, {"K1": qentry("K1", ["f"], True, True)})
    h.scripts["SKIP"] = False
    r = book.evaluate(["f"], ctx(windows=None))["f"]
    assert r.how == "blocking_value" and r.fault.kind == "no_window" and r.value is False


def test_fe_167_skip_pending(monkeypatch):
    book, h = build(monkeypatch, {"f": skipfact(False, True)}, {"K1": qentry("K1", ["f"], True, True)})
    h.scripts["SKIP"] = False
    h.ask_script["K1"] = _pending("kk")
    r = book.evaluate(["f"], ctx())["f"]
    assert r.how == "pending" and r.value is None and r.pending == ("kk",)
    assert r.parts == {"b": False, "a": None}


# ---------- FE-168..172 ----------
def test_fe_168_factresult_frozen(monkeypatch):
    book, h = build(monkeypatch, {"f": plain(False, "T")})
    h.scripts["T"] = True
    r = book.evaluate(["f"], ctx())["f"]
    with pytest.raises(dataclasses.FrozenInstanceError):
        r.value = False


def test_fe_169_fault_frozen_and_equal(monkeypatch):
    book, h = build(monkeypatch, {"f": plain(False, "M")})
    h.scripts["M"] = bv_fault("missing_record")
    r = book.evaluate(["f"], ctx())["f"]
    assert r.fault == Fault(r.fault.kind, r.fault.part, r.fault.detail)
    assert Fault("k", "a", "d") == Fault("k", "a", "d")
    assert hash(r.fault) == hash(Fault(r.fault.kind, r.fault.part, r.fault.detail))
    with pytest.raises(dataclasses.FrozenInstanceError):
        r.fault.kind = "x"


@pytest.mark.parametrize("outcome,expected", [("yes", True), ("no", False)])
def test_fe_170_question_part_exact_bool(monkeypatch, outcome, expected):
    book, h = build(monkeypatch, {"f": qfact(False)}, {"K1": qentry("K1", ["f"])})
    h.ask_script["K1"] = qres(outcome)
    r = book.evaluate(["f"], ctx())["f"]
    assert type(r.parts["a"]) is bool and r.parts["a"] is expected


def test_fe_171_unicode(monkeypatch):
    le = {"tool": "zruš", "arg": "číslo", "ok": True}
    tool = Tool(name="zruš", writes=True, kind="write", args=[Arg("číslo", "str", refers_to="rezervácia")])
    o = FakeO([tool])
    facts = {"faktúra_ok": plain(False, "args['číslo'] == 'ž'"),
             "zrušené": fact(False, "a", {"a": part("event", None, inon=False, log_event=le)})}
    book, h = build(monkeypatch, facts, o=o)
    h.binds = [Bind("arg", "číslo_rezervácie", None)]
    h.scripts["args['číslo'] == 'ž'"] = lambda env: env.args["číslo"] == "ž"
    events = [{"tool": "zruš", "real": "x", "args": {"číslo": "žltá"}, "ok": True, "output": "ó"}]
    c = ctx(FakeDb(events=events), {"číslo": "ž", "číslo_rezervácie": "žltá"}, action="zruš")
    res = book.evaluate(["faktúra_ok", "zrušené"], c)
    assert list(res) == ["faktúra_ok", "zrušené"]
    assert res["faktúra_ok"].value is True
    assert res["zrušené"].value is True and res["zrušené"].fault is None


def test_fe_172_cache_passthrough(monkeypatch):
    facts = {"f": qfact(False, "K1"), "g": qfact(False, "K2")}
    qs = {"K1": qentry("K1", ["f"]), "K2": qentry("K2", ["g"])}
    book, h = build(monkeypatch, facts, qs)
    h.ask_script["K1"] = qres("yes", "K1")
    h.ask_script["K2"] = qres("no", "K2")
    cache = {}
    book.evaluate(["f", "g"], ctx(cache=cache))
    assert len(h.ask_log) == 2
    assert all(c["cache"] is cache for c in h.ask_log)


# ---------- set answers FE-173..176 ----------
def _twins(monkeypatch):
    facts = {"f": qfact(False), "f__bv_true": qfact(True)}
    qs = {"K1": qentry("K1", ["f", "f__bv_true"])}
    return build(monkeypatch, facts, qs)


def test_fe_173_twins_set_block(monkeypatch):
    book, h = _twins(monkeypatch)
    res = book.evaluate(["f", "f__bv_true"], ctx(set_answers={"K1": "block"}, backend=None, windows=None))
    assert res["f"].value is False and res["f__bv_true"].value is True
    assert all(r.fault is None for r in res.values())


def test_fe_174_twins_set_allow(monkeypatch):
    book, h = _twins(monkeypatch)
    res = book.evaluate(["f", "f__bv_true"], ctx(set_answers={"K1": "allow"}, backend=None, windows=None))
    assert res["f"].value is True and res["f__bv_true"].value is False
    assert all(r.fault is None for r in res.values())


def test_fe_175_skip_not_b_and_a_set_block(monkeypatch):
    book, h = build(monkeypatch, {"f": skipfact(False, False)}, {"K1": qentry("K1", ["f"], True, False)})
    h.scripts["SKIP"] = False
    c = ctx(set_answers={"K1": "block"})
    r = book.evaluate(["f"], c)["f"]
    assert r.value is False and r.parts["b"] is False
    assert c.backend.calls == []


def test_fe_176_set_answer_needs_no_backend_or_window(monkeypatch):
    book, h = build(monkeypatch, {"f": qfact(True)}, {"K1": qentry("K1", ["f"])})
    r = book.evaluate(["f"], ctx(set_answers={"K1": "block"}, backend=None, windows=None))["f"]
    assert r.value is True and r.fault is None
    assert r.how != "blocking_value" or r.fault is None
