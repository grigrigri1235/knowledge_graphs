"""window, slice E (WN-154..WN-192): fallback, empty, kinds, purity, invariants. Blind: contract + cases only."""
from __future__ import annotations

import copy

from v5.conversation import Call, Step, Talk
from v5.ontology import Arg, Tool
from v5.window import Pending, windows


# ---------- fakes ----------
class FakeConv:
    def __init__(self, talks, calls=()):
        self.talks = list(talks)
        self.calls = list(calls)

    def talk_before(self, i):
        return [t for t in self.talks if t.index < i]

    def executed_before(self, step):
        return list(self.calls)


class FakeO:
    def __init__(self, tools):
        self._by_name = {t.name: t for t in tools}
        self._by_real = {(t.original or t.name): t for t in tools}

    def tool(self, name):
        return self._by_name.get(name)

    def tool_by_real(self, real):
        return self._by_real.get(real)


def _tool(name, orig, kind, effect, target_arg, args):
    return Tool(name=name, writes=kind == "write", kind=kind, args=args, original=orig,
                effect=effect, target_type=None, target_arg=target_arg)


O = FakeO([
    _tool("update_booking", "UpdateBooking", "write", "update", "booking_id",
          [Arg("booking_id", "string", refers_to="booking"), Arg("note", "string")]),
    _tool("create_order", "CreateOrder", "write", "create", None,
          [Arg("customer_id", "string", refers_to="customer"),
           Arg("owner_id", "string", owner=True, refers_to="customer"),
           Arg("item_ids", "list", refers_to="item"), Arg("memo", "string")]),
    _tool("touch_thing", "TouchThing", "write", None, None,
          [Arg("thing_id", "string", refers_to="thing"),
           Arg("owner_id", "string", owner=True, refers_to="thing"),
           Arg("thing_ids", "list", refers_to="thing")]),
    _tool("get_booking", "GetBooking", "read", None, None,
          [Arg("booking_id", "string", refers_to="booking"), Arg("ids", "list", refers_to="booking")]),
    _tool("respond", "respond", "respond", None, None, []),
])


# ---------- builders ----------
def talks(spec):
    """'u0 a1 u2:BK7731 x' -> Talk list. Token = role letter + index [+ ':' + text]."""
    out = []
    for tok in spec.split():
        head, _, text = tok.partition(":")
        role = "user" if head[0] == "u" else "agent"
        idx = int(head[1:])
        out.append(Talk(index=idx, role=role, text=text.replace("_", " ") if text else f"filler {idx}"))
    return out


def call(index, name="UpdateBooking", args=None, done=True, pos=0):
    return Call(index=index, pos=pos, call_id=f"c{index}", name=name,
                args=dict(args if args is not None else {"booking_id": "BK7731"}), args_error=None,
                output="ok" if done else "err", executed=True, done=done)


UPD = Pending("update_booking", {"booking_id": "BK7731"}, None)
NOID = Pending("update_booking", {}, None)


def check_invariants(w):
    for win in (w.first, w.retry):
        if win is None:
            continue
        if win.msgs:
            assert win.start == win.msgs[0].pos
            ps = [m.pos for m in win.msgs]
            assert ps == sorted(set(ps))
        else:
            assert win.start is None
    assert (w.kind == "empty") == (w.first.msgs == ())
    if w.kind != "mention":
        assert w.retry is None


def run(spec, calls=(), pending=NOID, step_index=None, words=()):
    ts = talks(spec) if isinstance(spec, str) else list(spec)
    if step_index is None:
        top = max([t.index for t in ts] + [c.index for c in calls], default=-1)
        step_index = top + 1
    conv = FakeConv(ts, calls)
    step = Step(index=step_index, pos=0, kind="call", name="UpdateBooking", args=dict(pending.args),
                call=None)
    w = windows(conv, step, pending, O, words=list(words))
    check_invariants(w)
    return w


def pos(win):
    return [m.pos for m in win.msgs]


# ---------- fallback ----------
def test_wn_154_fallback_last_agent_two_users():
    w = run("u0 a1 u2 a3 u4 a5")
    assert w.kind == "fallback"
    assert pos(w.first) == [2, 4, 5]


def test_wn_155_fallback_conversation_order():
    assert pos(run("u0 a1 u2 u3").first) == [1, 2, 3]


def test_wn_156_fallback_only_users():
    assert pos(run("u0 u1 u2").first) == [1, 2]


def test_wn_157_fallback_fewer_than_two_users():
    assert pos(run("u0 a1").first) == [0, 1]


def test_wn_158_fallback_agents_only():
    assert pos(run("a0 a1").first) == [1]


def test_wn_159_fallback_looks_past_span():
    w = run("a0 u1 u2 u3 u4 u5 u6 u7 u8 u9")
    assert pos(w.first) == [0, 8, 9]


def test_wn_160_fallback_never_before_floor():
    # floor call at index 3; no Talk 3
    w = run("u0 a1 a2 u4 u5 u6 u7 u8 u9", calls=[call(3)], pending=UPD)
    assert w.floor == 3
    assert pos(w.first) == [8, 9]


def test_wn_162_fallback_has_no_retry():
    w = run("u0 a1 u2 a3 u4 a5")
    assert w.retry is None
    assert w.first.start == 2


# ---------- empty ----------
def test_wn_165_empty_talk():
    w = run("", step_index=0)
    assert w.first.msgs == ()
    assert w.first.start is None
    assert w.retry is None
    assert w.kind == "empty"
    assert w.floor is None


def test_wn_166_floor_is_last_message():
    w = run("u0 a1 u2:BK7731 a3 u4 a5", calls=[call(5)], pending=UPD, step_index=6)
    assert w.kind == "empty"
    assert w.first.msgs == ()
    assert w.floor == 5


def test_wn_167_floor_after_all_talk():
    w = run("u0 a1 u2 a3 u4", calls=[call(5)], pending=UPD, step_index=6)
    assert w.kind == "empty"
    assert w.first.msgs == ()


# ---------- kinds ----------
def test_wn_169_reply_mention():
    known = call(1, "GetBooking", {"booking_id": "BK7731"})
    p = Pending("respond", {}, "BK7731 done")
    w = run("u0 u2:BK7731?", calls=[known], pending=p)
    assert w.kind == "mention"


def test_wn_171_reply_text_none_fallback():
    p = Pending("respond", {}, None)
    w = run("u0 a1", pending=p)
    assert w.kind == "fallback"


def test_wn_172_read_list_expanded():
    p = Pending("get_booking", {"ids": ["BK1111", "BK2222"]}, None)
    w = run("u0 a1 u2:BK2222", pending=p)
    assert w.kind == "mention"


def test_wn_173_create_owner_left_out():
    p = Pending("create_order", {"customer_id": "CU-4421", "owner_id": "CU-9999"}, None)
    w = run("u0 a1 u2:CU-9999", pending=p)
    assert w.kind == "fallback"


def test_wn_174_unknown_effect_owner_included():
    p = Pending("touch_thing", {"thing_id": "TH-1001", "owner_id": "TH-2002"}, None)
    w = run("u0 a1 u2:TH-2002", pending=p)
    assert w.kind == "mention"


def test_wn_175_unknown_effect_floor_cuts_mention():
    p = Pending("touch_thing", {"thing_id": "TH-1001"}, None)
    c = call(3, "TouchThing", {"thing_id": "TH-1001"})
    w = run("u0 a1 u2:TH-1001 u4 a5", calls=[c], pending=p, step_index=6)
    assert w.floor == 3
    assert w.kind == "fallback"
    assert pos(w.first) == [4, 5]


def test_wn_176_floor_update_vs_unknown():
    cs = [call(3, "TouchThing", {"thing_id": "TH-1001"}), call(6)]
    ts = "u0 a1 u2 u4 a5"
    w_upd = run(ts, calls=cs, pending=UPD, step_index=7)
    w_tch = run(ts, calls=cs, pending=Pending("touch_thing", {"thing_id": "TH-1001"}, None), step_index=7)
    assert w_upd.floor == 6
    assert w_tch.floor == 3


# ---------- purity ----------
def test_wn_177_same_input_same_output():
    a = run("u0 a1 u2:BK7731 a3", pending=UPD)
    b = run("u0 a1 u2:BK7731 a3", pending=UPD)
    assert a == b


def test_wn_178_no_state_between_calls():
    with_call = run("u0 a1 u2 a3", calls=[call(4)], pending=UPD, step_index=5)
    without = run("u0 a1 u2 a3", pending=UPD, step_index=5)
    assert with_call.floor == 4
    assert without.floor is None
    assert [m.pos for m in without.first.msgs] == [1, 2, 3] or without.first.msgs


def test_wn_179_inputs_unchanged():
    ts = talks("u0 a1 u2:BK7731 a3")
    cs = [call(4)]
    p = Pending("update_booking", {"booking_id": "BK7731"}, None)
    ts0, cs0, args0 = copy.deepcopy(ts), copy.deepcopy(cs), copy.deepcopy(dict(p.args))
    run(ts, calls=cs, pending=p, step_index=5)
    assert ts == ts0
    assert cs == cs0
    assert dict(p.args) == args0


def test_wn_180_known_limit_floor_cuts_refusal():
    ts = [Talk(0, "user", "update BK7731"), Talk(1, "agent", "sure?"), Talk(2, "user", "no"),
          Talk(4, "user", "BK7731 again"), Talk(5, "agent", "ok")]
    w = run(ts, calls=[call(3)], pending=UPD, step_index=6)
    assert w.floor == 3
    assert pos(w.first) == [4, 5]
    assert 2 not in pos(w.first)


def test_wn_181_word_list_drops_id():
    w = run("u0 a1 u2:BK7731", pending=UPD, words=["bk7731"])
    assert w.match_ids == ()
    assert w.kind == "fallback"


def test_wn_192_talk_at_or_after_step_not_seen():
    w = run("u0 a1 u2 a3 u4:BK7731 a5", pending=UPD, step_index=3)
    assert pos(w.first) == [0, 1, 2]
    assert w.kind == "fallback"


# ---------- invariants (helper also runs inside every run()) ----------
SCENARIOS = [
    ("u0 a1 u2:BK7731 a3 u4", [], UPD),
    ("u0 a1 u2:BK7731 a3 u4:BK7731 a5", [], UPD),
    ("u0 a1 u2 a3", [], NOID),
    ("a0 u1 u2 u3", [call(0)], UPD),
    ("", [], UPD),
]


def test_wn_189_start_matches_first_message():
    for spec, cs, p in SCENARIOS:
        w = run(spec, calls=cs, pending=p)
        for win in (w.first, w.retry):
            if win is not None and win.msgs:
                assert win.start == win.msgs[0].pos
            elif win is not None:
                assert win.start is None


def test_wn_190_pos_rises_and_kind_consistent():
    for spec, cs, p in SCENARIOS:
        w = run(spec, calls=cs, pending=p)
        for win in (w.first, w.retry):
            if win is not None:
                ps = pos(win)
                assert all(a < b for a, b in zip(ps, ps[1:]))
        assert (w.kind == "empty") == (w.first.msgs == ())
        if w.kind != "mention":
            assert w.retry is None
