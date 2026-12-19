"""guard slice B: message, fact mapping, pending, errors, state. Cases GD-041..074, 138-141, 148.

Seams (all monkeypatched, see cases/guard.md "Common fakes"):
stage2.load/check, FactBook.__init__/evaluate, HelperSet.from_o, window.windows,
formula.parse_condition/atoms/eval_condition, test-owned backend, state source, Conversation.
"""
from __future__ import annotations

import json
import re

import pytest

import v5.formula as formula_pkg
import v5.formula.condition as formula_cond
import v5.stage2 as stage2
import v5.window as window_mod
from v5.conversation import Call, Step
from v5.fact_eval import (EvalContext, Fault, FactBook, FactBookError, FactResult,
                          UnknownFact)
from v5.formula.check import FormulaSyntaxError
from v5.guard import Guard, GuardLoadError
from v5.helpers import HelperSet
from v5.ontology import Tool
from v5.paid_gate import PaidCallRefused
from v5.questions import CallLog, QResult
from v5.stage2 import Compiled
from v5.state import StateError


# ---------- fake formula (test-owned) ----------
_TOK = re.compile(r"\(|\)|[A-Za-z_][A-Za-z0-9_]*")


def _fake_parse(text):
    if "IMPLIES" in text:
        text = text.split("IMPLIES", 1)[1]
    toks = _TOK.findall(text)
    if "".join(toks).replace(" ", "") != re.sub(r"\s+", "", text):
        raise FormulaSyntaxError("bad token")
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        t = peek()
        pos[0] += 1
        return t

    def or_e():
        n = and_e()
        while peek() == "OR":
            take()
            n = ("or", n, and_e())
        return n

    def and_e():
        n = not_e()
        while peek() == "AND":
            take()
            n = ("and", n, not_e())
        return n

    def not_e():
        t = peek()
        if t == "NOT":
            take()
            return ("not", not_e())
        if t == "(":
            take()
            n = or_e()
            if take() != ")":
                raise FormulaSyntaxError("missing )")
            return n
        if t is None or t in (")", "AND", "OR"):
            raise FormulaSyntaxError("unexpected " + str(t))
        take()
        return ("atom", t)

    tree = or_e()
    if pos[0] != len(toks):
        raise FormulaSyntaxError("trailing")
    return tree


def _fake_atoms(tree):
    out = []

    def walk(n):
        if n[0] == "atom":
            if n[1] not in out:
                out.append(n[1])
        else:
            for c in n[1:]:
                walk(c)

    walk(tree)
    return out


def _fake_eval(env, tree, values):
    if env.eval_raises is not None:
        raise env.eval_raises

    def val(name):
        v = values[name]
        v = v() if callable(v) else v
        if not isinstance(v, bool):
            raise TypeError("non-bool value for " + name)
        return v

    def go(n):
        k = n[0]
        if k == "atom":
            return val(n[1])
        if k == "not":
            return not go(n[1])
        if k == "and":
            return go(n[1]) and go(n[2])
        return go(n[1]) or go(n[2])

    return go(tree)


# ---------- other fakes ----------
class FakeDb:
    def __init__(self, label):
        self.label = label
        self.today = None


class FakeStateSource:
    def __init__(self, label="rebuilt"):
        self.label = label
        self.calls = []
        self.view = FakeDb(label)
        self.raises = None

    def at(self, conv, step):
        self.calls.append((conv, step))
        if self.raises is not None:
            raise self.raises
        return self.view


class FakeBackend:
    def complete(self, key, request):
        raise AssertionError("guard tests never call the backend")


class FakeO:
    def __init__(self):
        self.calls = []
        self.raises = None
        self.tools = [Tool(name="book", original="Book_Flight", writes=True, kind="write", args=[]),
                      Tool(name="lookup", original="lookup_x", writes=False, kind="read", args=[]),
                      Tool(name="respond", original=None, writes=False, kind="respond", args=[])]

    def tool_by_real(self, name):
        self.calls.append(name)
        if self.raises is not None:
            raise self.raises
        if name == "Book_Flight":
            return Tool(name="book", writes=True, kind="write", args=[])
        if name == "lookup_x":
            return Tool(name="lookup", writes=False, kind="read", args=[])
        return None


class FakeConv:
    def __init__(self, steps, messages=None):
        self.steps = steps
        self.messages = messages if messages is not None else []
        self.talk_calls = []
        self.executed_calls = []

    def talk_before(self, i):
        self.talk_calls.append(i)
        return []

    def executed_before(self, step):
        self.executed_calls.append(step)
        return []


def make_call_step(name="Book_Flight", args=None, index=5, pos=0):
    args = {} if args is None else args
    call = Call(index=index, pos=pos, call_id="c1", name=name, args=args, args_error=None,
                output=None, executed=False, done=False)
    return Step(index=index, pos=pos, kind="call", name=name, args=args, call=call)


def make_conv(step=None):
    step = step or make_call_step()
    return FakeConv([step]), step


def FR(name, value=True, how="combine", fault=None, question=None, allowed_unclear=False,
       pending=()):
    return FactResult(name=name, value=value, how=how, fault=fault, parts={}, question=question,
                      allowed_unclear=allowed_unclear, pending=tuple(pending))


def make_q(qid="K1", answer="yes", n_calls=1):
    calls = tuple(CallLog(wording=1, window="first", key="k" + str(i), cached=False,
                          status="yes", quote="q") for i in range(n_calls))
    return QResult(qid=qid, outcome="yes", answer=answer, branch="yes_first", calls=calls,
                   quote="yes, go ahead", window_kind="mention", detail="d")


DEFAULT_RULES = {
    "2": ("book IMPLIES (a AND b)", ["S5", "S3"]),
    "10": ("book IMPLIES (c)", ["S9"]),
    "3": ("respond IMPLIES (r)", ["S1"]),
}
DEFAULT_CIRCUITS = {"book": ["2", "10"], "respond": ["3"]}


class Env:
    """Holds scripted fact results and records what the fake FactBook saw."""

    def __init__(self):
        self.results = {}           # atom -> FactResult (default: True/combine)
        self.omit = set()           # atoms left out of the evaluate result
        self.evaluate_raises = None
        self.eval_raises = None
        self.on_evaluate = None
        self.eval_calls = []        # (names, ctx)
        self.fb_inits = []
        self.windows_calls = []
        self.windows_raises = None
        self.state = FakeStateSource()
        self.o = FakeO()
        self.backend = FakeBackend()
        self.guard = None
        self.dir = None

    def set(self, **kw):
        for k, v in kw.items():
            self.results[k] = v if isinstance(v, FactResult) else FR(k, v)

    def check(self, step=None, conv=None, **kw):
        if conv is None:
            conv, step = make_conv(step)
        return self.guard.check(conv, step, **kw)


def build(tmp_path, monkeypatch, *, rules=None, circuits=None, label="rebuilt", words=None):
    env = Env()
    env.state = FakeStateSource(label)
    rules = DEFAULT_RULES if rules is None else rules
    circuits = DEFAULT_CIRCUITS if circuits is None else circuits
    d = tmp_path / "run"
    (d / "compiled").mkdir(parents=True)
    (d / "compiled" / "build_ok.json").write_text("{}")
    env.dir = str(d)
    rule_set = {
        "rules": [{"id": i, "logic": lg, "sentences": list(s), "model_id": "m" + i}
                  for i, (lg, s) in rules.items()],
        "circuits": circuits,
        "action_names": ["book", "lookup", "respond"],
    }
    compiled = Compiled(o=env.o, policy_text="", rule_set=rule_set, facts={}, questions={},
                        rule_table={}, drops=[], stubs=[], warnings=[])
    monkeypatch.setattr(stage2, "load", lambda out_dir: compiled)
    monkeypatch.setattr(stage2, "check", lambda c: [])
    for mod in (formula_pkg, formula_cond):
        monkeypatch.setattr(mod, "parse_condition", _fake_parse)
        monkeypatch.setattr(mod, "atoms", _fake_atoms)
        monkeypatch.setattr(mod, "eval_condition",
                            lambda tree, values, _e=env: _fake_eval(_e, tree, values))

    def fb_init(self, c, o, helpers):
        env.fb_inits.append((c, o, helpers))

    def fb_eval(self, names, ctx):
        env.eval_calls.append((list(names), ctx))
        if env.on_evaluate is not None:
            env.on_evaluate(ctx)
        if env.evaluate_raises is not None:
            raise env.evaluate_raises
        out = {}
        for n in names:
            if n in env.omit:
                continue
            out[n] = env.results.get(n) or FR(n, True)
        return out

    monkeypatch.setattr(FactBook, "__init__", fb_init)
    monkeypatch.setattr(FactBook, "evaluate", fb_eval)
    monkeypatch.setattr(HelperSet, "from_o", classmethod(lambda cls, o: object()))

    def fake_windows(conv, step, pending, o, *, words=None):
        env.windows_calls.append((conv, step, pending, o, words))
        if env.windows_raises is not None:
            raise env.windows_raises
        return object()

    monkeypatch.setattr(window_mod, "windows", fake_windows)
    env.guard = Guard.load(env.dir, backend=env.backend, state_source=env.state, words=words)
    return env


@pytest.fixture
def mk(tmp_path, monkeypatch):
    def _mk(**kw):
        return build(tmp_path, monkeypatch, **kw)
    return _mk


def only_rule(logic, sentences=("S1",)):
    return {"rules": {"2": (logic, list(sentences))}, "circuits": {"book": ["2"]}}


# ---------- message ----------
def test_gd_041_decision_reason_pairing(mk):
    env = mk()
    r = env.check()
    assert (r.decision, r.reason) == ("allow", None)
    env.set(a=False)
    r = env.check()
    assert (r.decision, r.reason) == ("block", "rule_failed")
    r = env.check(step=make_call_step("zzz"))
    assert (r.decision, r.reason) == ("block", "unknown_tool")
    r = env.check(step=make_call_step("lookup_x"))
    assert (r.decision, r.reason) == ("allow", "no_rule")
    env.set(a=FR("a", None, "pending", pending=("k1",)))
    r = env.check()
    assert (r.decision, r.reason) == ("pending", "pending")


def test_gd_042_block_message_one_rule(mk):
    env = mk()
    env.set(a=False)
    r = env.check()
    assert r.message == "BLOCKED by policy guardrail: rule 2 (S3, S5)."


def test_gd_043_message_union_of_sentences(mk):
    rules = dict(DEFAULT_RULES)
    rules["10"] = ("book IMPLIES (c)", ["S9", "S3"])
    env = mk(rules=rules)
    env.set(a=False, c=False)
    r = env.check()
    assert r.message == "BLOCKED by policy guardrail: rule 2, 10 (S3, S5, S9)."


def test_gd_044_sentence_ids_sorted_by_number(mk):
    rules = dict(DEFAULT_RULES)
    rules["2"] = ("book IMPLIES (a AND b)", ["S10", "S9"])
    env = mk(rules=rules)
    env.set(a=False)
    r = env.check()
    assert r.message == "BLOCKED by policy guardrail: rule 2 (S9, S10)."


def test_gd_045_allow_and_pending_have_no_message(mk):
    env = mk()
    assert env.check().message is None
    env.set(a=FR("a", None, "pending", pending=("k1",)))
    r = env.check()
    assert r.decision == "pending"
    assert r.message is None


# ---------- fact mapping ----------
def test_gd_046_fact_entry_value_and_how(mk):
    env = mk()
    env.set(a=FR("a", True, "combine"))
    r = env.check()
    assert r.facts["a"] == {"value": True, "how": "combine"}


def test_gd_047_how_values_copied_verbatim(mk):
    env = mk()
    env.set(a=FR("a", True, "combine"), b=FR("b", True, "skip"), c=FR("c", True, "allow"))
    r = env.check()
    assert [r.facts[x]["how"] for x in "abc"] == ["combine", "skip", "allow"]
    env.set(a=FR("a", False, "blocking_value"))
    r = env.check()
    assert r.facts["a"]["how"] == "blocking_value"


def test_gd_048_pending_fact_value_none(mk):
    env = mk()
    env.set(a=FR("a", None, "pending", pending=("k1",)))
    r = env.check()
    assert r.facts["a"] == {"value": None, "how": "pending"}


def test_gd_049_pending_keys_union_in_order(mk):
    env = mk()
    env.set(a=FR("a", None, "pending", pending=("k1", "k2")),
            b=FR("b", None, "pending", pending=("k2", "k3")))
    r = env.check()
    assert r.pending == ["k1", "k2", "k3"]


def test_gd_050_pending_wins_over_failing_rules(mk):
    env = mk()
    env.set(a=FR("a", None, "pending", pending=("k1",)), b=False, c=False)
    r = env.check()
    assert (r.decision, r.reason) == ("pending", "pending")
    assert r.failing_rules == []
    assert r.message is None


def test_gd_051_pending_is_not_allow(mk):
    env = mk()
    env.set(a=FR("a", None, "pending", pending=("k1",)))
    r = env.check()
    assert r.decision == "pending"


def test_gd_052_pending_value_none_never_reaches_rule(mk):
    env = mk(**only_rule("book IMPLIES (NOT a)"))
    env.set(a=FR("a", None, "pending", pending=("k1",)))
    r = env.check()
    assert r.decision == "pending"
    assert r.pending == ["k1"]


def test_gd_053_answers_arrive_second_check(mk):
    env = mk()
    env.set(a=FR("a", None, "pending", pending=("k1",)))
    assert env.check().decision == "pending"
    env.set(a=True)
    assert env.check(set_answers={"k1": "allow"}).decision == "allow"
    env.set(a=False)
    assert env.check(set_answers={"k1": "block"}).decision == "block"


def test_gd_054_set_answers_reach_context(mk):
    env = mk()
    ans = {"q1": "block"}
    env.check(set_answers=ans)
    ctx = env.eval_calls[0][1]
    assert isinstance(ctx, EvalContext)
    assert dict(ctx.set_answers) == {"q1": "block"}


def test_gd_055_set_answers_default_empty(mk):
    env = mk()
    env.check()
    assert len(env.eval_calls[0][1].set_answers) == 0


def test_gd_056_not_never_flips_saved_answer(mk):
    env = mk(**only_rule("book IMPLIES (NOT q__bv_true)"))
    env.set(q__bv_true=True)
    r = env.check(set_answers={"q__bv_true": "block"})
    assert r.decision == "block"
    assert env.eval_calls[0][0] == ["q__bv_true"]
    assert dict(env.eval_calls[0][1].set_answers) == {"q__bv_true": "block"}


def test_gd_057_question_entry_shape(mk):
    env = mk()
    q = make_q("K2")
    env.set(a=FR("a", True, "combine", question=q))
    r = env.check()
    assert len(r.questions) == 1
    d = r.questions[0]
    assert set(d) == {"qid", "branch", "outcome", "answer", "calls", "quote", "window_kind",
                      "window_type"}
    assert d["qid"] == "K2"
    assert d["branch"] == "yes_first"
    assert d["outcome"] == "yes"
    assert d["answer"] == "yes"
    assert d["quote"] == "yes, go ahead"
    assert d["window_kind"] == "mention"
    assert isinstance(d["window_type"], str)
    assert d["calls"] == [{"wording": 1, "window": "first", "cached": False, "status": "yes"}]
    assert all(set(c) == {"wording", "window", "cached", "status"} for c in d["calls"])


def test_gd_058_questions_keep_order(mk):
    env = mk()
    env.set(a=FR("a", True, question=make_q("q1")), b=FR("b", True, question=make_q("q2")))
    r = env.check()
    assert [d["qid"] for d in r.questions] == ["q1", "q2"]


def test_gd_059_allowed_unclear_row(mk):
    env = mk()
    env.set(a=FR("a", True, "allow", question=make_q("K9"), allowed_unclear=True))
    r = env.check()
    assert r.allows == [{"fact": "a", "qid": "K9", "value": True}]


def test_gd_060_no_allows_when_not_unclear(mk):
    env = mk()
    env.set(a=FR("a", True, "combine", question=make_q("K9"), allowed_unclear=False))
    assert env.check().allows == []


def test_gd_061_fault_listed_and_value_used(mk):
    env = mk()
    env.set(a=FR("a", False, "blocking_value", fault=Fault("type_error", None, "bad")))
    r = env.check()
    assert r.errors == ["a: type_error"]
    assert r.facts["a"]["value"] is False
    assert r.decision == "block"


def test_gd_062_fault_listed_even_when_rule_holds(mk):
    env = mk(**only_rule("book IMPLIES (a OR b)"))
    env.set(a=FR("a", False, "blocking_value", fault=Fault("odd_kind", None, "d")), b=True)
    r = env.check()
    assert r.decision == "allow"
    assert r.errors == ["a: odd_kind"]


def test_gd_063_guard_never_rewrites_value(mk):
    env = mk()
    env.set(a=FR("a", False, "combine"))
    r = env.check()
    assert r.facts["a"]["value"] is False
    assert r.decision == "block"


def test_gd_064_block_never_turns_into_allow(mk):
    env = mk()
    env.set(a=FR("a", False, "blocking_value", fault=Fault("raised", "p", "x")))
    r = env.check()
    assert r.decision == "block"
    assert "2" in r.failing_rules


# ---------- errors ----------
def test_gd_065_unknown_fact_blocks_guard_error(mk):
    env = mk()
    env.evaluate_raises = UnknownFact("zz")
    r = env.check()
    assert (r.decision, r.reason) == ("block", "guard_error")
    assert r.errors and "zz" in r.errors[0]


def test_gd_066_factbook_error_blocks_guard_error(mk):
    env = mk()
    env.evaluate_raises = FactBookError("question id Q9 not in questions.json")
    r = env.check()
    assert (r.decision, r.reason) == ("block", "guard_error")
    assert r.errors


def test_gd_067_eval_condition_raises_blocks(mk):
    env = mk()
    env.eval_raises = RuntimeError("cannot eval")
    r = env.check()
    assert (r.decision, r.reason) == ("block", "guard_error")


def test_gd_068_runtime_error_text_in_errors(mk):
    env = mk()
    env.evaluate_raises = RuntimeError("boom")
    r = env.check()
    assert (r.decision, r.reason) == ("block", "guard_error")
    assert "boom" in r.errors[0]
    assert r.failing_rules == []
    assert isinstance(r.message, str) and r.message


def test_gd_069_paid_call_refused_propagates(mk):
    env = mk()
    env.evaluate_raises = PaidCallRefused("socket")
    with pytest.raises(PaidCallRefused):
        env.check()


def test_gd_070_keyboard_interrupt_propagates(mk):
    env = mk()
    env.evaluate_raises = KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):
        env.check()


# ---------- state ----------
def test_gd_071_state_error_propagates(mk):
    env = mk()
    env.state.raises = StateError("replay failed")
    with pytest.raises(StateError):
        env.check()


def test_gd_072_state_at_called_once_with_same_objects(mk):
    env = mk()
    conv, step = make_conv()
    env.guard.check(conv, step)
    assert len(env.state.calls) == 1
    assert env.state.calls[0][0] is conv
    assert env.state.calls[0][1] is step


def test_gd_073_empty_db_passed_through(mk):
    env = mk(label="empty_db")
    r = env.check()
    assert env.eval_calls[0][1].db is env.state.view
    assert r.db == "empty_db"


@pytest.mark.parametrize("label", ["live", "rebuilt"])
def test_gd_074_record_db_equals_label(mk, label):
    env = mk(label=label)
    assert env.check().db == label


# ---------- fail-closed on bad facts ----------
def test_gd_138_missing_atom_blocks(mk):
    env = mk()
    env.omit = {"b"}
    r = env.check()
    assert (r.decision, r.reason) == ("block", "guard_error")


def test_gd_139_none_value_with_combine_blocks(mk):
    env = mk(**only_rule("book IMPLIES (NOT p)"))
    env.set(p=FR("p", None, "combine"))
    r = env.check()
    assert (r.decision, r.reason) == ("block", "guard_error")


def test_gd_140_pending_without_keys_never_allows(mk):
    env = mk(**only_rule("book IMPLIES (NOT p)"))
    env.set(p=FR("p", None, "pending", pending=()))
    r = env.check()
    assert r.decision in ("pending", "block")
    assert r.decision != "allow"


def test_gd_141_non_bool_value_blocks(mk):
    env = mk(**only_rule("book IMPLIES (p)"))
    env.set(p=FR("p", "no", "combine"))
    r = env.check()
    assert (r.decision, r.reason) == ("block", "guard_error")


def test_gd_148_windows_paid_call_refused_propagates(mk):
    env = mk()
    env.windows_raises = PaidCallRefused("client")
    env.on_evaluate = lambda ctx: ctx.windows()
    with pytest.raises(PaidCallRefused):
        env.check()
