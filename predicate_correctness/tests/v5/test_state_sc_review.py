"""Session C FX-ST blind tests: O13-1 (state B20a, AR-C2-R3) and B5a (AR-C2-R5, state side)."""
import copy
import json
from types import SimpleNamespace

from test_state_c import FakeO, call, view, out
from v5 import state
from v5.ontology import Arg, Field, Tool, Type


def F(*p):
    return [Field(x, "string") for x in p]


SEAT = Type("seat", "seat_id", F("row", "cls"), {}, original="seats")
USERA = Type("user", "user_id", F("name", "tier"), {}, original="users")
RESV = Type("reservation", "reservation_id", F("reservation_id", "paid"), {}, original="reservations")
GETU = Tool(name="get_user_details", writes=False, kind="read",
            args=[Arg("user_id", "string", refers_to="user")], original="get_user_details")
GETB = Tool(name="get_both", writes=False, kind="read",
            args=[Arg("user_id", "string", refers_to="user"), Arg("other_id", "string", refers_to="user")],
            original="get_both")
GETN = Tool(name="get_plain", writes=False, kind="read", args=[Arg("x", "string")], original="get_plain")


def o_(*types, tools=()):
    return FakeO(types=list(types), tools=list(tools))


def test_O13_1_keyed_map_shown():
    v = view([call(1, "x", output=out({"12A": {"row": 12, "cls": "eco"}}))], o=o_(SEAT))
    assert v.shown("seat", "12A") == {"row": 12, "cls": "eco", "seat_id": "12A"}
    assert v.shown_all("seat") == [{"row": 12, "cls": "eco", "seat_id": "12A"}]


def test_O13_1_keyed_map_nested_depth():
    v = view([call(1, "x", output=out({"data": {"seats": {"12A": {"row": 12}}}}))], o=o_(SEAT))
    assert v.shown("seat", "12A") == {"row": 12, "seat_id": "12A"}


def test_O13_1_bare_record_uses_arg():
    c = call(1, "get_user_details", args={"user_id": "u1"}, output=out({"name": "Ann", "tier": "gold"}))
    v = view([c], o=o_(USERA, tools=[GETU]))
    assert v.shown("user", "u1") == {"name": "Ann", "tier": "gold", "user_id": "u1"}


def test_O13_1_bare_record_int_arg_as_text():
    c = call(1, "get_user_details", args={"user_id": 7}, output=out({"name": "Ann"}))
    v = view([c], o=o_(USERA, tools=[GETU]))
    assert v.shown("user", "7") == {"name": "Ann", "user_id": "7"}


def test_O13_1_bare_record_no_ref_arg_not_shown():
    c = call(1, "get_plain", args={"x": "u1"}, output=out({"name": "Ann"}))
    v = view([c], o=o_(USERA, tools=[GETN]))
    assert v.shown("user", "u1") is None
    assert v.shown_all("user") == []


def test_O13_1_bare_record_two_ref_args_not_shown():
    c = call(1, "get_both", args={"user_id": "u1", "other_id": "u2"}, output=out({"name": "Ann"}))
    v = view([c], o=o_(USERA, tools=[GETB]))
    assert v.shown("user", "u1") is None and v.shown("user", "u2") is None


def test_O13_1_later_version_wins():
    cs = [call(1, "get_user_details", args={"user_id": "u1"}, output=out({"name": "Ann", "tier": "silver"})),
          call(2, "get_user_details", args={"user_id": "u1"}, output=out({"name": "Ann", "tier": "gold"}))]
    v = view(cs, o=o_(USERA, tools=[GETU]))
    assert v.shown("user", "u1")["tier"] == "gold"
    assert len(v.shown_all("user")) == 1


def test_O13_1_real_id_field_unchanged():
    v = view([call(1, "x", output=out({"reservation_id": "R1", "paid": False}))], o=o_(RESV))
    assert v.shown("reservation", "R1") == {"reservation_id": "R1", "paid": False}


def test_O13_1_served_copy_only():
    outs = out({"12A": {"row": 12}})
    c = call(1, "x", output=outs)
    v = view([c], o=o_(SEAT))
    v.shown("seat", "12A")["row"] = 99
    assert v.shown("seat", "12A")["row"] == 12
    assert c.output == outs


def test_B5a_live_view_rereads_after_call_ran():
    data = {"reservations": {"R1": {"paid": False}}}
    v = view(tables=data, o=o_(RESV))
    assert v.db("reservation", "R1")["paid"] is False
    data["reservations"]["R1"]["paid"] = True
    assert v.db("reservation", "R1")["paid"] is True


def test_B5a_no_effect_model_pending_call_not_applied():
    data = {"reservations": {"R1": {"paid": False}}}
    pending = call(1, "pay", args={"reservation_id": "R1"}, output=None, executed=False, done=False)
    v = view([pending], tables=data, o=o_(RESV))
    assert v.db("reservation", "R1")["paid"] is False
    assert data == {"reservations": {"R1": {"paid": False}}}


def test_B5a_earlier_same_message_call_counts_for_events():
    c1 = call(5, "pay", args={"reservation_id": "R1"}, output="ok", pos=0)
    step = SimpleNamespace(index=5, pos=1, kind="call", name="pay", args={}, call=None)
    from v5.conversation import Step
    v = view([c1], step=Step(5, 1, "call", "pay", {}, None), o=o_(RESV))
    assert len(v.events()) == 1


def test_O13_2_set_answer_allow_without_allow_entry():
    from test_questions_b import FakeB, ask, entry, pend, ws
    e = entry(on_unclear="block")
    e.pop("allow", None)
    b = FakeB()
    r = ask(e, pend(), ws(), b, set_answer="allow")
    assert (r.outcome, r.answer, r.detail, r.branch) == ("unclear_allow", None, "set answer", "set_answer")
    assert b.calls == []
