"""fact_eval slice A: construction, blocking_value, errors, plain facts. Cases FE-001..030."""
from __future__ import annotations

import re
import sys
import types
from datetime import datetime

import pytest

import v5.formula as F
from v5 import fact_eval as FE
from v5 import questions as Q
from v5 import stage2 as S2
from v5.fact_eval import EvalContext, FactBook, FactBookError, FactResult, Fault, UnknownFact
from v5.formula import EvalResult
from v5.formula.condition import And, Atom, Not, Or
from v5.ontology import Arg, Item, Tool, Type, Field
from v5.window import Pending

# ---------------------------------------------------------------- fake condition parser


def _tokens(text):
    toks = re.findall(r"\(|\)|[A-Za-z_][A-Za-z0-9_]*", text)
    if re.sub(r"\s+", "", "".join(toks)) != re.sub(r"\s+", "", text):
        raise F.FormulaSyntaxError("bad char")
    return toks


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
        ops = [p_and()]
        while peek() == "OR":
            take()
            ops.append(p_and())
        return ops[0] if len(ops) == 1 else Or(tuple(ops))

    def p_and():
        ops = [p_not()]
        while peek() == "AND":
            take()
            ops.append(p_not())
        return ops[0] if len(ops) == 1 else And(tuple(ops))

    def p_not():
        if peek() == "NOT":
            take()
            return Not(p_not())
        if peek() == "(":
            take()
            n = p_or()
            if take() != ")":
                raise F.FormulaSyntaxError("missing )")
            return n
        t = take()
        if t is None or t in ("AND", "OR", "NOT", ")"):
            raise F.FormulaSyntaxError("bad atom")
        return Atom(t)

    tree = p_or()
    if pos[0] != len(toks):
        raise F.FormulaSyntaxError("trailing")
    return tree


def fake_atoms(tree):
    out = []

    def walk(n):
        if isinstance(n, Atom):
            if n.name not in out:
                out.append(n.name)
        elif isinstance(n, Not):
            walk(n.operand)
        elif isinstance(n, (And, Or)):
            for o in n.operands:
                walk(o)

    walk(tree)
    return out


def fake_eval_condition(tree, values):
    def val(n):
        if isinstance(n, Atom):
            v = values[n.name]
            v = v() if callable(v) else v
            if not isinstance(v, bool):
                raise TypeError("non-bool")
            return v
        if isinstance(n, Not):
            return not val(n.operand)
        if isinstance(n, And):
            for o in n.operands:
                if not val(o):
                    return False
            return True
        if isinstance(n, Or):
            for o in n.operands:
                if val(o):
                    return True
            return False
        raise TypeError(n)

    return val(tree)


# ---------------------------------------------------------------- world


class FakeDb:
    label = "live"
    today = datetime(2024, 5, 1)

    def db(self, kind, oid):
        return None

    def db_all(self, kind):
        return []

    def shown(self, kind, oid):
        return None

    def shown_all(self, kind):
        return []

    def events(self, tool=None, ok=None):
        return []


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
        return None


class FakeO:
    def __init__(self):
        self.types = [Type("reservation", "id", [Field("status", "string")], {})]
        self.subtypes = []
        self.items = [Item("refund_total", "code", "x", [], [], extra={"expr": "args['x']"})]
        self.tools = [Tool("cancel", True, "write", [Arg("reservation_id", "string", refers_to="reservation")])]

    def item(self, name):
        return next((i for i in self.items if i.name == name), None)

    def kind(self, name):
        i = self.item(name)
        return i.kind if i else None

    def type(self, name):
        return next((t for t in self.types if t.name == name), None)

    def subtype(self, name):
        return next((t for t in self.subtypes if t.name == name), None)

    def tool(self, name):
        return next((t for t in self.tools if t.name == name), None)

    def tool_by_real(self, real):
        return None

    def actions(self):
        return [t.name for t in self.tools]


class World:
    """Holds the fake formula script: expr -> EvalResult | callable(env) -> EvalResult."""

    def __init__(self):
        self.script = {}
        self.eval_log = []  # (expr, env)

    def evaluate(self, expr, env):
        self.eval_log.append((expr, env))
        s = self.script[expr]
        return s(env) if callable(s) else s

    @property
    def exprs(self):
        return [e for e, _ in self.eval_log]


def ok(v):
    return EvalResult(value=v, blocked=False, kind=None, detail="")


def blocked(kind, detail="d"):
    return EvalResult(value=None, blocked=True, kind=kind, detail=detail)


@pytest.fixture
def world(monkeypatch):
    w = World()
    fe_mod = sys.modules["v5.fact_eval"]
    scope = F.Scope(types=frozenset(), names=frozenset(), helpers={}, actions=frozenset())
    ev_mod = sys.modules["v5.formula.evaluate"]
    cond_mod = sys.modules["v5.formula.condition"]
    for mod, name, fn in [
        (F, "evaluate", w.evaluate), (ev_mod, "evaluate", w.evaluate), (fe_mod, "evaluate", w.evaluate),
        (F, "parse_condition", fake_parse_condition), (cond_mod, "parse_condition", fake_parse_condition),
        (fe_mod, "parse_condition", fake_parse_condition),
        (F, "eval_condition", fake_eval_condition), (cond_mod, "eval_condition", fake_eval_condition),
        (fe_mod, "eval_condition", fake_eval_condition),
        (F, "atoms", fake_atoms), (cond_mod, "atoms", fake_atoms), (fe_mod, "atoms", fake_atoms),
    ]:
        monkeypatch.setattr(mod, name, fn, raising=False)
    monkeypatch.setattr(sys.modules["v5.formula.check"].Scope, "from_o", classmethod(lambda cls, o: scope))
    return w


# ---------------------------------------------------------------- builders


def part(source="database", expr="e", question=None, ifn=False, log_event=None):
    return {"source": source, "expr": expr, "question": question, "if_nonexistent": ifn,
            "about": None, "log_event": log_event}


def fact(bv=False, expr="e", combine="a", parts=None):
    return {"blocking_value": bv, "combine": combine,
            "parts": parts if parts is not None else {"a": part(expr=expr, ifn=bv)},
            "rules": [], "policy": []}


def qentry(skip=None, skip_value=None):
    return {"id": "K1", "item": "x", "facts": [], "question": "q?", "second": None, "quote_from": "user",
            "key_args": [], "on_unclear": "block", "skip": skip, "skip_value": skip_value,
            "allow": {}, "text_sha256": "0"}


def compiled(facts, questions=None):
    return types.SimpleNamespace(facts={"facts": facts}, questions={"questions": questions or {}})


def book(facts, questions=None, helpers=None):
    return FactBook(compiled(facts, questions), FakeO(), helpers or FakeHelpers())


def ctx(args=None):
    return EvalContext(db=FakeDb(), pending=Pending("cancel", args or {}, None), windows=None, backend=None)


# ---------------------------------------------------------------- construction / blocking_value


def test_fe_001_blocking_value_each(world):
    b = book({"f1": fact(False), "f2": fact(True), "f3": fact(False)})
    vals = [b.blocking_value(n) for n in ("f1", "f2", "f3")]
    assert vals == [False, True, False]
    assert all(type(v) is bool for v in vals)


def test_fe_002_blocking_value_unknown(world):
    b = book({"good": fact()})
    with pytest.raises(UnknownFact):
        b.blocking_value("nope")


def test_fe_003_evaluate_unknown(world):
    b = book({"good": fact()})
    with pytest.raises(UnknownFact):
        b.evaluate(["nope"], ctx())


def test_fe_004_evaluate_later_unknown_not_swallowed(world):
    world.script["e"] = ok(True)
    b = book({"good": fact()})
    with pytest.raises(UnknownFact):
        b.evaluate(["good", "nope"], ctx())


def test_fe_005_error_class_bases(world):
    assert issubclass(UnknownFact, KeyError)
    assert issubclass(FactBookError, ValueError)


def test_fe_006_combine_does_not_parse(world):
    with pytest.raises(FactBookError):
        book({"f": fact(combine="a AND")})


def test_fe_007_combine_atom_not_a_part(world):
    with pytest.raises(FactBookError):
        book({"f": fact(combine="a OR zz")})


def test_fe_008_part_unused_by_combine(world):
    parts = {"a": part(ifn=False), "b": part(ifn=False)}
    with pytest.raises(FactBookError):
        book({"f": fact(combine="a", parts=parts)})


def test_fe_009_question_not_in_questions(world):
    parts = {"a": part(source="question", expr=None, question="K9")}
    with pytest.raises(FactBookError):
        book({"f": fact(parts=parts)}, questions={"K1": qentry()})


def test_fe_010_skip_entry_without_part_b(world):
    parts = {"a": part(source="question", expr=None, question="K1")}
    with pytest.raises(FactBookError):
        book({"f": fact(parts=parts)}, questions={"K1": qentry(skip="args['x'] == 0", skip_value=True)})


def _skip_parts(ifn_b=False):
    return {"a": part(source="question", expr=None, question="K1"),
            "b": part(expr="args['x'] == 0", ifn=ifn_b)}


def test_fe_011_skip_true_wrong_combine(world):
    with pytest.raises(FactBookError):
        book({"f": fact(combine="a OR b", parts=_skip_parts())},
             questions={"K1": qentry(skip="args['x'] == 0", skip_value=True)})


def test_fe_012_skip_false_wrong_combine(world):
    with pytest.raises(FactBookError):
        book({"f": fact(combine="b AND a", parts=_skip_parts())},
             questions={"K1": qentry(skip="args['x'] == 0", skip_value=False)})


def test_fe_013_if_nonexistent_differs_from_bv(world):
    parts = {"a": part(ifn=True)}
    with pytest.raises(FactBookError):
        book({"f": fact(bv=False, parts=parts)})


def test_fe_014_skip_part_exempt_from_if_nonexistent(world):
    # part a matches bv False; skip part b has if_nonexistent True: no error
    book({"f": fact(bv=False, combine="NOT b AND a", parts=_skip_parts(ifn_b=True))},
         questions={"K1": qentry(skip="args['x'] == 0", skip_value=False)})


def test_fe_015_helper_missing(world):
    with pytest.raises(FactBookError):
        book({"f": fact(expr="h(args['x'])")}, helpers=FakeHelpers(missing={"h"}))


def test_fe_016_question_not_last_atom(world):
    parts = {"a": part(source="question", expr=None, question="K1"), "b": part(ifn=False)}
    with pytest.raises(FactBookError):
        book({"f": fact(combine="a AND b", parts=parts)}, questions={"K1": qentry()})


def test_fe_017_valid_skip_book_builds(world):
    b = book({"f": fact(combine="NOT b AND a", parts=_skip_parts())},
             questions={"K1": qentry(skip="args['x'] == 0", skip_value=False)})
    assert b.blocking_value("f") is False


# ---------------------------------------------------------------- plain facts


def test_fe_018_plain_true(world):
    world.script["e"] = ok(True)
    r = book({"f": fact()}).evaluate(["f"], ctx())["f"]
    assert r == FactResult(name="f", value=True, how="combine", fault=None, parts={"a": True},
                           question=None, allowed_unclear=False, pending=())


def test_fe_019_plain_false(world):
    world.script["e"] = ok(False)
    r = book({"f": fact()}).evaluate(["f"], ctx())["f"]
    assert r.value is False and r.how == "combine" and dict(r.parts) == {"a": False}


def test_fe_020_value_is_part_not_bv(world):
    world.script["e"] = ok(False)
    r = book({"f": fact(bv=True)}).evaluate(["f"], ctx())["f"]
    assert r.value is False and r.how == "combine"


def test_fe_021_value_is_exact_bool(world):
    world.script["e"] = ok(True)
    r = book({"f": fact()}).evaluate(["f"], ctx())["f"]
    assert type(r.value) is bool


@pytest.mark.parametrize("raw", [1, 0, None, "True"], ids=["one", "zero", "none", "str"])
def test_fe_022_to_025_not_bool(world, raw):
    world.script["e"] = EvalResult(value=raw, blocked=False, kind=None, detail="")
    r = book({"f": fact(bv=False)}).evaluate(["f"], ctx())["f"]
    assert r.how == "blocking_value" and r.value is False
    assert r.fault is not None and r.fault.kind == "not_bool" and r.fault.part == "a"


def test_fe_026_not_bool_bv_true(world):
    world.script["e"] = EvalResult(value=1, blocked=False, kind=None, detail="")
    r = book({"f": fact(bv=True)}).evaluate(["f"], ctx())["f"]
    assert r.value is True and r.how == "blocking_value" and r.fault.kind == "not_bool"


def test_fe_027_result_order(world):
    world.script["e"] = ok(True)
    b = book({"a": fact(), "b": fact(), "c": fact()})
    assert list(b.evaluate(["c", "a", "b"], ctx())) == ["c", "a", "b"]


def test_fe_028_duplicate_name_evaluated_once(world):
    world.script["e"] = ok(True)
    b = book({"a": fact()})
    out = b.evaluate(["a", "a"], ctx())
    assert list(out) == ["a"]
    assert world.exprs == ["e"]


def test_fe_029_empty_names(world):
    assert book({"a": fact()}).evaluate([], ctx()) == {}


def test_fe_030_no_cross_call_cache(world):
    seen = []

    def script(env):
        seen.append(dict(env.args))
        return ok(env.args["x"] == 1)

    world.script["e"] = script
    b = book({"f": fact()})
    r1 = b.evaluate(["f"], ctx({"x": 1}))["f"]
    r2 = b.evaluate(["f"], ctx({"x": 2}))["f"]
    assert r1.value is True and r2.value is False
    assert seen == [{"x": 1}, {"x": 2}]
