"""guard slice D: EpisodeGuard (cases GD-110..GD-145). Fake Guard, fake Conversation, patched conversation.parse."""
from __future__ import annotations

import copy

import pytest

from v5 import conversation
from v5.conversation import Call, ConversationError, Step
from v5.guard import CheckRecord, EpisodeGuard
from v5.paid_gate import PaidCallRefused


def rec_of(step=0, decision="allow", reason=None, message=None, errors=None, tool="Book_Flight"):
    return CheckRecord(
        step=step, tool=tool, action="book", decision=decision, reason=reason,
        rules=["2"], failing_rules=["2"] if decision == "block" else [], facts={}, questions=[],
        db="live", allows=[], errors=list(errors or []), pending=[], message=message,
    )


def call_step(index, pos=0, name="Book_Flight"):
    c = Call(index=index, pos=pos, call_id=f"c{index}_{pos}", name=name, args={}, args_error=None,
             output=None, executed=False, done=False)
    return Step(index=index, pos=pos, kind="call", name=name, args={}, call=c)


def reply_step(index):
    return Step(index=index, pos=0, kind="reply", name="respond", args={"text": "hi"}, call=None)


class FakeConv:
    def __init__(self, steps):
        self.messages = []
        self.steps = list(steps)


class FakeGuard:
    """Scripted guard. `script` is a list of records/exceptions, or a callable(step)->record."""

    def __init__(self, script=None):
        self.script = script
        self.calls = []

    def check(self, conv, step, set_answers=None):
        self.calls.append((conv, step))
        s = self.script
        if callable(s):
            s = s(step)
        elif isinstance(s, list):
            s = s[len(self.calls) - 1]
        if s is None:
            s = rec_of(step=step.index)
        if isinstance(s, BaseException):
            raise s
        return s


def make(guard=None, steps=None, make_conversation=None, monkeypatch=None, parsed=None):
    """Build EpisodeGuard whose parse is a recording fake returning FakeConv(steps)."""
    guard = guard or FakeGuard()
    conv = FakeConv(steps if steps is not None else [call_step(0)])
    seen = []

    def fake_parse(messages):
        seen.append(messages)
        if isinstance(parsed, BaseException):
            raise parsed
        return conv

    if make_conversation is None:
        monkeypatch.setattr(conversation, "parse", fake_parse)
        eg = EpisodeGuard(guard)
    else:
        eg = EpisodeGuard(guard, make_conversation=fake_parse)
    return eg, guard, conv, seen


MSG = {"role": "assistant", "content": None, "tool_calls": [{"id": "c0", "function": {"name": "Book_Flight", "arguments": "{}"}}]}


def test_gd_110_new_episode_shape(monkeypatch):
    eg, *_ = make(monkeypatch=monkeypatch)
    assert eg.new_episode() == {"records": []}


def test_gd_111_episodes_are_independent(monkeypatch):
    eg, *_ = make(monkeypatch=monkeypatch)
    a, b = eg.new_episode(), eg.new_episode()
    assert a is not b
    assert a["records"] is not b["records"]


def test_gd_112_commit_one_state_leaves_other(monkeypatch):
    eg, *_ = make(monkeypatch=monkeypatch)
    a, b = eg.new_episode(), eg.new_episode()
    eg.commit(a, {"record": {"step": 0}})
    assert b["records"] == []


def test_gd_113_parse_gets_executed_plus_msg(monkeypatch):
    eg, _, _, seen = make(monkeypatch=monkeypatch)
    executed = [{"role": "user", "content": "hi"}]
    eg.check(eg.new_episode(), executed, MSG, 1)
    assert seen == [[executed[0], MSG]]


def test_gd_114_make_conversation_used(monkeypatch):
    def boom(messages):
        raise AssertionError("conversation.parse must not be used")

    monkeypatch.setattr(conversation, "parse", boom)
    eg, _, _, seen = make(steps=[call_step(1)], make_conversation=True)
    executed = [{"role": "user", "content": "hi"}]
    eg.check(eg.new_episode(), executed, MSG, 1)
    assert seen == [[executed[0], MSG]]


def test_gd_115_allow_rec(monkeypatch):
    r = rec_of(step=0)
    eg, *_ = make(FakeGuard([r]), monkeypatch=monkeypatch)
    rec = eg.check(eg.new_episode(), [], MSG, 0)
    assert rec["blocked"] is False
    assert rec["feedback_text"] == ""
    assert rec["decision"] == "allow"
    assert rec["record"] == r.to_json()


def test_gd_116_block_rec(monkeypatch):
    r = rec_of(decision="block", reason="rule_failed", message="BLOCKED by policy guardrail: rule 2 (S3, S5).")
    eg, *_ = make(FakeGuard([r]), monkeypatch=monkeypatch)
    rec = eg.check(eg.new_episode(), [], MSG, 0)
    assert rec["blocked"] is True
    assert rec["feedback_text"] == r.message
    assert rec["decision"] == "block"


def test_gd_117_second_call_checked_alone_blocks(monkeypatch):
    # R5: one call per check; call 2 is checked in its own msg.
    blk = rec_of(decision="block", reason="rule_failed", message="BLOCKED by policy guardrail: rule 2 (S3).")
    g = FakeGuard([blk])
    s2 = call_step(0, 0)
    eg, *_ = make(g, [s2], monkeypatch=monkeypatch)
    rec = eg.check(eg.new_episode(), [], MSG, 0)
    assert [s for _, s in g.calls] == [s2]
    assert rec["blocked"] is True
    assert rec["record"]["decision"] == "block"


def test_gd_118_single_call_allow(monkeypatch):
    g = FakeGuard()
    s1 = call_step(0, 0)
    eg, *_ = make(g, [s1], monkeypatch=monkeypatch)
    rec = eg.check(eg.new_episode(), [], MSG, 0)
    assert [s for _, s in g.calls] == [s1]
    assert rec["blocked"] is False


def test_gd_119_two_calls_in_one_msg_each_checked_by_pos(monkeypatch):
    # D6: no several_calls block; each call is checked on its own, picked by pos.
    g = FakeGuard()
    s0, s1 = call_step(0, 0), call_step(0, 1)
    eg, *_ = make(g, [s0, s1], monkeypatch=monkeypatch)
    st = eg.new_episode()
    r0 = eg.check(st, [], MSG, 0, pos=0)
    r1 = eg.check(st, [], MSG, 0, pos=1)
    assert [s for _, s in g.calls] == [s0, s1]
    assert r0["blocked"] is False and r1["blocked"] is False
    assert "several_calls" not in r1["record"]["errors"]


def test_gd_120_reply_step_is_checked(monkeypatch):
    g = FakeGuard()
    rs = reply_step(0)
    eg, *_ = make(g, [rs], monkeypatch=monkeypatch)
    eg.check(eg.new_episode(), [], {"role": "assistant", "content": "hi"}, 0)
    assert [s for _, s in g.calls] == [rs]
    assert g.calls[0][1].kind == "reply"
    assert g.calls[0][1].name == "respond"


def test_gd_121_zero_steps_blocks(monkeypatch):
    g = FakeGuard()
    eg, *_ = make(g, [], monkeypatch=monkeypatch)
    rec = eg.check(eg.new_episode(), [], {"role": "assistant", "content": None}, 0)
    assert rec["blocked"] is True
    assert rec["decision"] == "block"
    assert rec["record"]["reason"] == "guard_error"
    assert rec["record"]["errors"]
    assert isinstance(rec["feedback_text"], str)
    assert g.calls == []


def test_gd_122_pending_blocks_with_feedback(monkeypatch):
    r = rec_of(decision="pending", reason="pending")
    eg, *_ = make(FakeGuard([r]), monkeypatch=monkeypatch)
    rec = eg.check(eg.new_episode(), [], MSG, 0)
    assert rec["blocked"] is True
    assert "pending" in rec["feedback_text"].lower()


@pytest.mark.parametrize("exc", [ValueError("not in steps"), RuntimeError("boom")])
def test_gd_123_guard_exception_fails_closed(monkeypatch, exc):
    eg, *_ = make(FakeGuard([exc]), monkeypatch=monkeypatch)
    rec = eg.check(eg.new_episode(), [], MSG, 0)
    assert rec["blocked"] is True
    assert rec["decision"] == "block"
    assert rec["record"]["reason"] == "guard_error"
    assert any(str(exc) in e for e in rec["record"]["errors"])


def test_gd_124_paid_call_refused_propagates(monkeypatch):
    eg, *_ = make(FakeGuard([PaidCallRefused("net")]), monkeypatch=monkeypatch)
    with pytest.raises(PaidCallRefused):
        eg.check(eg.new_episode(), [], MSG, 0)


def test_gd_125_conversation_error_caught(monkeypatch):
    eg, *_ = make(monkeypatch=monkeypatch, parsed=ConversationError("bad"))
    rec = eg.check(eg.new_episode(), [], MSG, 0)
    assert rec["blocked"] is True
    assert rec["record"]["reason"] == "guard_error"


def test_gd_126_keyboard_interrupt_propagates(monkeypatch):
    eg, *_ = make(FakeGuard([KeyboardInterrupt()]), monkeypatch=monkeypatch)
    with pytest.raises(KeyboardInterrupt):
        eg.check(eg.new_episode(), [], MSG, 0)


def test_gd_127_commit_appends_record(monkeypatch):
    eg, *_ = make(monkeypatch=monkeypatch)
    st = eg.new_episode()
    rec = eg.check(st, [], MSG, 0)
    eg.commit(st, rec)
    assert st["records"] == [rec["record"]]


def test_gd_128_two_commits_store_only_record(monkeypatch):
    eg, *_ = make(monkeypatch=monkeypatch)
    st = eg.new_episode()
    r1 = {"blocked": False, "feedback_text": "", "decision": "allow", "record": {"step": 0}}
    r2 = {"blocked": False, "feedback_text": "", "decision": "allow", "record": {"step": 2}}
    eg.commit(st, r1)
    eg.commit(st, r2)
    assert st["records"] == [{"step": 0}, {"step": 2}]


def test_gd_129_check_does_not_touch_records(monkeypatch):
    eg, *_ = make(monkeypatch=monkeypatch)
    st = eg.new_episode()
    eg.check(st, [], MSG, 0)
    assert st["records"] == []


def test_gd_130_blocked_without_commit_not_in_history(monkeypatch):
    r = rec_of(decision="block", reason="rule_failed", message="BLOCKED by policy guardrail: rule 2 (S3).")
    eg, *_ = make(FakeGuard([r]), monkeypatch=monkeypatch)
    st = eg.new_episode()
    rec = eg.check(st, [], MSG, 0)
    assert rec["blocked"] is True
    assert st["records"] == []


def test_gd_131_no_cap_override(monkeypatch):
    r = rec_of(decision="block", reason="rule_failed", message="BLOCKED by policy guardrail: rule 2 (S3).")
    eg, *_ = make(FakeGuard(lambda s: r), monkeypatch=monkeypatch)
    st = eg.new_episode()
    assert [eg.check(st, [], MSG, 0)["blocked"] for _ in range(5)] == [True] * 5


def test_gd_132_step_index_is_message_index(monkeypatch):
    g = FakeGuard(lambda s: rec_of(step=s.index))
    executed = [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}, {"role": "user", "content": "c"}]
    st4 = call_step(3)
    eg, *_ = make(g, [st4], monkeypatch=monkeypatch)
    rec = eg.check(eg.new_episode(), executed, MSG, 3)
    assert [s.index for _, s in g.calls] == [3]
    assert rec["record"]["step"] == 3


def test_gd_133_executed_not_mutated(monkeypatch):
    eg, *_ = make(steps=[call_step(1)], monkeypatch=monkeypatch)
    executed = [{"role": "user", "content": "hi", "nested": {"k": [1, 2]}}]
    before = copy.deepcopy(executed)
    eg.check(eg.new_episode(), executed, MSG, 1)
    assert executed == before


def test_gd_143_executed_steps_not_rechecked(monkeypatch):
    g = FakeGuard()
    executed = [
        {"role": "assistant", "content": None, "tool_calls": []},
        {"role": "tool", "tool_call_id": "a", "content": "ok"},
        {"role": "assistant", "content": None, "tool_calls": []},
        {"role": "tool", "tool_call_id": "b", "content": "ok"},
    ]
    steps = [call_step(0), call_step(2), call_step(4)]
    eg, *_ = make(g, steps, monkeypatch=monkeypatch)
    eg.check(eg.new_episode(), executed, MSG, 4)
    assert [s for _, s in g.calls] == [steps[2]]


@pytest.mark.parametrize("reason", ["rule_failed", "unknown_tool", "guard_error"])
def test_gd_144_block_reasons_all_block(monkeypatch, reason):
    r = rec_of(decision="block", reason=reason, message=f"BLOCKED by policy guardrail: {reason}.")
    eg, *_ = make(FakeGuard([r]), monkeypatch=monkeypatch)
    rec = eg.check(eg.new_episode(), [], MSG, 0)
    assert rec["blocked"] is True
    assert rec["feedback_text"] == r.message


def test_gd_145_unknown_decision_blocks(monkeypatch):
    r = rec_of(decision="weird")
    eg, *_ = make(FakeGuard([r]), monkeypatch=monkeypatch)
    rec = eg.check(eg.new_episode(), [], MSG, 0)
    assert rec["blocked"] is True
