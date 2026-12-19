"""window, slice B (WN-050..WN-083): match ids per kind. Blind: contract + cases only."""
from __future__ import annotations

import pytest

from v5.conversation import Call, Step, Talk
from v5.ontology import Arg, Tool
from v5.window import Pending, windows


# ---------- fakes ----------
class FakeConv:
    def __init__(self, talks, calls=()):
        self._talks = list(talks)
        self._calls = list(calls)

    def talk_before(self, i):
        return [t for t in self._talks if t.index < i]

    def executed_before(self, step):
        return list(self._calls)


def _tool(name, original, kind, effect, target_arg, args, target_type=None):
    return Tool(name=name, writes=(kind == "write"), kind=kind, args=args,
                original=original, effect=effect, target_type=target_type,
                target_arg=target_arg)


TOOLS = [
    _tool("update_booking", "UpdateBooking", "write", "update", "booking_id",
          [Arg("booking_id", "string", refers_to="booking"), Arg("note", "string")],
          target_type="booking"),
    _tool("create_order", "CreateOrder", "write", "create", None,
          [Arg("customer_id", "string", refers_to="customer"),
           Arg("owner_id", "string", owner=True, refers_to="customer"),
           Arg("item_ids", "list", refers_to="item"),
           Arg("memo", "string")]),
    _tool("touch_thing", "TouchThing", "write", None, None,
          [Arg("thing_id", "string", refers_to="thing"),
           Arg("owner_id", "string", owner=True, refers_to="thing"),
           Arg("thing_ids", "list", refers_to="thing")]),
    _tool("get_booking", "GetBooking", "read", None, None,
          [Arg("booking_id", "string", refers_to="booking"),
           Arg("ids", "list", refers_to="booking")]),
    _tool("respond", "respond", "respond", None, None, []),
]


class FakeO:
    def tool(self, name):
        for t in TOOLS:
            if t.name == name:
                return t
        return None

    def tool_by_real(self, real):
        for t in TOOLS:
            if (t.original or t.name) == real:
                return t
        return None


def run(action, args=None, *, reply_text=None, calls=(), words=(), talk=None):
    talk = talk if talk is not None else [Talk(0, "user", "hi")]
    idx = 10
    conv = FakeConv(talk, calls)
    kind = "reply" if action == "respond" else "call"
    step = Step(index=idx, pos=0, kind=kind, name=action, args=args, call=None)
    pending = Pending(action, dict(args or {}), reply_text)
    return windows(conv, step, pending, FakeO(), words=list(words))


def call(real, args, *, index=2, done=True, output="out"):
    return Call(index=index, pos=0, call_id=f"c{index}", name=real, args=args,
                args_error=None, output=output, executed=True, done=done)


def ids(action, args, **kw):
    return run(action, args, **kw).match_ids


# ---------- update ----------
def test_wn_050_update_target_only():
    assert ids("update_booking", {"booking_id": "BK7731", "note": "x"}) == ("BK7731",)


def test_wn_051_update_int_to_text():
    assert ids("update_booking", {"booking_id": 12345}) == ("12345",)


def test_wn_052_update_bool_is_not_int():
    assert ids("update_booking", {"booking_id": True}) == ()


def test_wn_053_update_empty_string():
    assert ids("update_booking", {"booking_id": ""}) == ()


def test_wn_054_update_target_missing():
    assert ids("update_booking", {}) == ()


@pytest.mark.parametrize("val", [["BK7731"], 1.5, None])
def test_wn_055_update_unusable_types(val):
    assert ids("update_booking", {"booking_id": val}) == ()


def test_wn_056_update_too_short():
    assert ids("update_booking", {"booking_id": "abc"}) == ()


def test_wn_057_update_letters_only():
    assert ids("update_booking", {"booking_id": "refund"}) == ()


def test_wn_058_update_word_list():
    assert ids("update_booking", {"booking_id": "ABCDEF"}, words=["abcdef"]) == ()


# ---------- create / unknown ----------
def test_wn_059_create_skips_owner_list_plain():
    args = {"customer_id": "CU-4421", "owner_id": "CU-9999",
            "item_ids": ["IT-1111"], "memo": "MM-0001"}
    assert ids("create_order", args) == ("CU-4421",)


def test_wn_061_unknown_includes_owner_in_arg_order():
    args = {"thing_id": "TH-1001", "owner_id": "TH-2002"}
    assert ids("touch_thing", args) == ("TH-1001", "TH-2002")


def test_wn_062_unknown_skips_list_arg():
    args = {"thing_id": "TH-1001", "thing_ids": ["TH-3003"]}
    assert ids("touch_thing", args) == ("TH-1001",)


def test_wn_063_unknown_dedup():
    args = {"thing_id": "TH-1001", "owner_id": "TH-1001"}
    assert ids("touch_thing", args) == ("TH-1001",)


# ---------- read ----------
def test_wn_064_read_expands_list_in_order():
    args = {"booking_id": "BK7731", "ids": ["BK1111", "BK2222"]}
    assert ids("get_booking", args) == ("BK7731", "BK1111", "BK2222")


def test_wn_065_read_list_drops_unusable():
    args = {"ids": ["BK1111", None, True, "ab", "BK2222"]}
    assert ids("get_booking", args) == ("BK1111", "BK2222")


def test_wn_066_read_dedup():
    args = {"booking_id": "BK1111", "ids": ["BK1111", "BK1111"]}
    assert ids("get_booking", args) == ("BK1111",)


def test_wn_067_read_no_args():
    assert ids("get_booking", {}) == ()


# ---------- reply ----------
def reply(text, calls, **kw):
    return ids("respond", {}, reply_text=text, calls=calls, **kw)


def test_wn_069_reply_known_id_from_done_call():
    c = call("GetBooking", {"booking_id": "BK7731"})
    assert reply("Booking BK7731 is done", [c]) == ("BK7731",)


def test_wn_070_reply_failed_call_counts():
    c = call("GetBooking", {"booking_id": "BK7731"}, done=False)
    assert reply("Booking BK7731 is done", [c]) == ("BK7731",)


def test_wn_071_reply_plain_arg_is_no_source():
    c = call("UpdateBooking", {"booking_id": "BK9001", "note": "BK7731"})
    assert reply("Booking BK7731 is done", [c]) == ()


def test_wn_072_reply_output_is_no_source():
    c = call("GetBooking", {"booking_id": "BK9001"}, output={"id": "BK7731"})
    assert reply("Booking BK7731 is done", [c]) == ()


def test_wn_073_reply_list_value_expanded():
    c = call("GetBooking", {"ids": ["BK1111", "BK2222"]})
    assert reply("only BK2222 here", [c]) == ("BK2222",)


def test_wn_074_reply_two_ids_set_not_order():
    c1 = call("GetBooking", {"booking_id": "BK1111"}, index=2)
    c2 = call("GetBooking", {"booking_id": "BK2222"}, index=3)
    got = reply("BK2222 and BK1111", [c1, c2])
    assert set(got) == {"BK1111", "BK2222"}
    assert len(got) == 2


def test_wn_075_reply_short_known_id_filtered():
    c = call("GetBooking", {"booking_id": "ab"})
    assert reply("ab done", [c]) == ()


def test_wn_076_reply_letters_only_known_id_filtered():
    c = call("GetBooking", {"booking_id": "refund"})
    assert reply("refund done", [c]) == ()


def test_wn_077_reply_text_none():
    c = call("GetBooking", {"booking_id": "BK7731"})
    assert reply(None, [c]) == ()


def test_wn_078_reply_text_not_text():
    c = call("GetBooking", {"booking_id": "BK7731"})
    assert reply(123, [c]) == ()


def test_wn_079_reply_text_empty():
    c = call("GetBooking", {"booking_id": "BK7731"})
    assert reply("", [c]) == ()


def test_wn_080_reply_no_earlier_calls():
    assert reply("BK7731", []) == ()


def test_wn_081_reply_unknown_tool_gives_no_known_id():
    c = call("MysteryTool", {"ref": "MX-5555"})
    assert reply("see MX-5555", [c]) == ()


def test_wn_082_reply_longer_token_not_found():
    c = call("GetBooking", {"booking_id": "BK7731"})
    assert reply("BK7731x", [c]) == ()


def test_wn_083_reply_known_id_as_spelled_in_call():
    c = call("GetBooking", {"booking_id": "BK7731"})
    assert reply("bk7731 done", [c]) == ("BK7731",)
