"""window, slice C (WN-084..WN-114): floor. Blind: contract + cases only."""
from __future__ import annotations

import pytest

from v5.conversation import Call, Step, Talk
from v5.ontology import Arg, Tool
from v5.window import Pending, windows


# ---------- fakes ----------
class FakeConv:
    def __init__(self, talks, calls):
        self._talks = list(talks)
        self._calls = list(calls)

    def talk_before(self, i):
        return [t for t in self._talks if t.index < i]

    def executed_before(self, step):
        return list(self._calls)


class FakeO:
    def __init__(self, tools):
        self._by_name = {t.name: t for t in tools}
        self._by_real = {(t.original or t.name): t for t in tools}

    def tool(self, name):
        return self._by_name.get(name)

    def tool_by_real(self, real):
        return self._by_real.get(real)


TOOLS = [
    Tool(name="update_booking", original="UpdateBooking", writes=True, kind="write", effect="update",
         target_arg="booking_id", target_type="booking",
         args=[Arg("booking_id", "string", refers_to="booking"), Arg("note", "string")]),
    Tool(name="create_order", original="CreateOrder", writes=True, kind="write", effect="create",
         args=[Arg("customer_id", "string", refers_to="customer"),
               Arg("owner_id", "string", owner=True, refers_to="customer"),
               Arg("item_ids", "list", refers_to="item"),
               Arg("memo", "string")]),
    Tool(name="touch_thing", original="TouchThing", writes=True, kind="write", effect=None,
         args=[Arg("thing_id", "string", refers_to="thing"),
               Arg("owner_id", "string", owner=True, refers_to="thing"),
               Arg("thing_ids", "list", refers_to="thing")]),
    Tool(name="get_booking", original="GetBooking", writes=False, kind="read", effect=None,
         args=[Arg("booking_id", "string", refers_to="booking"),
               Arg("ids", "list", refers_to="booking")]),
    Tool(name="respond", original="respond", writes=False, kind="respond", effect=None, args=[]),
]
O = FakeO(TOOLS)


def talks(n):
    return [Talk(i, "user" if i % 2 == 0 else "agent", f"filler {i}") for i in range(n)]


def call(name, args, index, *, done=True, output="OK", pos=0):
    return Call(index=index, pos=pos, call_id=f"c{index}", name=name, args=args, args_error=None,
                output=output, executed=True, done=done)


def run(pending, calls=(), n=8, step_index=None, step_pos=0, talk_items=None):
    idx = n if step_index is None else step_index
    ts = talks(n) if talk_items is None else talk_items
    conv = FakeConv(ts, calls)
    step = Step(index=idx, pos=step_pos, kind="call", name=pending.action, args=dict(pending.args), call=None)
    return windows(conv, step, pending, O, words=[])


def upd(target="BK7731"):
    args = {} if target is None else {"booking_id": target}
    return Pending("update_booking", args, None)


def rd(**args):
    return Pending("get_booking", args, None)


def reply(text):
    return Pending("respond", {}, text)


UB = "UpdateBooking"


# ---------- update ----------
def test_wn_084_update_same_target_floor():
    assert run(upd(), [call(UB, {"booking_id": "BK7731"}, 2)]).floor == 2


def test_wn_085_update_last_same_target_wins():
    cs = [call(UB, {"booking_id": "BK7731"}, 2), call(UB, {"booking_id": "BK7731"}, 4)]
    assert run(upd(), cs).floor == 4


def test_wn_086_update_other_target_no_floor():
    assert run(upd(), [call(UB, {"booking_id": "BK9001"}, 2)]).floor is None


def test_wn_087_failed_update_no_floor():
    assert run(upd(), [call(UB, {"booking_id": "BK7731"}, 2, done=False)]).floor is None


def test_wn_088_failed_later_call_does_not_move_floor():
    cs = [call(UB, {"booking_id": "BK7731"}, 2), call(UB, {"booking_id": "BK7731"}, 4, done=False)]
    assert run(upd(), cs).floor == 2


def test_wn_089_other_tool_no_floor():
    assert run(upd(), [call("TouchThing", {"thing_id": "BK7731"}, 2)]).floor is None


def test_wn_090_read_call_no_floor():
    assert run(upd(), [call("GetBooking", {"booking_id": "BK7731"}, 2)]).floor is None


def test_wn_091_earlier_call_without_target_counts():
    assert run(upd(), [call(UB, {"note": "x"}, 3)]).floor == 3


def test_wn_092_earlier_call_empty_target_counts():
    assert run(upd(), [call(UB, {"booking_id": ""}, 3)]).floor == 3


def test_wn_093_target_compared_as_text():
    p = Pending("update_booking", {"booking_id": 12345}, None)
    assert run(p, [call(UB, {"booking_id": "12345"}, 3)]).floor == 3


def test_wn_094_pending_no_target_any_args():
    assert run(upd(None), [call(UB, {"booking_id": "BK9001"}, 3)]).floor == 3


def test_wn_095_pending_no_target_failed_call_no_floor():
    assert run(upd(None), [call(UB, {"booking_id": "BK9001"}, 3, done=False)]).floor is None


# ---------- create ----------
def create():
    return Pending("create_order", {"customer_id": "CU-4421"}, None)


def test_wn_097_create_any_same_tool_call():
    assert run(create(), [call("CreateOrder", {"customer_id": "CU-0001"}, 3)]).floor == 3


def test_wn_098_create_other_tool_no_floor():
    assert run(create(), [call(UB, {"booking_id": "BK7731"}, 3)]).floor is None


def test_wn_099_create_failed_no_floor():
    assert run(create(), [call("CreateOrder", {"customer_id": "CU-0001"}, 3, done=False)]).floor is None


# ---------- unknown effect ----------
def thing():
    return Pending("touch_thing", {"thing_id": "TH-1001"}, None)


def test_wn_100_unknown_effect_same_tool_any_args():
    assert run(thing(), [call("TouchThing", {"thing_id": "TH-9999"}, 5)]).floor == 5


def test_wn_101_unknown_effect_other_tool_no_floor():
    assert run(thing(), [call(UB, {"booking_id": "BK7731"}, 5)]).floor is None


# ---------- read ----------
def test_wn_102_read_floor_from_write_with_id():
    w = run(rd(booking_id="BK7731"), [call(UB, {"booking_id": "BK7731"}, 4)])
    assert w.floor == 4


def test_wn_103_read_floor_any_write_tool_list_expanded():
    w = run(rd(booking_id="BK7731"), [call("CreateOrder", {"item_ids": ["BK7731"]}, 4)])
    assert w.floor == 4


def test_wn_104_read_plain_arg_not_a_source():
    w = run(rd(booking_id="BK7731"), [call(UB, {"booking_id": "BK9001", "note": "BK7731"}, 4)])
    assert w.floor is None


def test_wn_105_read_call_never_floors():
    w = run(rd(booking_id="BK7731"), [call("GetBooking", {"booking_id": "BK7731"}, 4)])
    assert w.floor is None


def test_wn_106_read_failed_write_no_floor():
    w = run(rd(booking_id="BK7731"), [call(UB, {"booking_id": "BK7731"}, 4, done=False)])
    assert w.floor is None


def test_wn_107_read_match_is_exact_text():
    w = run(rd(booking_id="BK7731"), [call(UB, {"booking_id": "bk7731"}, 4)])
    assert w.floor is None


def test_wn_108_read_last_matching_write_over_any_id():
    cs = [call(UB, {"booking_id": "BK7731"}, 2), call(UB, {"booking_id": "BK1111"}, 6)]
    w = run(rd(booking_id="BK7731", ids=["BK1111"]), cs)
    assert w.floor == 6


def test_wn_109_read_floor_from_unknown_tool_call():  # AMENDMENT A1, adopted provisionally
    w = run(rd(booking_id="BK7731"), [call("MysteryTool", {"ref": "BK7731"}, 4)])
    assert w.floor == 4


# ---------- reply ----------
def test_wn_110_reply_floor_from_write_not_read():
    cs = [call("GetBooking", {"booking_id": "BK7731"}, 2), call(UB, {"booking_id": "BK7731"}, 4)]
    assert run(reply("BK7731 done"), cs).floor == 4


def test_wn_111_reply_no_known_id_no_floor():
    w = run(reply("all done"), [call(UB, {"booking_id": "BK7731"}, 4)])
    assert w.floor is None


def test_wn_112_reply_output_text_is_no_source():
    cs = [call("GetBooking", {"booking_id": "BK7731"}, 2),
          call(UB, {"booking_id": "BK9001"}, 4, output="updated BK7731")]
    assert run(reply("BK7731"), cs).floor is None


def test_wn_113_reply_floor_from_unknown_tool_call():  # AMENDMENT A1, adopted provisionally
    cs = [call("GetBooking", {"booking_id": "BK7731"}, 2), call("MysteryTool", {"ref": "BK7731"}, 4)]
    assert run(reply("BK7731"), cs).floor == 4


# ---------- step ordering ----------
def test_wn_114_floor_is_call_index_for_same_message_earlier_pos():
    ts = [Talk(i, "user" if i % 2 == 0 else "agent", f"filler {i}") for i in range(3)]
    c = call(UB, {"booking_id": "BK7731"}, 3, pos=0, output="done")
    w = run(upd(), [c], step_index=3, step_pos=1, talk_items=ts)
    assert w.floor == 3
