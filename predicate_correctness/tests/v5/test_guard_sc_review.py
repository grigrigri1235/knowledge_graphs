"""Session C review tests, guard (FX-GD): F4-2 (R1), F4-3, F4-4, per-call check (R5, guard B24)."""
from types import SimpleNamespace

import pytest
from test_guard_a import (FakeConv, call_step, default_rules, fr, make as make_guard, reply_step,
                          rule)
from test_guard_d import FakeGuard, make as make_episode

from v5.guard import Guard, GuardLoadError

MSG = {"role": "assistant", "content": None, "tool_calls": []}


def add_tool(e, real, name, kind, original=None):
    t = SimpleNamespace(name=name, kind=kind, original=original, args=[])
    e.o._tools[real] = t
    e.o.tools.append(t)


# ---------------- F4-2 / R1: a call named `respond` is a call to no domain tool
def _respond_env(monkeypatch, tmp_path, **kw):
    e = make_guard(monkeypatch, tmp_path, **kw)
    add_tool(e, "respond", "respond", "respond")  # generic reply tool, no original
    return e


def _assert_unknown(e, rec):
    assert rec.decision == "block"
    assert rec.reason == "unknown_tool"
    assert rec.action is None
    assert rec.facts == {}
    assert rec.rules == []
    assert e.eval_calls == []


def test_F4_2_call_named_respond_no_rule_is_unknown_tool(monkeypatch, tmp_path):
    rules = [r for r in default_rules() if r["id"] != "3"]
    e = _respond_env(monkeypatch, tmp_path, rules=rules, circuits={"book": ["2", "10"]})
    step = call_step(1, "respond", {"content": "refund done"})
    _assert_unknown(e, e.guard.check(FakeConv([step]), step))


def test_F4_2_call_named_respond_with_reply_rule_still_unknown_tool(monkeypatch, tmp_path):
    e = _respond_env(monkeypatch, tmp_path, values={"r": True})  # rule 3 is on respond
    step = call_step(1, "respond", {"content": "refund done"})
    _assert_unknown(e, e.guard.check(FakeConv([step]), step))


def test_F4_2_control_real_tool_renamed_respond_tool_takes_normal_path(monkeypatch, tmp_path):
    e = make_guard(monkeypatch, tmp_path)
    add_tool(e, "respond", "respond_tool", "read", original="respond")
    step = call_step(1, "respond", {})
    rec = e.guard.check(FakeConv([step]), step)
    assert rec.action == "respond_tool"
    assert rec.reason == "no_rule"
    assert rec.decision == "allow"


def test_F4_2_control_reply_step_is_still_action_respond(monkeypatch, tmp_path):
    e = _respond_env(monkeypatch, tmp_path, values={"r": True})
    step = reply_step(2)
    rec = e.guard.check(FakeConv([step]), step)
    assert rec.action == "respond"
    assert rec.rules == ["3"]


# ---------------- F4-3: a circuit key must be a tool of O
def test_F4_3_circuit_key_not_an_o_tool_fails_load(monkeypatch, tmp_path):
    rules = default_rules() + [rule("4", "ghost IMPLIES (p)", ["S2"])]
    circuits = {"book": ["2", "10"], "respond": ["3"], "ghost": ["4"]}
    e = make_guard(monkeypatch, tmp_path, rules=rules, circuits=circuits, load_it=False)
    e.o.tools = [SimpleNamespace(name=n, kind="read", original=None) for n in ("book", "lookup", "respond")]
    with pytest.raises(GuardLoadError) as ei:
        Guard.load(str(e.dir), backend=e.backend, state_source=e.state)
    assert any("ghost" in p for p in ei.value.problems)


# ---------------- F4-4: reply Pending.args carries the reply text
def test_F4_4_reply_pending_args_hold_text(monkeypatch, tmp_path):
    seen = []
    e = make_guard(monkeypatch, tmp_path, values={"r": True},
                   evaluate_hook=lambda names, ctx: seen.append(ctx.pending))
    step = reply_step(2, text="hello")
    e.guard.check(FakeConv([step]), step)
    assert seen[0].args == {"text": "hello"}
    assert seen[0].action == "respond"


# ---------------- R5: per-call check on the live DB (guard B24, state B5a)
class LiveSource:
    """Re-reads `data` at every `at`, like the live source reading live_env.data."""
    label = "live"

    def __init__(self, data):
        self.data = data

    def at(self, conv, step):
        return SimpleNamespace(label="live", data=self.data, today=None)


def test_R5_second_call_check_sees_effect_of_first(monkeypatch, tmp_path):
    data = {"reservations": {"R1": {"paid": False}}}

    def hook(names, ctx):  # fact value comes from the view the guard passed in
        paid = ctx.db.data["reservations"]["R1"]["paid"]
        hook.vals["a"] = not paid

    hook.vals = {}
    rules = [rule("2", "pay IMPLIES (a)", ["S1"])]
    e = make_guard(monkeypatch, tmp_path, rules=rules, circuits={"pay": ["2"]}, load_it=False,
                   evaluate_hook=hook)
    add_tool(e, "pay", "pay", "write")
    e.state = LiveSource(data)
    e.guard = Guard.load(str(e.dir), backend=e.backend, state_source=e.state)
    # make fake evaluate answer from what the hook saw
    from v5 import fact_eval
    monkeypatch.setattr(fact_eval.FactBook, "evaluate",
                        lambda self, names, ctx: (hook(names, ctx),
                                                  {n: fr(n, hook.vals[n]) for n in names})[1])
    s1, s2 = call_step(1, "pay", {"reservation_id": "R1"}, pos=0), call_step(1, "pay", {"reservation_id": "R1"}, pos=1)
    conv = FakeConv([s1, s2])
    r1 = e.guard.check(conv, s1)
    assert (r1.decision, r1.db) == ("allow", "live")
    data["reservations"]["R1"]["paid"] = True  # call 1 ran
    r2 = e.guard.check(conv, s2)
    assert r2.decision == "block"
    assert r2.reason == "rule_failed"


def test_R5_episode_two_calls_in_one_message_blocked_several_calls(monkeypatch):
    g = FakeGuard()
    eg, _, _, _ = make_episode(g, [call_step(0, 0), call_step(0, 1)], monkeypatch=monkeypatch)
    rec = eg.check(eg.new_episode(), [], MSG, 0)
    assert rec["blocked"] is True
    assert rec["decision"] == "block"
    assert rec["record"]["reason"] == "guard_error"
    assert rec["record"]["errors"] == ["several_calls"]
    assert rec["record"]["rules"] == [] and rec["record"]["facts"] == {}
    assert "one tool call" in rec["feedback_text"].lower()
    assert g.calls == []  # no rules, no facts run


def test_R5_episode_one_call_checked_as_before(monkeypatch):
    g = FakeGuard()
    eg, _, _, _ = make_episode(g, [call_step(0, 0)], monkeypatch=monkeypatch)
    rec = eg.check(eg.new_episode(), [], MSG, 0)
    assert rec["blocked"] is False
    assert len(g.calls) == 1


# ---------------- R4: nested allowed_unclear / question in the log (guard B32)
def _nested(name, qres, allowed=True, inner=()):
    from v5.fact_eval import FactResult
    return FactResult(name=name, value=True, how="allow" if allowed else "combine", fault=None,
                      parts={}, question=qres, allowed_unclear=allowed, pending=(), inner=tuple(inner))


def _outer(name, inner, value=True):
    from v5.fact_eval import FactResult
    return FactResult(name=name, value=value, how="combine", fault=None, parts={}, question=None,
                      allowed_unclear=False, pending=(), inner=tuple(inner))


def _q(qid="K7"):
    from test_guard_a import _qresult
    q = _qresult()
    return q.__class__(**{**q.__dict__, "qid": qid}) if hasattr(q, "__dict__") else q


def _book(e):
    from test_guard_a import check_book
    return check_book(e)


def test_R4_inner_allow_and_question_logged(monkeypatch, tmp_path):
    q = _q("K7")
    inner = _nested("is_x", q)
    e = make_guard(monkeypatch, tmp_path,
                   results={"a": _outer("a", [inner]), "b": fr("b", True), "c": fr("c", True)})
    rec = _book(e)
    assert rec.decision == "allow"
    assert rec.allows == [{"fact": "is_x", "qid": "K7", "value": True}]
    assert [x["qid"] for x in rec.questions] == ["K7"]
    assert "is_x" not in rec.facts and set(rec.facts) == {"a", "b", "c"}


def test_R4_nested_at_depth_logged(monkeypatch, tmp_path):
    deep = _nested("deep_q", _q("K9"))
    mid = _outer("mid", [deep])
    e = make_guard(monkeypatch, tmp_path,
                   results={"a": _outer("a", [mid]), "b": fr("b", True), "c": fr("c", True)})
    rec = _book(e)
    assert [x["fact"] for x in rec.allows] == ["deep_q"]
    assert [x["qid"] for x in rec.questions] == ["K9"]


def test_R4_same_nested_fact_from_two_atoms_logged_once(monkeypatch, tmp_path):
    q = _q("K7")
    e = make_guard(monkeypatch, tmp_path,
                   results={"a": _outer("a", [_nested("is_x", q)]),
                            "b": _outer("b", [_nested("is_x", q)]), "c": fr("c", True)})
    rec = _book(e)
    assert len(rec.allows) == 1
    assert len(rec.questions) == 1


def test_R4_no_inner_logs_nothing_extra(monkeypatch, tmp_path):
    e = make_guard(monkeypatch, tmp_path, values={"a": True, "b": True, "c": True})
    rec = _book(e)
    assert rec.allows == []
    assert rec.questions == []


def test_R4_log_only_decision_unchanged(monkeypatch, tmp_path):
    inner = _nested("is_x", _q("K7"))
    base = make_guard(monkeypatch, tmp_path, results={"a": fr("a", False), "b": fr("b", True), "c": fr("c", True)})
    d0 = _book(base).decision
    e = make_guard(monkeypatch, tmp_path / "2" if False else tmp_path,
                   results={"a": _outer("a", [inner], value=False), "b": fr("b", True), "c": fr("c", True)})
    assert _book(e).decision == d0 == "block"
