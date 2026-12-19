"""state tests, slice C: shown, events, Reader surface, misc (ST-069..ST-118).

All collaborators are fakes: inputs (DomainInputs), o (O) and the conversation.
No conversation.parse call. Skeleton dataclasses only build data.
"""
import copy
import json
from types import SimpleNamespace

import pytest

from v5 import state
from v5.conversation import Call, Conversation, Step
from v5.formula import ReadUnknown
from v5.ontology import Field, Type


# ---------------------------------------------------------------- fakes

def F(*paths):
    return [Field(p, "string") for p in paths]


RES = Type("reservation", "reservation_id", F("reservation_id", "status", "cabin"), {},
           original="reservations")
USER = Type("user", "user_id", F("user_id", "name", "payment_methods"), {}, original="users")
PAY = Type("payment", "payment_id", F("payment_id", "brand"), {},
           nested_in={"type": "user", "path": "payment_methods"})


class FakeO:
    def __init__(self, types=(RES, USER, PAY), tools=()):
        self.types = list(types)
        self.tools = list(tools)
        self._by_real = {t.original or t.name: t for t in self.tools}

    def type(self, name):
        return next((t for t in self.types if t.name == name), None)

    def tool_by_real(self, real):
        return self._by_real.get(real)

    def tool(self, name):
        return next((t for t in self.tools if t.name == name), None)


def mk_tool(name, original=None, args=()):
    return SimpleNamespace(name=name, original=original, writes=False, kind="read",
                           args=[SimpleNamespace(name=n, path=p, value_type="any") for n, p in args])


class FakeConv(Conversation):
    def __init__(self, calls):
        self.messages = []
        self.steps = []
        self._calls = list(calls)

    def executed_before(self, step):
        k = (step.index, step.pos)
        return sorted((c for c in self._calls if (c.index, c.pos) < k and c.executed),
                      key=lambda c: (c.index, c.pos))


def call(index, name="getRes", args=None, output="ok", done=True, pos=0, executed=True,
         args_error=None):
    if args is None and args_error is None:
        args = {}
    return Call(index, pos, f"c{index}_{pos}", name, args, args_error, output, executed, done)


def last_step(index=99, pos=0):
    return Step(index, pos, "reply", "respond", {"text": "hi"}, None)


class Inputs:
    def __init__(self, tables=None, has_package=True, policy_text=""):
        self.tables = tables if tables is not None else {}
        self.has_package = has_package
        self.policy_text = policy_text
        self.fresh_calls = 0
        self.run_calls = []

    def fresh_db(self):
        self.fresh_calls += 1
        return copy.deepcopy(self.tables)

    def run_tool(self, db, real, args):
        self.run_calls.append((real, args))
        return "ok"


def view(calls=(), o=None, tables=None, step=None, rebuilt=False, inputs=None):
    o = o or FakeO()
    tables = tables if tables is not None else {}
    conv = FakeConv(calls)
    step = step or last_step()
    if rebuilt:
        inputs = inputs or Inputs(tables)
        src = state.source_for(inputs, o)
    else:
        inputs = inputs or Inputs()
        src = state.source_for(inputs, o, live_env=SimpleNamespace(data=tables))
    return src.at(conv, step)


def out(obj):
    return json.dumps(obj, ensure_ascii=False)


def shown_view(*outputs, **kw):
    return view([call(i + 1, output=o) for i, o in enumerate(outputs)], **kw)


# ---------------------------------------------------------------- shown

def test_st_069_shown_basic():
    d = {"reservation_id": "R1", "status": "open"}
    v = shown_view(out(d))
    assert v.shown("reservation", "R1") == d


def test_st_070_shown_any_depth():
    d = {"reservation_id": "R1", "status": "open"}
    v = shown_view(out({"a": [{"b": {"c": [d]}}], "n": 1}))
    assert v.shown("reservation", "R1") == d


def test_st_071_extra_key_not_shown():
    v = shown_view(out({"reservation_id": "R1", "bogus": 1}))
    assert v.shown("reservation", "R1") is None
    assert v.shown_all("reservation") == []


def test_st_072_subset_of_fields_shown():
    d = {"reservation_id": "R1", "cabin": "economy"}
    v = shown_view(out(d))
    assert v.shown("reservation", "R1") == d


def test_st_073_only_id_key():
    v = shown_view(out({"reservation_id": "R1"}))
    assert v.shown("reservation", "R1") == {"reservation_id": "R1"}


def test_st_074_latest_version_wins():
    v = shown_view(out({"reservation_id": "R1", "status": "open"}),
                   out({"reservation_id": "R1", "status": "closed"}))
    assert v.shown("reservation", "R1")["status"] == "closed"
    assert len(v.shown_all("reservation")) == 1


def test_st_075_first_shown_order_kept():
    v = shown_view(out({"reservation_id": "R1", "status": "a"}),
                   out({"reservation_id": "R2", "status": "b"}),
                   out({"reservation_id": "R1", "status": "c"}))
    rows = v.shown_all("reservation")
    assert [r["reservation_id"] for r in rows] == ["R1", "R2"]
    assert rows[0]["status"] == "c"


def test_st_076_shown_all_empty():
    v = shown_view(out({"user_id": "u1"}))
    assert v.shown_all("reservation") == []


def test_st_077_shown_unknown_kind():
    v = shown_view(out({"reservation_id": "R1"}))
    with pytest.raises(ReadUnknown):
        v.shown("nosuchtype", "x")


def test_st_078_never_shown_is_none():
    v = shown_view(out({"reservation_id": "R1"}))
    assert v.shown("reservation", "R2") is None


@pytest.mark.parametrize("o", ['not json', '"hello"', '5', '', 'null', '[1, 2]'])
def test_st_079_non_dict_json_text(o):
    v = shown_view(o)
    assert v.shown_all("reservation") == []
    assert v.shown("reservation", "R1") is None


def test_st_080_non_text_output():
    v = shown_view({"reservation_id": "R1"})
    assert v.shown_all("reservation") == []


def test_st_081_two_type_match_not_shown():
    a = Type("a", "x", F("x", "y"), {})
    b = Type("b", "x", F("x", "y", "z"), {})
    v = shown_view(out({"x": "1", "y": 2}), o=FakeO(types=(a, b)))
    assert v.shown("a", "1") is None
    assert v.shown("b", "1") is None


def test_st_082_no_type_match_ignored():
    v = shown_view(out({"foo": 1, "bar": [{"baz": 2}]}))
    assert v.shown_all("reservation") == []
    assert v.shown_all("user") == []


def test_st_083_failed_call_output_shown():
    d = {"reservation_id": "R1", "status": "open"}
    v = view([call(1, output=out(d), done=False)])
    assert v.shown("reservation", "R1") == d


def test_st_084_later_calls_not_shown():
    d = {"reservation_id": "R1"}
    calls = [call(1, output=out({"reservation_id": "R0"})), call(5, output=out(d))]
    v = view(calls, step=Step(3, 0, "reply", "respond", {"text": "x"}, None))
    assert v.shown("reservation", "R0") is not None
    assert v.shown("reservation", "R1") is None


def test_st_085_shown_returns_copy():
    v = shown_view(out({"reservation_id": "R1", "status": "open"}))
    r = v.shown("reservation", "R1")
    r["status"] = "changed"
    rows = v.shown_all("reservation")
    rows[0]["status"] = "changed"
    assert v.shown("reservation", "R1")["status"] == "open"
    assert v.shown_all("reservation")[0]["status"] == "open"


# ---------------------------------------------------------------- stage0 id

@pytest.mark.parametrize("rebuilt", [False, True])
def test_st_086_record_key_served_as_id_field(rebuilt):
    tables = {"reservations": {"R1": {"status": "open"}}}
    snapshot = copy.deepcopy(tables)
    v = view(tables=tables, rebuilt=rebuilt)
    assert v.db("reservation", "R1") == {"status": "open", "reservation_id": "R1"}
    assert v.db_all("reservation") == [{"status": "open", "reservation_id": "R1"}]
    assert tables == snapshot


# ---------------------------------------------------------------- events

def test_st_087_events_all_calls_oldest_first():
    calls = [call(1, "a"), call(2, "b", done=False), call(3, "c")]
    ev = view(calls).events()
    assert [e["real"] for e in ev] == ["a", "b", "c"]
    assert [e["ok"] for e in ev] == [True, False, True]


def test_st_088_event_keys():
    ev = view([call(1, "a", args={"k": 1}, output="o")]).events()[0]
    assert set(ev) == {"tool", "real", "args", "ok", "output"}
    assert ev["output"] == "o"


def test_st_089_tool_is_o_action_name():
    o = FakeO(tools=[mk_tool("get_res", original="getRes")])
    ev = view([call(1, "getRes")], o=o).events()[0]
    assert ev["tool"] == "get_res"
    assert ev["real"] == "getRes"


def test_st_090_unknown_tool_uses_real():
    ev = view([call(1, "mystery")]).events()[0]
    assert ev["tool"] == "mystery" and ev["real"] == "mystery"


def test_st_091_args_mapped_by_path():
    o = FakeO(tools=[mk_tool("get_res", "getRes", [("b_arg", "a.b"), ("top", "t")])])
    ev = view([call(1, "getRes", args={"a": {"b": 5}, "t": "x", "extra": 1})], o=o).events()[0]
    assert ev["args"] == {"b_arg": 5, "top": "x"}


def test_st_092_ok_is_call_done():
    calls = [call(1, output="Error: nope", done=True), call(2, output={"k": 1}, done=False)]
    ev = view(calls).events()
    assert ev[0]["ok"] is True
    assert ev[1]["ok"] is False


def test_st_093_tool_filter_by_o_name():
    o = FakeO(tools=[mk_tool("get_res", "getRes")])
    v = view([call(1, "getRes"), call(2, "other")], o=o)
    assert [e["real"] for e in v.events(tool="get_res")] == ["getRes"]
    assert v.events(tool="getRes") == []
    assert [e["real"] for e in v.events("other")] == ["other"]


def test_st_094_ok_filter():
    v = view([call(1, "a"), call(2, "b", done=False), call(3, "c")])
    assert [e["real"] for e in v.events(ok=True)] == ["a", "c"]
    assert [e["real"] for e in v.events(ok=False)] == ["b"]
    assert len(v.events(ok=None)) == 3


def test_st_095_tool_and_ok():
    v = view([call(1, "a"), call(2, "a", done=False), call(3, "b")])
    assert [e["ok"] for e in v.events(tool="a", ok=True)] == [True]
    assert [e["ok"] for e in v.events(tool="a", ok=False)] == [False]


def test_st_096_unknown_tool_filter_empty():
    assert view([call(1, "a")]).events("unknown_tool") == []


def test_st_097_events_are_copies():
    v = view([call(1, "x", args={"a": {"b": 1}})])
    e = v.events()
    e[0]["args"]["a"]["b"] = 9
    e[0]["tool"] = "zzz"
    e.append({})
    again = v.events()
    assert len(again) == 1
    assert again[0]["args"] == {"a": {"b": 1}}
    assert again[0]["tool"] == "x"


def test_st_098_events_exclude_step_and_later():
    calls = [call(1, "p0", pos=0), call(1, "p1", pos=1), call(1, "p2", pos=2), call(2, "late")]
    step = Step(1, 2, "call", "p2", {}, calls[2])
    v = view(calls, step=step)
    assert [e["real"] for e in v.events()] == ["p0", "p1"]


def test_st_099_events_order_by_index_pos():
    calls = [call(3, "d"), call(1, "b", pos=1), call(1, "a", pos=0), call(2, "c")]
    assert [e["real"] for e in view(calls).events()] == ["a", "b", "c", "d"]


def test_st_100_args_none_gives_empty_args():
    ev = view([call(1, "a", args=None, args_error="bad json", done=False)]).events()
    assert len(ev) == 1
    assert ev[0]["args"] == {}


def test_st_114_unknown_real_tool_args_copied():
    src = {"k": 1}
    c = call(1, "mystery", args=src)
    ev = view([c]).events()[0]
    assert ev["tool"] == "mystery"
    assert ev["args"] == {"k": 1}
    ev["args"]["k"] = 2
    assert src == {"k": 1}


# ---------------------------------------------------------------- nested shown

def test_st_117_nested_payment_shown():
    user = {"user_id": "u1", "payment_methods": {"pm1": {"payment_id": "pm1", "brand": "visa"}}}
    v = shown_view(out(user))
    assert v.shown("user", "u1") == user
    assert v.shown("payment", "pm1") == {"payment_id": "pm1", "brand": "visa"}


def test_st_118_shown_all_unknown_kind():
    v = shown_view(out({"reservation_id": "R1"}))
    with pytest.raises(ReadUnknown):
        v.shown_all("nosuchtype")


# ---------------------------------------------------------------- misc

def test_st_109_reader_surface():
    v = view()
    for name in ("db", "db_all", "shown", "shown_all", "events"):
        assert callable(getattr(v, name))
    assert hasattr(v, "label")
    assert hasattr(v, "today")


def test_st_110_live_events_shown_ignore_live_env():
    calls = [call(1, "a", output=out({"reservation_id": "R1", "status": "open"})),
             call(2, "b", done=False)]
    live = view(calls, tables={"reservations": {"R9": {"status": "x"}}})
    reb = view(calls, tables={"reservations": {}}, rebuilt=True)
    assert live.label == "live" and reb.label == "rebuilt"
    assert live.events() == reb.events()
    assert live.shown_all("reservation") == reb.shown_all("reservation")
    assert live.shown("reservation", "R1") == {"reservation_id": "R1", "status": "open"}


def test_st_111_live_never_replays():
    inputs = Inputs()
    v = view([call(1, "a"), call(2, "b")], inputs=inputs, tables={"reservations": {}})
    v.events()
    v.shown_all("reservation")
    assert v.label == "live"
    assert inputs.run_calls == []
    assert inputs.fresh_calls == 0


def test_st_112_unicode_round_trip():
    rid = "réservation-ü"
    tables = {"reservations": {rid: {"reservation_id": rid, "status": "ouvert-é"}}}
    o = FakeO(tools=[mk_tool("get_res", "getRes", [("rid", "id")])])
    shown = {"reservation_id": rid, "status": "fermé-ß"}
    v = view([call(1, "getRes", args={"id": rid}, output=out(shown))], o=o, tables=tables)
    assert v.db("reservation", rid) == {"reservation_id": rid, "status": "ouvert-é"}
    assert v.shown("reservation", rid) == shown
    assert v.events()[0]["args"] == {"rid": rid}
