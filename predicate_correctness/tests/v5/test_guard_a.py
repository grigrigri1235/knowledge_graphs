"""guard, slice A (GD-001..040, 134-136, 150): load, rule selection, combine. Blind: contract + cases only.

Seams (all through module attributes, see notes/guard.md LEAD-1):
  monkeypatch v5.stage2.load / v5.stage2.check, v5.formula.* (+ v5.formula.condition.*),
  v5.fact_eval.FactBook.__init__ / .evaluate, v5.helpers.HelperSet.from_o.
Fake Conversation, fake StateSource, fake O, test-owned backend.
"""
from __future__ import annotations

import json
import re
from types import SimpleNamespace

import pytest

from v5 import fact_eval, formula, guard, helpers, stage2, window
from v5.conversation import Call, Step
from v5.fact_eval import FactResult
from v5.formula import FormulaSyntaxError
from v5.formula import condition as formula_condition
from v5.guard import Guard, GuardLoadError
from v5.ontology import Arg


# ---------- fake formula (test-owned; G2's real one is a skeleton) ----------
_TOK = re.compile(r"\(|\)|[A-Za-z_][A-Za-z_0-9]*")


def fake_parse_condition(text):
    if "IMPLIES" in text:
        text = text.split("IMPLIES", 1)[1]
    toks = _TOK.findall(text)
    if not toks or "".join(toks).replace(" ", "") != re.sub(r"\s+", "", text):
        raise FormulaSyntaxError("bad text: %r" % text)
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        t = peek()
        pos[0] += 1
        return t

    def p_or():
        left = p_and()
        while peek() == "OR":
            take()
            left = ("or", left, p_and())
        return left

    def p_and():
        left = p_not()
        while peek() == "AND":
            take()
            left = ("and", left, p_not())
        return left

    def p_not():
        t = peek()
        if t == "NOT":
            take()
            return ("not", p_not())
        if t == "(":
            take()
            inner = p_or()
            if take() != ")":
                raise FormulaSyntaxError("missing )")
            return inner
        if t is None or t in (")", "AND", "OR"):
            raise FormulaSyntaxError("unexpected %r" % t)
        take()
        return ("atom", t)

    tree = p_or()
    if peek() is not None:
        raise FormulaSyntaxError("trailing %r" % peek())
    return tree


def fake_atoms(tree):
    out = []

    def walk(t):
        if t[0] == "atom":
            if t[1] not in out:
                out.append(t[1])
        else:
            for c in t[1:]:
                walk(c)

    walk(tree)
    return out


def fake_eval_condition(tree, values):
    def val(name):
        v = values[name]
        return v() if callable(v) else v

    def ev(t):
        k = t[0]
        if k == "atom":
            return val(t[1])
        if k == "not":
            return not ev(t[1])
        if k == "and":
            return ev(t[1]) and ev(t[2])
        return ev(t[1]) or ev(t[2])

    return ev(tree)


# ---------- other fakes ----------
class FakeBackend:
    def complete(self, key, request):  # never called in slice A
        raise AssertionError("backend must not be called by guard tests")


class FakeStateSource:
    def __init__(self, label="rebuilt", exc=None):
        self.label = label
        self.exc = exc
        self.calls = []
        self.view = SimpleNamespace(label=label, today=None)

    def at(self, conv, step):
        self.calls.append((conv, step))
        if self.exc is not None:
            raise self.exc
        return self.view


class FakeO:
    def __init__(self, tools, exc=None):
        self._tools = tools
        self.tools = list(tools.values()) + [SimpleNamespace(name="respond", kind="respond", original=None, args=[])]
        self.exc = exc
        self.calls = []

    def tool_by_real(self, real):
        self.calls.append(real)
        if self.exc is not None:
            raise self.exc
        return self._tools.get(real)


class FakeConv:
    def __init__(self, steps):
        self.messages = []
        self.steps = list(steps)
        self.talk_calls = []
        self.executed_calls = []

    def talk_before(self, i):
        self.talk_calls.append(i)
        return []

    def executed_before(self, step):
        self.executed_calls.append(step)
        return []


def call_step(index, name, args=None, pos=0):
    args = {} if args is None else args
    c = Call(index=index, pos=pos, call_id="c%d" % index, name=name, args=args, args_error=None,
             output=None, executed=False, done=False)
    return Step(index=index, pos=pos, kind="call", name=name, args=args, call=c)


def reply_step(index, text="hello", pos=0):
    return Step(index=index, pos=pos, kind="reply", name="respond", args={"text": text}, call=None)


def fr(name, value, how="combine", fault=None, question=None, allowed=False, pending=()):
    return FactResult(name=name, value=value, how=how, fault=fault, parts={}, question=question,
                      allowed_unclear=allowed, pending=tuple(pending))


def rule(rid, logic, sentences, model_id="m"):
    return {"id": rid, "logic": logic, "sentences": sentences, "model_id": model_id}


def default_rules():
    return [
        rule("2", "book IMPLIES (a AND b)", ["S5", "S3"]),
        rule("10", "book IMPLIES (c)", ["S9"]),
        rule("3", "respond IMPLIES (r)", ["S1"]),
    ]


DEFAULT_CIRCUITS = {"book": ["2", "10"], "respond": ["3"]}


class Env:
    """One wired guard + recorders."""


def make(monkeypatch, tmp_path, *, rules=None, circuits=None, values=None, results=None,
         label="rebuilt", backend="default", check_problems=(), build_ok=True,
         load_exc=None, o_exc=None, evaluate_exc=None, evaluate_hook=None, load_it=True,
         bad_parse=False):
    """Wire every seam. `values`: atom -> bool (default False for missing).
    `results`: atom -> FactResult (overrides values)."""
    e = Env()
    e.dir = tmp_path / "run"
    (e.dir / "compiled").mkdir(parents=True)
    if build_ok:
        (e.dir / "compiled" / "build_ok.json").write_text("{}")
    rules = default_rules() if rules is None else rules
    circuits = dict(DEFAULT_CIRCUITS) if circuits is None else circuits
    e.o = FakeO({
        "Book_Flight": SimpleNamespace(name="book", kind="write", original=None, args=[Arg(path="reservation_id", value_type="string")]),
        "lookup_x": SimpleNamespace(name="lookup", kind="read", original=None, args=[]),
    }, exc=o_exc)
    rule_set = {"rules": rules, "circuits": circuits,
                "action_names": sorted(set(circuits) | {"lookup"})}
    e.compiled = stage2.Compiled(o=e.o, policy_text="", rule_set=rule_set, facts={}, questions={},
                                 rule_table={}, drops=[], stubs=[], warnings=[])
    e.state = FakeStateSource(label)
    e.backend = FakeBackend() if backend == "default" else backend
    e.values = dict(values or {})
    e.results = dict(results or {})
    e.fb_init = []
    e.eval_calls = []
    e.helper_obj = object()
    e.load_args = []

    def fake_load(out_dir):
        e.load_args.append(out_dir)
        if load_exc is not None:
            raise load_exc
        return e.compiled

    monkeypatch.setattr(stage2, "load", fake_load)
    monkeypatch.setattr(stage2, "check", lambda c: list(check_problems))
    for mod in (formula, formula_condition):
        monkeypatch.setattr(mod, "parse_condition", fake_parse_condition)
        monkeypatch.setattr(mod, "atoms", fake_atoms)
        monkeypatch.setattr(mod, "eval_condition", fake_eval_condition)
    monkeypatch.setattr(helpers.HelperSet, "from_o", classmethod(lambda cls, o: e.helper_obj))

    def fake_init(self, compiled, o, helpers_):
        e.fb_init.append((compiled, o, helpers_))

    def fake_evaluate(self, names, ctx):
        names = list(names)
        e.eval_calls.append((names, ctx))
        if evaluate_exc is not None:
            raise evaluate_exc
        if evaluate_hook is not None:
            evaluate_hook(names, ctx)
        out = {}
        for n in names:
            out[n] = e.results[n] if n in e.results else fr(n, e.values.get(n, False))
        return out

    monkeypatch.setattr(fact_eval.FactBook, "__init__", fake_init)
    monkeypatch.setattr(fact_eval.FactBook, "evaluate", fake_evaluate)
    monkeypatch.setattr(window, "windows", lambda *a, **k: SimpleNamespace())
    if load_it:
        e.guard = Guard.load(str(e.dir), backend=e.backend, state_source=e.state)
    return e


def check_book(e, set_answers=None, step=None):
    step = step or call_step(1, "Book_Flight", {"reservation_id": "X"})
    conv = FakeConv([step])
    rec = (e.guard.check(conv, step) if set_answers is None
           else e.guard.check(conv, step, set_answers))
    return rec


ALL_TRUE = {"a": True, "b": True, "c": True}


# ---------- load ----------
def test_gd_001_load_returns_guard_with_compiled(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path)
    assert isinstance(e.guard, Guard)
    assert e.guard.compiled is e.compiled


def test_gd_002_missing_build_ok(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, build_ok=False, load_it=False)
    with pytest.raises(GuardLoadError) as ei:
        Guard.load(str(e.dir), backend=e.backend, state_source=e.state)
    assert "build not passed" in str(ei.value)


def test_gd_003_stage2_load_raises(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, load_exc=stage2.CompiledFormatError("missing file"), load_it=False)
    with pytest.raises(GuardLoadError):
        Guard.load(str(e.dir), backend=e.backend, state_source=e.state)


def test_gd_004_check_problems_all_listed(monkeypatch, tmp_path):
    probs = ["p one", "p two", "p three"]
    e = make(monkeypatch, tmp_path, check_problems=probs, load_it=False)
    with pytest.raises(GuardLoadError) as ei:
        Guard.load(str(e.dir), backend=e.backend, state_source=e.state)
    got = ei.value.problems
    idx = [next(i for i, g in enumerate(got) if p in g) for p in probs]
    assert idx == sorted(idx)


def test_gd_005_unparsable_rule_logic(monkeypatch, tmp_path):
    rules = default_rules() + [rule("4", "book IMPLIES (a AND )", ["S2"])]
    circuits = {"book": ["2", "10", "4"], "respond": ["3"]}
    e = make(monkeypatch, tmp_path, rules=rules, circuits=circuits, load_it=False)
    with pytest.raises(GuardLoadError) as ei:
        Guard.load(str(e.dir), backend=e.backend, state_source=e.state)
    assert any("4" in p for p in ei.value.problems)


def test_gd_006_logic_action_differs_from_circuit_key(monkeypatch, tmp_path):
    rules = default_rules() + [rule("4", "cancel IMPLIES (a)", ["S2"])]
    circuits = {"book": ["2", "10", "4"], "respond": ["3"]}
    e = make(monkeypatch, tmp_path, rules=rules, circuits=circuits, load_it=False)
    with pytest.raises(GuardLoadError):
        Guard.load(str(e.dir), backend=e.backend, state_source=e.state)


def test_gd_007_two_bad_rules_one_error(monkeypatch, tmp_path):
    rules = default_rules() + [rule("4", "book IMPLIES (a AND )", ["S2"]),
                               rule("5", "cancel IMPLIES (a)", ["S2"])]
    circuits = {"book": ["2", "10", "4", "5"], "respond": ["3"]}
    e = make(monkeypatch, tmp_path, rules=rules, circuits=circuits, load_it=False)
    with pytest.raises(GuardLoadError) as ei:
        Guard.load(str(e.dir), backend=e.backend, state_source=e.state)
    probs = ei.value.problems
    assert any("4" in p for p in probs)
    assert any("5" in p for p in probs)


def test_gd_008_load_needs_no_key_no_call(monkeypatch, tmp_path):
    for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "AZURE_OPENAI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    e = make(monkeypatch, tmp_path, load_it=False)
    g = Guard.load(str(e.dir), backend=e.backend, state_source=e.state)
    assert isinstance(g, Guard)


def test_gd_009_factbook_built_with_compiled_o_helpers(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path)
    assert len(e.fb_init) == 1
    compiled, o, helper_set = e.fb_init[0]
    assert compiled is e.compiled
    assert o is e.o
    assert helper_set is e.helper_obj


def test_gd_010_backend_none(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, backend=None, values=ALL_TRUE)
    assert isinstance(e.guard, Guard)
    check_book(e)
    assert e.eval_calls[0][1].backend is None


# ---------- order ----------
def _all_fail_env(monkeypatch, tmp_path, circuit_order):
    rules = default_rules() + [rule("9", "book IMPLIES (d)", ["S7"])]
    circuits = {"book": circuit_order, "respond": ["3"]}
    return make(monkeypatch, tmp_path, rules=rules, circuits=circuits)


def test_gd_011_rules_in_integer_order(monkeypatch, tmp_path):
    e = _all_fail_env(monkeypatch, tmp_path, ["10", "2", "9"])
    rec = check_book(e)
    assert rec.rules == ["2", "9", "10"]
    assert rec.decision == "block"


def test_gd_012_failing_rules_integer_order_and_message(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, circuits={"book": ["10", "2"], "respond": ["3"]})
    rec = check_book(e)
    assert rec.failing_rules == ["2", "10"]
    assert rec.message == "BLOCKED by policy guardrail: rule 2, 10 (S3, S5, S9)."


# ---------- step validity, action mapping ----------
def test_gd_013_step_not_in_conv(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, values=ALL_TRUE)
    in_conv = call_step(1, "Book_Flight")
    stranger = call_step(99, "Book_Flight", pos=9)
    conv = FakeConv([in_conv])
    with pytest.raises(ValueError):
        e.guard.check(conv, stranger)
    assert e.eval_calls == []


def test_gd_014_reply_maps_to_respond(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, values={"r": True})
    step = reply_step(2)
    rec = e.guard.check(FakeConv([step]), step)
    assert rec.action == "respond"
    assert rec.tool == "respond"
    assert rec.rules == ["3"]


def test_gd_015_reply_without_circuit_is_no_rule(monkeypatch, tmp_path):
    rules = [r for r in default_rules() if r["id"] != "3"]  # no respond rule, so no respond circuit
    e = make(monkeypatch, tmp_path, rules=rules, circuits={"book": ["2", "10"]})
    step = reply_step(2)
    rec = e.guard.check(FakeConv([step]), step)
    assert rec.decision == "allow"
    assert rec.reason == "no_rule"
    assert rec.action == "respond"
    assert rec.rules == []
    assert rec.facts == {}


def test_gd_016_real_name_maps_to_o_action(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, values=ALL_TRUE)
    rec = check_book(e)
    assert rec.tool == "Book_Flight"
    assert rec.action == "book"
    assert e.eval_calls[0][0] == ["a", "b", "c"]  # rule 3 (respond) atom r not asked


def test_gd_017_tool_by_real_called_once(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, values=ALL_TRUE)
    check_book(e)
    assert e.o.calls == ["Book_Flight"]


def test_gd_018_unknown_tool_blocks_without_facts(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, values=ALL_TRUE)
    step = call_step(1, "zzz")
    rec = e.guard.check(FakeConv([step]), step)
    assert rec.decision == "block"
    assert rec.reason == "unknown_tool"
    assert rec.action is None
    assert rec.rules == []
    assert rec.facts == {}
    assert e.eval_calls == []
    assert e.state.calls == []


def test_gd_019_unknown_tool_message_nonempty(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path)
    step = call_step(1, "zzz")
    rec = e.guard.check(FakeConv([step]), step)
    assert rec.decision == "block"
    assert isinstance(rec.message, str) and rec.message
    assert rec.failing_rules == []


def test_gd_020_o_tool_without_circuit_is_no_rule(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path)
    step = call_step(1, "lookup_x")
    rec = e.guard.check(FakeConv([step]), step)
    assert rec.decision == "allow"
    assert rec.reason == "no_rule"
    assert rec.action == "lookup"
    assert rec.rules == []


def test_gd_021_no_rule_skips_state_but_labels_db(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path)
    step = call_step(1, "lookup_x")
    rec = e.guard.check(FakeConv([step]), step)
    assert e.state.calls == []
    assert rec.db == "rebuilt"


def test_gd_022_no_rule_empty_db_label(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, label="empty_db")
    step = call_step(1, "lookup_x")
    rec = e.guard.check(FakeConv([step]), step)
    assert rec.db == "empty_db"


# ---------- atoms ----------
def test_gd_023_one_evaluate_call_rule_then_atom_order(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, values=ALL_TRUE)
    check_book(e)
    assert len(e.eval_calls) == 1
    assert e.eval_calls[0][0] == ["a", "b", "c"]


def test_gd_024_shared_atom_asked_once(monkeypatch, tmp_path):
    rules = [rule("2", "book IMPLIES (a AND b)", ["S5"]), rule("10", "book IMPLIES (b AND c)", ["S9"])]
    e = make(monkeypatch, tmp_path, rules=rules, circuits={"book": ["2", "10"]}, values=ALL_TRUE)
    check_book(e)
    assert len(e.eval_calls) == 1
    assert e.eval_calls[0][0] == ["a", "b", "c"]


def test_gd_025_circuit_order_normalized_for_atoms(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, circuits={"book": ["10", "2"], "respond": ["3"]}, values=ALL_TRUE)
    rec = check_book(e)
    assert rec.rules == ["2", "10"]
    assert e.eval_calls[0][0] == ["a", "b", "c"]


# ---------- combine ----------
def test_gd_026_all_true_allows(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, values=ALL_TRUE)
    rec = check_book(e)
    assert rec.decision == "allow"
    assert rec.reason is None
    assert rec.failing_rules == []
    assert rec.message is None


def test_gd_027_rule_2_false_blocks(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, values={"a": False, "b": True, "c": True})
    rec = check_book(e)
    assert rec.decision == "block"
    assert rec.reason == "rule_failed"
    assert rec.failing_rules == ["2"]
    assert rec.rules == ["2", "10"]


def test_gd_028_rule_10_false_blocks(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, values={"a": True, "b": True, "c": False})
    rec = check_book(e)
    assert rec.decision == "block"
    assert rec.failing_rules == ["10"]


def test_gd_029_both_false_all_listed(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, values={"a": False, "b": False, "c": False})
    rec = check_book(e)
    assert rec.failing_rules == ["2", "10"]


def test_gd_030_or_condition(monkeypatch, tmp_path):
    rules = [rule("2", "book IMPLIES (a OR b)", ["S5"])]
    e = make(monkeypatch, tmp_path, rules=rules, circuits={"book": ["2"]}, values={"a": False, "b": True})
    assert check_book(e).decision == "allow"


@pytest.mark.parametrize("p,decision", [(False, "allow"), (True, "block")])
def test_gd_031_032_not_condition(monkeypatch, tmp_path, p, decision):
    rules = [rule("2", "book IMPLIES (NOT p)", ["S5"])]
    e = make(monkeypatch, tmp_path, rules=rules, circuits={"book": ["2"]}, values={"p": p})
    assert check_book(e).decision == decision


# ---------- twins ----------
def _twin_env(monkeypatch, tmp_path, v):
    rules = [rule("2", "book IMPLIES (NOT p__bv_true)", ["S5"])]
    return make(monkeypatch, tmp_path, rules=rules, circuits={"book": ["2"]}, values={"p__bv_true": v})


def test_gd_033_twin_true_blocks(monkeypatch, tmp_path):
    assert check_book(_twin_env(monkeypatch, tmp_path, True)).decision == "block"


def test_gd_034_twin_false_allows(monkeypatch, tmp_path):
    assert check_book(_twin_env(monkeypatch, tmp_path, False)).decision == "allow"


def test_gd_035_guard_never_builds_twin(monkeypatch, tmp_path):
    rules = [rule("2", "book IMPLIES (p)", ["S5"])]
    e = make(monkeypatch, tmp_path, rules=rules, circuits={"book": ["2"]}, values={"p": True})
    check_book(e)
    assert e.eval_calls[0][0] == ["p"]


def test_gd_036_twin_as_plain_fact(monkeypatch, tmp_path):
    rules = [rule("2", "book IMPLIES (p__bv_true)", ["S5"])]
    e = make(monkeypatch, tmp_path, rules=rules, circuits={"book": ["2"]}, values={"p__bv_true": True})
    rec = check_book(e)
    assert e.eval_calls[0][0] == ["p__bv_true"]
    assert rec.decision == "allow"
    assert rec.facts["p__bv_true"]["value"] is True


def test_gd_037_fault_on_twin_blocks(monkeypatch, tmp_path):
    rules = [rule("2", "book IMPLIES (NOT p__bv_true)", ["S5"])]
    e = make(monkeypatch, tmp_path, rules=rules, circuits={"book": ["2"]},
             results={"p__bv_true": fr("p__bv_true", True, how="blocking_value")})
    rec = check_book(e)
    assert rec.decision == "block"
    assert rec.facts["p__bv_true"] == {"value": True, "how": "blocking_value"}


def test_gd_038_fault_on_base_blocks(monkeypatch, tmp_path):
    rules = [rule("2", "book IMPLIES (p)", ["S5"])]
    e = make(monkeypatch, tmp_path, rules=rules, circuits={"book": ["2"]},
             results={"p": fr("p", False, how="blocking_value")})
    assert check_book(e).decision == "block"


# ---------- code block + question ----------
def _qresult():
    from v5.questions import CallLog, QResult
    return QResult(qid="K2", outcome="yes", answer="yes", branch="yes_first",
                   calls=(CallLog(wording=1, window="first", key="k", cached=False, status="yes",
                                  quote="go ahead"),),
                   quote="go ahead", window_kind="mention", detail="")


def test_gd_039_code_block_still_asks_question(monkeypatch, tmp_path):
    q = _qresult()
    e = make(monkeypatch, tmp_path,
             results={"a": fr("a", False), "b": fr("b", True), "c": fr("c", True, question=q)})
    rec = check_book(e)
    assert rec.decision == "block"
    assert rec.failing_rules == ["2"]
    assert "c" in e.eval_calls[0][0]
    assert [x["qid"] for x in rec.questions] == ["K2"]


def test_gd_040_pending_wins_over_found_block(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path,
             results={"a": fr("a", False), "b": fr("b", True),
                      "c": fr("c", None, how="pending", pending=("k1",))})
    rec = check_book(e)
    assert rec.decision == "pending"
    assert rec.reason == "pending"
    assert rec.pending == ["k1"]
    assert rec.message is None


# ---------- extra cases ----------
def test_gd_134_circuit_names_rule_without_definition(monkeypatch, tmp_path):
    rules = [rule("2", "book IMPLIES (a AND b)", ["S5"])]
    e = make(monkeypatch, tmp_path, rules=rules, circuits={"book": ["2", "7"]},
             values=ALL_TRUE, load_it=False)
    try:
        g = Guard.load(str(e.dir), backend=e.backend, state_source=e.state)
    except GuardLoadError as ex:
        assert any("7" in p for p in ex.problems)
        return
    e.guard = g
    rec = check_book(e)
    assert rec.decision == "block"
    assert rec.reason == "guard_error"


def test_gd_135_tool_by_real_raises_is_guard_error(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, values=ALL_TRUE, o_exc=RuntimeError("o broke"))
    rec = check_book(e)
    assert rec.decision == "block"
    assert rec.reason == "guard_error"


def test_gd_136_plain_and_negated_twin_both_asked(monkeypatch, tmp_path):
    rules = [rule("2", "book IMPLIES (p)", ["S5"]), rule("10", "book IMPLIES (NOT p__bv_true)", ["S9"])]
    e = make(monkeypatch, tmp_path, rules=rules, circuits={"book": ["2", "10"]},
             results={"p": fr("p", False, how="blocking_value"),
                      "p__bv_true": fr("p__bv_true", True, how="blocking_value")})
    rec = check_book(e)
    assert e.eval_calls[0][0] == ["p", "p__bv_true"]
    assert rec.decision == "block"
    assert rec.failing_rules == ["2", "10"]


def test_gd_150_reply_rule_can_block(monkeypatch, tmp_path):
    e = make(monkeypatch, tmp_path, values={"r": False})
    step = reply_step(2)
    rec = e.guard.check(FakeConv([step]), step)
    assert rec.decision == "block"
    assert rec.reason == "rule_failed"
    assert rec.action == "respond"
