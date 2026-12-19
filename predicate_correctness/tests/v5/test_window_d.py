"""Slice D of window cases (WN-120..WN-152, WN-191): span, mentions, start, retry."""
import pytest

from v5.conversation import Call, Step, Talk
from v5.ontology import Arg, Tool
from v5.window import Msg, Pending, windows


# ---- fakes -----------------------------------------------------------------
def _tools():
    return [
        Tool(name="update_booking", original="UpdateBooking", writes=True, kind="write",
             effect="update", target_type="booking", target_arg="booking_id",
             args=[Arg("booking_id", "string", refers_to="booking"), Arg("note", "string")]),
        Tool(name="get_booking", original="GetBooking", writes=False, kind="read",
             args=[Arg("booking_id", "string", refers_to="booking"),
                   Arg("ids", "list", refers_to="booking")]),
        Tool(name="respond", original="respond", writes=False, kind="respond", args=[]),
    ]


class FakeO:
    def __init__(self):
        self._t = {t.name: t for t in _tools()}

    def tool(self, name):
        return self._t.get(name)

    def tool_by_real(self, real):
        for t in self._t.values():
            if (t.original or t.name) == real:
                return t
        return None


class FakeConv:
    def __init__(self, talk, calls):
        self._talk, self._calls = list(talk), list(calls)

    def talk_before(self, i):
        return [t for t in self._talk if t.index < i]

    def executed_before(self, step):
        return list(self._calls)


def talk(idxs, over=None, roles=None):
    """Alternating user (even) / agent (odd) Talks; `over` maps idx -> text; `roles` idx -> role."""
    over, roles = over or {}, roles or {}
    out = []
    for i in idxs:
        role = roles.get(i, "user" if i % 2 == 0 else "agent")
        out.append(Talk(i, role, over.get(i, "filler")))
    return out


def floor_call(k):
    return Call(index=k, pos=0, call_id="f", name="UpdateBooking",
                args={"booking_id": "BK7731"}, args_error=None, output="ok",
                executed=True, done=True)


UPD = Pending("update_booking", {"booking_id": "BK7731"}, None)


def run(tk, calls=(), pending=UPD):
    step_index = max(t.index for t in tk) + 1
    step = Step(index=step_index, pos=0, kind="call", name="UpdateBooking",
                args=None, call=None)
    return windows(FakeConv(tk, calls), step, pending, FakeO(), words=[])


def pos(w):
    return [m.pos for m in w.msgs]


M = "BK7731"


# ---- cases -----------------------------------------------------------------
def test_wn_120_start_one_before_mention():
    tk = [Talk(0, "user", "hi"), Talk(1, "agent", "ok"), Talk(2, "user", "BK7731 please")]
    w = run(tk)
    assert w.kind == "mention"
    assert pos(w.first) == [1, 2]
    assert w.first.start == 1


def test_wn_121_no_extra_before_first_message():
    tk = [Talk(0, "user", "BK7731"), Talk(1, "agent", "x"), Talk(2, "user", "y")]
    w = run(tk)
    assert pos(w.first) == [0, 1, 2]
    assert w.first.start == 0


def test_wn_122_window_runs_to_end():
    w = run(talk(range(8), {4: M}))
    assert pos(w.first) == [3, 4, 5, 6, 7]


def test_wn_123_reply_text_not_in_window():
    tk = [Talk(0, "user", "BK7731?"), Talk(1, "agent", "ok")]
    known = Call(index=0, pos=1, call_id="k", name="GetBooking", args={"booking_id": M},
                 args_error=None, output="o", executed=True, done=True)
    pend = Pending("respond", {}, "REPLY BK7731")
    w = run(tk, [known], pend)
    assert all(m.text != "REPLY BK7731" for m in w.first.msgs)
    assert w.first.msgs[-1].pos == 1


def test_wn_124_only_talk_text():
    tk = [Talk(0, "user", M), Talk(1, "agent", "ok")]
    c = Call(index=0, pos=1, call_id="k", name="GetBooking", args={"booking_id": M},
             args_error=None, output="OUT-TEXT", executed=True, done=True)
    w = run(tk, [c])
    texts = {t.text for t in tk}
    assert w.first.msgs
    assert all(m.text in texts for m in w.first.msgs)


def test_wn_125_non_user_agent_roles_dropped():
    tk = [Talk(0, "user", M), Talk(1, "system", "sys BK7731"), Talk(2, "tool", "tool BK7731"),
          Talk(3, "agent", "ok"), Talk(4, "user", "later")]
    w = run(tk)
    assert w.first.msgs
    assert not {1, 2} & set(pos(w.first))
    # fallback path: no usable target, so no match ids
    w2 = run(tk, pending=Pending("update_booking", {}, None))
    assert w2.kind == "fallback"
    assert not {1, 2} & set(pos(w2.first))


def test_wn_126_msg_fields():
    w = run([Talk(0, "user", "BK7731")])
    assert w.first.msgs[0] == Msg(speaker="user", text="BK7731", pos=0)


def test_wn_127_extra_is_previous_talk_item():
    tk = [Talk(0, "user", "f"), Talk(2, "agent", "f"), Talk(5, "user", M)]
    w = run(tk)
    assert pos(w.first) == [2, 5]


def test_wn_128_mention_outside_span_falls_back():
    w = run(talk(range(10), {0: M}))
    assert w.kind == "fallback"


def test_wn_129_extra_may_lie_outside_span():
    w = run(talk(range(10), {2: M}))
    assert pos(w.first) == list(range(1, 10))


def test_wn_131_mention_at_second_message():
    w = run(talk(range(9), {1: M}, {1: "user"}))
    assert pos(w.first) == list(range(0, 9))


def test_wn_132_extra_not_at_floor():
    w = run(talk(range(10), {4: M}), [floor_call(3)])
    assert pos(w.first) == [4, 5, 6, 7, 8, 9]
    assert w.first.start == 4


def test_wn_133_extra_after_floor_allowed():
    tk = talk([0, 1, 2, 4, 5, 6, 7, 8, 9], {5: M}, {5: "user"})
    w = run(tk, [floor_call(3)])
    assert pos(w.first) == [4, 5, 6, 7, 8, 9]


def test_wn_134_mention_before_floor_not_seen():
    w = run(talk(range(8), {2: M}), [floor_call(3)])
    assert w.kind == "fallback"
    assert all(p > 3 for p in pos(w.first))


def test_wn_135_mention_before_span_after_floor():
    w = run(talk(range(15), {5: M}, {5: "user"}), [floor_call(3)])
    assert w.kind == "fallback"


def test_wn_136_agent_counted_when_user_after():
    w = run(talk(range(8), {5: M}))
    assert w.kind == "mention"
    assert pos(w.first) == [4, 5, 6, 7]


def test_wn_137_agent_last_not_counted():
    tk = [Talk(0, "user", "f"), Talk(1, "agent", "f"), Talk(2, "user", "f"),
          Talk(3, "agent", M)]
    assert run(tk).kind == "fallback"


def test_wn_139_agent_no_user_after():
    tk = [Talk(0, "user", "f"), Talk(1, "agent", M), Talk(2, "agent", "ok")]
    assert run(tk).kind == "fallback"


def test_wn_140_agent_trailing_mention_ignored_for_retry():
    w = run(talk(range(7), {2: M, 6: M}, {6: "agent"}))
    assert w.first.start == 1
    assert w.retry is None


def test_wn_141_latest_user_mention_is_start():
    w = run(talk(range(7), {2: M, 5: M}, {5: "user"}))
    assert w.first.start == 4


def test_wn_142_retry_from_earliest_mention():
    w = run(talk(range(7), {2: M, 5: M}, {5: "user"}))
    assert w.retry is not None
    assert w.retry.start == 1
    assert pos(w.retry) == [1, 2, 3, 4, 5, 6]


def test_wn_143_adjacent_mentions():
    tk = [Talk(0, "user", "hi"), Talk(1, "user", M), Talk(2, "user", "BK7731 again")]
    w = run(tk)
    assert pos(w.first) == [1, 2]
    assert pos(w.retry) == [0, 1, 2]


def test_wn_144_same_start_no_retry():
    tk = [Talk(0, "user", M), Talk(1, "user", M), Talk(2, "agent", "f")]
    w = run(tk)
    assert w.first.start == 0
    assert w.retry is None


def test_wn_145_retry_start_equal_after_floor_cut():
    w = run(talk(range(8), {4: M, 5: M}, {5: "user"}), [floor_call(3)])
    assert w.first.start == 4
    assert w.retry is None


def test_wn_146_single_mention_no_retry():
    w = run(talk(range(5), {2: M}))
    assert w.kind == "mention"
    assert w.retry is None


def test_wn_148_read_ids_start_and_retry():
    pend = Pending("get_booking", {"booking_id": M, "ids": ["BK9001"]}, None)
    w = run(talk(range(8), {2: M, 6: "BK9001"}), pending=pend)
    assert w.first.start == 5
    assert w.retry.start == 1


@pytest.mark.parametrize("text", ["is #BK7731 ok", "(BK7731)"])
def test_wn_149_punctuation_around_id_counts(text):
    w = run(talk(range(4), {2: text}))
    assert w.kind == "mention"


def test_wn_150_partial_tokens_do_not_count():
    w = run(talk(range(4), {2: "BK7731a and a_BK7731"}))
    assert w.kind == "fallback"


def test_wn_151_case_ignored():
    w = run(talk(range(4), {2: "bk7731 please"}))
    assert w.kind == "mention"


def test_wn_152_short_id_filtered_gives_fallback():
    pend = Pending("update_booking", {"booking_id": "AB1"}, None)
    w = run(talk(range(4), {2: "AB1"}), pending=pend)
    assert w.match_ids == ()
    assert w.kind == "fallback"


def test_wn_191_same_message_agent_talk_cut():
    w = run(talk(range(8), {6: M}), [floor_call(5)])
    assert pos(w.first) == [6, 7]
    assert 5 not in pos(w.first)
    if w.retry is not None:
        assert 5 not in pos(w.retry)
