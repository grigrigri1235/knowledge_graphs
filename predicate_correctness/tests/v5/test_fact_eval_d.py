"""fact_eval slice D (FE-120..FE-149): question parts, set answers, allow, pending, no_backend.

Blind tests from RB/contracts/fact_eval.md and RB/cases/fact_eval.md.
Other groups' modules are skeletons, so they are faked through monkeypatch
(seams: v5.formula.{evaluate,parse_condition,eval_condition,Scope.from_o}, v5.questions.ask).
"""
from __future__ import annotations
from pathlib import Path

import sys
from types import SimpleNamespace

import pytest

import v5.formula as formula
import v5.questions as questions
from v5.backends import AnswerPending, StaleAnswer
from v5.fact_eval import EvalContext, FactBook
from v5.formula import EvalResult
from v5.questions import QResult
from v5.window import Pending

# ---------------------------------------------------------------- fakes

WINDOWS = object()  # stands for a v5.window.Windows


class _Helpers:
    def names(self):
        return []

    def has(self, name):
        return True

    def params(self, name):
        return ()

    def call(self, name, args):
        raise AssertionError("no helper expected")


def _fake_o():
    return SimpleNamespace(
        types=[], subtypes=[], items=[], tools=[],
        item=lambda n: None, kind=lambda n: None, type=lambda n: None,
        subtype=lambda n: None, tool=lambda n: None, tool_by_real=lambda n: None,
        actions=lambda: [],
    )


class _Tok:
    pass


def _parse_condition(text):
    """Tiny parser: OR < AND < NOT, parens, atoms. Tree = nested tuples."""
    toks = text.replace("(", " ( ").replace(")", " ) ").split()
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        t = toks[pos[0]]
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
        if peek() == "NOT":
            take()
            return ("not", p_not())
        if peek() == "(":
            take()
            n = p_or()
            if peek() != ")":
                raise formula.FormulaSyntaxError("paren")
            take()
            return n
        t = peek()
        if t is None or t in ("OR", "AND", ")"):
            raise formula.FormulaSyntaxError("atom")
        return ("atom", take())

    tree = p_or()
    if pos[0] != len(toks):
        raise formula.FormulaSyntaxError("trailing")
    return tree


def _eval_condition(tree, values):
    k = tree[0]
    if k == "atom":
        v = values[tree[1]]
        return v() if callable(v) else v
    if k == "not":
        return not _eval_condition(tree[1], values)
    if k == "and":
        return _eval_condition(tree[1], values) and _eval_condition(tree[2], values)
    return _eval_condition(tree[1], values) or _eval_condition(tree[2], values)


def _fake_evaluate(expr, env):
    try:
        v = eval(expr, {"__builtins__": {}}, {"args": env.args})  # noqa: S307 (test fake)
    except KeyError as e:
        return EvalResult(None, True, "missing_field", str(e))
    except Exception as e:  # noqa: BLE001
        return EvalResult(None, True, "internal", repr(e))
    if v is not True and v is not False:
        return EvalResult(None, True, "not_bool", repr(v))
    return EvalResult(v, False, None, "")


def _patch(monkeypatch, name, fn):
    monkeypatch.setattr(formula, name, fn)
    sub = {"evaluate": "v5.formula.evaluate", "parse_condition": "v5.formula.condition",
           "eval_condition": "v5.formula.condition"}[name]
    monkeypatch.setattr(sys.modules[sub], name, fn)
    monkeypatch.setattr(sys.modules["v5.fact_eval"], name, fn, raising=False)


class Asker:
    """Fake questions.ask. script: qid -> outcome str | QResult | Exception | callable."""

    def __init__(self, script):
        self.script = script
        self.calls = []

    def __call__(self, entry, pending, windows, backend, *, set_answer=None, cache=None):
        self.calls.append(SimpleNamespace(entry=entry, pending=pending, windows=windows,
                                          backend=backend, set_answer=set_answer, cache=cache))
        qid = entry["id"]
        if set_answer is not None:
            if set_answer not in ("block", "allow"):
                raise questions.QuestionEntryError("bad set_answer")
            return mkq(qid, set_answer, branch="set_answer")
        s = self.script[qid]
        if isinstance(s, BaseException):
            raise s
        if isinstance(s, str):
            return mkq(qid, s)
        return s


def mkq(qid, outcome, branch="yes_first"):
    return QResult(qid=qid, outcome=outcome, answer=None, branch=branch, calls=(),
                   quote=None, window_kind="", detail="")


def pend(key):
    e = AnswerPending(key, Path("/tmp/dummy_req.json"))
    e.key = key
    return e


def stale(key):
    e = StaleAnswer(key, Path("/tmp/dummy_ans.json"))
    e.key = key
    return e


class FailBackend:
    def complete(self, key, request):
        raise AssertionError("backend must not be called")


class Db:
    label = "live"
    today = None

    def db(self, kind, id_):
        return None

    def db_all(self, kind):
        return []

    def shown(self, *a):
        return None

    def shown_all(self, *a):
        return []

    def events(self, tool=None, ok=None):
        return []


def part(source, expr=None, question=None, ine=False):
    return {"source": source, "expr": expr, "question": question, "if_nonexistent": ine,
            "about": None, "log_event": None}


def qfact(bv, qid, skip=None):
    """Question fact. skip = (expr, skip_value) adds part b and the B17 combine."""
    parts = {"a": part("question", question=qid, ine=bv)}
    combine = "a"
    if skip:
        expr, sv = skip
        parts["b"] = part("database", expr=expr, ine=bv)
        combine = "b OR a" if sv else "NOT b AND a"
    return {"blocking_value": bv, "combine": combine, "parts": parts, "rules": [], "policy": []}


def pfact(bv, expr):
    return {"blocking_value": bv, "combine": "a",
            "parts": {"a": part("database", expr=expr, ine=bv)}, "rules": [], "policy": []}


def qentry(qid, facts, allow=None, skip=None, skip_value=None):
    return {"id": qid, "item": "item_" + qid, "facts": list(facts), "question": "q?",
            "second": None, "quote_from": "user", "key_args": [], "on_unclear": "block",
            "skip": skip, "skip_value": skip_value, "allow": allow or {}, "text_sha256": "0" * 64}


@pytest.fixture(autouse=True)
def _formula_fakes(monkeypatch):
    _patch(monkeypatch, "evaluate", _fake_evaluate)
    _patch(monkeypatch, "parse_condition", _parse_condition)
    _patch(monkeypatch, "eval_condition", _eval_condition)
    scope = formula.Scope(types=frozenset(), names=frozenset(), helpers={}, actions=frozenset())
    monkeypatch.setattr(sys.modules["v5.formula.check"].Scope, "from_o",
                        classmethod(lambda cls, o: scope))


class World:
    def __init__(self, monkeypatch, facts, qentries, script, **ctxkw):
        self.asker = Asker(script)
        monkeypatch.setattr(questions, "ask", self.asker)
        monkeypatch.setattr(sys.modules["v5.fact_eval"], "ask", self.asker, raising=False)
        self.compiled = SimpleNamespace(facts={"facts": facts},
                                        questions={"questions": qentries})
        self.win_calls = 0
        windows = ctxkw.pop("windows", "default")
        if windows == "default":
            def windows():
                self.win_calls += 1
                return WINDOWS
        backend = ctxkw.pop("backend", "default")
        if backend == "default":
            backend = FailBackend()
        self.backend = backend
        self.cache = ctxkw.pop("cache", {})
        self.ctx = EvalContext(db=Db(), pending=Pending("act", {"x": 0}, None),
                               windows=windows, backend=backend,
                               cache=self.cache, **ctxkw)
        self.windows = windows

    def run(self, names):
        book = FactBook(self.compiled, _fake_o(), _Helpers())
        return book.evaluate(names, self.ctx)


def one(monkeypatch, bv, outcome_or_exc, *, allow=None, **ctxkw):
    facts = {"f": qfact(bv, "K1")}
    w = World(monkeypatch, facts, {"K1": qentry("K1", ["f"], allow=allow)},
              {"K1": outcome_or_exc}, **ctxkw)
    return w, w.run(["f"])["f"]


# ---------------------------------------------------------------- tests

def test_fe_120_yes_gives_true(monkeypatch):
    qr = mkq("K1", "yes")
    _, r = one(monkeypatch, False, qr)
    assert r.value is True and r.how == "combine"
    assert r.parts == {"a": True}
    assert r.question is qr


def test_fe_121_no_gives_false(monkeypatch):
    _, r = one(monkeypatch, True, "no", )
    assert r.value is False and r.how == "combine"
    assert r.parts == {"a": False}


def test_fe_122_empty_window_counts_as_no(monkeypatch):
    _, r = one(monkeypatch, True, mkq("K1", "no", branch="empty_window"))
    assert r.value is False and r.fault is None


def test_fe_123_ask_receives_entry_pending_windows_backend_cache(monkeypatch):
    w, _ = one(monkeypatch, False, "yes")
    c = w.asker.calls[0]
    assert c.entry == w.compiled.questions["questions"]["K1"]
    assert c.pending is w.ctx.pending
    assert c.windows is WINDOWS
    assert c.backend is w.backend
    assert c.cache is w.cache


def test_fe_124_windows_not_called_for_plain_fact(monkeypatch):
    w = World(monkeypatch, {"p": pfact(False, "args['x'] == 0")}, {}, {})
    r = w.run(["p"])["p"]
    assert r.value is True
    assert w.win_calls == 0


def test_fe_125_windows_called_once_across_question_facts(monkeypatch):
    facts = {"f": qfact(False, "K1"), "g": qfact(False, "K2")}
    qs = {"K1": qentry("K1", ["f"]), "K2": qentry("K2", ["g"])}
    w = World(monkeypatch, facts, qs, {"K1": "yes", "K2": "no"})
    w.run(["f", "g"])
    assert w.win_calls == 1


def test_fe_126_windows_none_gives_no_window(monkeypatch):
    w, r = one(monkeypatch, True, "yes", windows=None)
    assert r.fault.kind == "no_window" and r.how == "blocking_value"
    assert r.value is True
    assert w.asker.calls == []


def test_fe_127_windows_callable_returns_none(monkeypatch):
    _, r = one(monkeypatch, False, "yes", windows=lambda: None)
    assert r.fault.kind == "no_window"
    assert r.value is False and r.how == "blocking_value"


def test_fe_128_set_answer_needs_no_windows(monkeypatch):
    _, r = one(monkeypatch, False, "yes", windows=None, set_answers={"K1": "allow"})
    assert r.fault is None
    assert r.value is True


def test_fe_129_set_answer_allow_is_not_blocking_value(monkeypatch):
    w, r = one(monkeypatch, False, "yes", set_answers={"K1": "allow"})
    assert r.value is True and r.fault is None
    assert r.allowed_unclear is False and r.pending == ()
    assert r.how == "combine"
    for c in w.asker.calls:
        assert c.set_answer == "allow"


@pytest.mark.parametrize("bv", [False, True])
def test_fe_130_set_answer_block_is_blocking_value(monkeypatch, bv):
    w, r = one(monkeypatch, bv, "yes", set_answers={"K1": "block"})
    assert r.value is bv and r.fault is None
    assert r.allowed_unclear is False
    assert r.how in ("combine", "blocking_value")
    for c in w.asker.calls:
        assert c.set_answer == "block"


def test_fe_131_set_answer_for_other_id_ignored(monkeypatch):
    w, r = one(monkeypatch, False, "yes", set_answers={"K9": "block"})
    assert r.value is True
    assert len(w.asker.calls) == 1 and w.asker.calls[0].set_answer is None


def test_fe_132_no_backend_blocks_without_asking(monkeypatch):
    w, r = one(monkeypatch, False, "yes", backend=None)
    assert r.fault.kind == "no_backend" and r.fault.part == "a"
    assert r.value is False and r.how == "blocking_value"
    assert w.asker.calls == []


def test_fe_133_no_backend_bv_true(monkeypatch):
    _, r = one(monkeypatch, True, "yes", backend=None)
    assert r.value is True and r.how == "blocking_value"
    assert r.fault.kind == "no_backend"


def test_fe_134_no_backend_other_facts_unaffected(monkeypatch):
    facts = {"p": pfact(False, "args['x'] == 0"), "q": qfact(False, "K1")}
    w = World(monkeypatch, facts, {"K1": qentry("K1", ["q"])}, {"K1": "yes"}, backend=None)
    res = w.run(["p", "q"])
    assert res["p"].value is True and res["p"].how == "combine"
    assert res["q"].value is False and res["q"].fault.kind == "no_backend"


def test_fe_135_no_backend_with_set_answer_no_fault(monkeypatch):
    _, r = one(monkeypatch, False, "yes", backend=None, set_answers={"K1": "allow"})
    assert r.fault is None
    assert r.value is True


def test_fe_136_backend_error(monkeypatch):
    qr = mkq("K1", "error", branch="error")
    _, r = one(monkeypatch, False, qr)
    assert r.fault.kind == "backend_error"
    assert r.value is False and r.how == "blocking_value"
    assert r.question is qr


def test_fe_137_unclear_block(monkeypatch):
    _, r = one(monkeypatch, True, "unclear_block")
    assert r.fault.kind == "unclear"
    assert r.value is True and r.how == "blocking_value"


def test_fe_138_unclear_allow_uses_allow_entry_true(monkeypatch):
    qr = mkq("K1", "unclear_allow")
    _, r = one(monkeypatch, False, qr, allow={"f": True})
    assert r.value is True and r.how == "allow"
    assert r.allowed_unclear is True and r.fault is None
    assert r.question is qr


def test_fe_139_unclear_allow_uses_allow_entry_false(monkeypatch):
    _, r = one(monkeypatch, False, "unclear_allow", allow={"f": False})
    assert r.value is False and r.how == "allow"
    assert r.allowed_unclear is True


def test_fe_140_twins_read_own_allow_entry(monkeypatch):
    facts = {"f": qfact(False, "K1"), "f__bv_true": qfact(True, "K1")}
    qs = {"K1": qentry("K1", ["f", "f__bv_true"], allow={"f": False, "f__bv_true": True})}
    w = World(monkeypatch, facts, qs, {"K1": "unclear_allow"})
    res = w.run(["f", "f__bv_true"])
    assert res["f"].value is False and res["f"].how == "allow"
    assert res["f__bv_true"].value is True and res["f__bv_true"].how == "allow"


def test_fe_141_allow_not_bool_is_unclear_fault(monkeypatch):
    _, r = one(monkeypatch, False, "unclear_allow", allow={"f": "yes"})
    assert r.fault.kind == "unclear"
    assert r.value is False and r.how == "blocking_value"
    assert r.allowed_unclear is False


def test_fe_142_allow_lacks_fact_name(monkeypatch):
    _, r = one(monkeypatch, True, "unclear_allow", allow={"other": True})
    assert r.fault.kind == "unclear"
    assert r.value is True and r.how == "blocking_value"


def test_fe_143_twins_share_one_ask(monkeypatch):
    facts = {"f": qfact(False, "K1"), "f__bv_true": qfact(True, "K1")}
    qs = {"K1": qentry("K1", ["f", "f__bv_true"])}
    w = World(monkeypatch, facts, qs, {"K1": "yes"})
    res = w.run(["f", "f__bv_true"])
    assert len(w.asker.calls) == 1
    assert res["f"].question is res["f__bv_true"].question
    assert res["f"].value is True and res["f__bv_true"].value is True


def test_fe_144_different_question_ids_ask_in_name_order(monkeypatch):
    facts = {"f": qfact(False, "K1"), "g": qfact(False, "K2")}
    qs = {"K1": qentry("K1", ["f"]), "K2": qentry("K2", ["g"])}
    w = World(monkeypatch, facts, qs, {"K1": "yes", "K2": "no"})
    res = w.run(["g", "f"])
    assert [c.entry["id"] for c in w.asker.calls] == ["K2", "K1"]
    assert list(res) == ["g", "f"]


def test_fe_145_same_name_twice_asks_once(monkeypatch):
    w = World(monkeypatch, {"f": qfact(False, "K1")}, {"K1": qentry("K1", ["f"])},
              {"K1": "yes"})
    res = w.run(["f", "f"])
    assert len(w.asker.calls) == 1
    assert list(res) == ["f"]


def test_fe_146_answer_pending(monkeypatch):
    _, r = one(monkeypatch, False, pend("abc"))
    assert r.value is None and r.how == "pending"
    assert r.pending == ("abc",) and r.fault is None


def test_fe_147_stale_answer(monkeypatch):
    _, r = one(monkeypatch, False, stale("abc"))
    assert r.value is None and r.how == "pending"
    assert r.pending == ("abc:stale",)


def test_fe_148_pending_does_not_stop_other_facts(monkeypatch):
    facts = {"p": qfact(False, "K1"), "q": pfact(False, "args['x'] == 0")}
    w = World(monkeypatch, facts, {"K1": qentry("K1", ["p"])}, {"K1": pend("abc")})
    res = w.run(["p", "q"])
    assert res["p"].how == "pending"
    assert res["q"].value is True and res["q"].how == "combine"


def test_fe_149_pending_then_answered_question(monkeypatch):
    facts = {"p": qfact(False, "K1"), "r": qfact(False, "K2")}
    qs = {"K1": qentry("K1", ["p"]), "K2": qentry("K2", ["r"])}
    w = World(monkeypatch, facts, qs, {"K1": pend("abc"), "K2": "yes"})
    res = w.run(["p", "r"])
    assert res["p"].how == "pending" and res["p"].pending == ("abc",)
    assert res["r"].value is True and res["r"].how == "combine"
