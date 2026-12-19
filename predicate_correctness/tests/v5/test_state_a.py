"""state, slice A (ST-001..ST-040): source choice, db reads, empty DB. Blind: contract + cases only."""
from __future__ import annotations

import copy
from types import SimpleNamespace

import pytest

from v5 import state
from v5.conversation import Call, Conversation, Step
from v5.envload import EnvLoadError
from v5.formula import ReadUnknown
from v5.ontology import Arg, Tool, Type


# ---------- fakes ----------
class FakeO:
    def __init__(self, types, tools=()):
        self.types = list(types)
        self._tools = {t.name: t for t in tools}

    def type(self, name):
        for t in self.types:
            if t.name == name:
                return t
        raise KeyError(name)

    def tool_by_real(self, real):
        return self._tools.get(real)


def T(name, id_field, original=None, nested_in=None):
    return Type(name=name, id_field=id_field, fields=[], foreign_keys={}, nested_in=nested_in, original=original)


RES = T("reservation", "reservation_id", original="reservations")
USER = T("user", "user_id", original="users")
PAY = T("payment", "payment_id", nested_in={"type": "user", "path": "payment_methods"})
ORDER = T("order", "order_id", original="orders")
ITEM = T("item", "item_id", nested_in={"type": "order", "path": "lines[].items"})


def make_o(*types):
    return FakeO(types or [RES, USER, PAY, ORDER, ITEM])


class FakeInputs:
    def __init__(self, data=None, has_package=True, policy_text="", run=None, fresh_raises=None):
        self.data = data if data is not None else {}
        self.has_package = has_package
        self.policy_text = policy_text
        self.fresh_calls = 0
        self.run_calls = []
        self._run = run
        self._fresh_raises = fresh_raises

    def fresh_db(self):
        self.fresh_calls += 1
        if self._fresh_raises:
            raise self._fresh_raises
        return copy.deepcopy(self.data)

    def run_tool(self, db, real, args):
        self.run_calls.append((real, args))
        if self._run:
            return self._run(db, real, args)
        return "ok"


class FakeConv(Conversation):
    def __init__(self, calls=()):
        self.messages = []
        self.steps = []
        self._calls = list(calls)

    def executed_before(self, step):
        key = (step.index, step.pos)
        return [c for c in self._calls if (c.index, c.pos) < key and c.executed]


def mk_call(index=1, pos=0, name="update_reservation", args=None, output="ok", done=True, executed=True):
    return Call(index=index, pos=pos, call_id=f"c{index}_{pos}", name=name, args=args if args is not None else {},
                args_error=None, output=output, executed=executed, done=done)


def mk_step(index=9, pos=0):
    return Step(index=index, pos=pos, kind="call", name="x", args={}, call=None)


def view_for(inputs, o=None, live_env=None, calls=()):
    o = o or make_o()
    src = state.source_for(inputs, o, live_env=live_env)
    return src.at(FakeConv(calls), mk_step())


def res_data():
    return {"reservations": {"R1": {"reservation_id": "R1", "cabin": "economy"},
                             "R2": {"reservation_id": "R2", "cabin": "business"}}}


def live_env(data):
    return SimpleNamespace(data=data)


# ---------- ST-001..ST-007 source choice ----------
def test_st_001_live_wins_never_replays():
    inputs = FakeInputs(res_data(), has_package=True)
    env = live_env(res_data())
    src = state.source_for(inputs, make_o(), live_env=env)
    assert src.label == "live"
    v = src.at(FakeConv([mk_call()]), mk_step())
    assert v.label == "live"
    assert inputs.fresh_calls == 0 and inputs.run_calls == []


def test_st_002_live_wins_over_missing_package():
    inputs = FakeInputs(has_package=False)
    src = state.source_for(inputs, make_o(), live_env=live_env(res_data()))
    assert src.label == "live"


def test_st_003_rebuilt_when_package():
    src = state.source_for(FakeInputs(res_data(), has_package=True), make_o())
    assert src.label == "rebuilt"


def test_st_004_empty_db_without_package():
    src = state.source_for(FakeInputs(has_package=False), make_o())
    assert src.label == "empty_db"


def test_st_005_state_trusts_has_package():
    def boom(*a, **k):
        raise AssertionError("must not be called")
    inputs = FakeInputs(has_package=False)
    inputs.fresh_db = boom
    inputs.run_tool = boom
    src = state.source_for(inputs, make_o())
    src.at(FakeConv([mk_call()]), mk_step())
    assert src.label == "empty_db"


def test_st_006_envload_error_propagates():
    inputs = FakeInputs(has_package=True, fresh_raises=EnvLoadError("bad"))
    with pytest.raises(EnvLoadError):
        src = state.source_for(inputs, make_o())
        v = src.at(FakeConv(), mk_step())
        v.db("reservation", "R1")


def test_st_007_live_env_without_data():
    with pytest.raises(state.StateError):
        src = state.source_for(FakeInputs(), make_o(), live_env=object())
        v = src.at(FakeConv(), mk_step())
        v.db("reservation", "R1")


# ---------- ST-008..ST-012 live reads ----------
def test_st_008_live_reads_at_call_time():
    data = res_data()
    v = view_for(FakeInputs(), live_env=live_env(data))
    data["reservations"]["R1"]["cabin"] = "first"
    assert v.db("reservation", "R1")["cabin"] == "first"


def test_st_009_live_db_all_reflects_change():
    data = res_data()
    v = view_for(FakeInputs(), live_env=live_env(data))
    data["reservations"]["R3"] = {"reservation_id": "R3"}
    assert [r["reservation_id"] for r in v.db_all("reservation")] == ["R1", "R2", "R3"]


def test_st_010_live_db_returns_copy():
    data = res_data()
    v = view_for(FakeInputs(), live_env=live_env(data))
    r = v.db("reservation", "R1")
    r["cabin"] = "hacked"
    assert data["reservations"]["R1"]["cabin"] == "economy"
    assert v.db("reservation", "R1")["cabin"] == "economy"


def test_st_011_live_db_all_returns_copies():
    data = res_data()
    v = view_for(FakeInputs(), live_env=live_env(data))
    lst = v.db_all("reservation")
    lst[0]["cabin"] = "hacked"
    lst.append({"x": 1})
    assert data == res_data()


def test_st_012_live_never_writes():
    data = res_data()
    v = view_for(FakeInputs(), live_env=live_env(data))
    before = copy.deepcopy(data)
    v.db("reservation", "R1")
    v.db("reservation", "nope")
    v.db_all("reservation")
    assert data == before


# ---------- ST-013..ST-019 table shapes ----------
def test_st_013_dict_table_db():
    v = view_for(FakeInputs(res_data()))
    assert v.db("reservation", "R1") == {"reservation_id": "R1", "cabin": "economy"}


def test_st_014_list_table_db():
    data = {"reservations": [{"reservation_id": "R1", "cabin": "a"}, {"reservation_id": "R2", "cabin": "b"}]}
    v = view_for(FakeInputs(data))
    assert v.db("reservation", "R2")["cabin"] == "b"


def test_st_015_dict_table_db_all_values_in_order():
    v = view_for(FakeInputs(res_data()))
    assert [r["reservation_id"] for r in v.db_all("reservation")] == ["R1", "R2"]


def test_st_016_list_table_db_all_in_order():
    data = {"reservations": [{"reservation_id": "R2"}, {"reservation_id": "R1"}]}
    v = view_for(FakeInputs(data))
    assert [r["reservation_id"] for r in v.db_all("reservation")] == ["R2", "R1"]


def test_st_017_original_table_used():
    data = {"reservations": {"R1": {"reservation_id": "R1", "src": "orig"}},
            "reservation": {"R1": {"reservation_id": "R1", "src": "wrong"}}}
    v = view_for(FakeInputs(data))
    assert v.db("reservation", "R1")["src"] == "orig"
    assert [r["src"] for r in v.db_all("reservation")] == ["orig"]


def test_st_018_no_original_uses_type_name():
    thing = T("thing", "thing_id")
    data = {"thing": {"t1": {"thing_id": "t1"}}, "things": {"t1": {"thing_id": "t1", "bad": 1}}}
    v = view_for(FakeInputs(data), o=make_o(thing))
    assert v.db("thing", "t1") == {"thing_id": "t1"}
    assert v.db_all("thing") == [{"thing_id": "t1"}]


def test_st_019_id_match_by_string():
    data = {"reservations": [{"reservation_id": "12", "k": "s"}, {"reservation_id": 7, "k": "i"}]}
    v = view_for(FakeInputs(data))
    assert v.db("reservation", 12)["k"] == "s"
    assert v.db("reservation", "7")["k"] == "i"


# ---------- ST-020..ST-024 missing ----------
def test_st_020_missing_id_live_none():
    v = view_for(FakeInputs(), live_env=live_env(res_data()))
    assert v.db("reservation", "ZZ") is None


def test_st_021_missing_id_rebuilt_none():
    v = view_for(FakeInputs(res_data()))
    assert v.db("reservation", "ZZ") is None


def test_st_022_unknown_kind_live():
    v = view_for(FakeInputs(), live_env=live_env(res_data()))
    with pytest.raises(ReadUnknown):
        v.db("nosuchtype", "x")


def test_st_023_unknown_kind_db_all_rebuilt():
    v = view_for(FakeInputs(res_data()))
    with pytest.raises(ReadUnknown):
        v.db_all("nosuchtype")


@pytest.mark.parametrize("mode", ["live", "rebuilt"])
@pytest.mark.parametrize("kind,args", [("reservation", ("R1",)), ("payment", ("pm_1",))])
def test_st_024_missing_table_read_unknown(mode, kind, args):
    data = {"flights": {}}  # no reservations, no users
    if mode == "live":
        v = view_for(FakeInputs(), live_env=live_env(data))
    else:
        v = view_for(FakeInputs(data))
    with pytest.raises(ReadUnknown):
        v.db(kind, *args)
    with pytest.raises(ReadUnknown):
        v.db_all(kind)


# ---------- ST-025..ST-026 rebuilt copies ----------
def test_st_025_rebuilt_db_deep_copy():
    data = {"reservations": {"R1": {"reservation_id": "R1", "pax": [{"n": "a"}]}}}
    v = view_for(FakeInputs(data))
    r = v.db("reservation", "R1")
    r["pax"][0]["n"] = "hacked"
    assert v.db("reservation", "R1")["pax"][0]["n"] == "a"


def test_st_026_rebuilt_db_all_deep_copies():
    data = {"reservations": {"R1": {"reservation_id": "R1", "pax": [{"n": "a"}]}}}
    v = view_for(FakeInputs(data))
    v.db_all("reservation")[0]["pax"][0]["n"] = "hacked"
    assert v.db_all("reservation")[0]["pax"][0]["n"] == "a"


# ---------- ST-027..ST-034 nested ----------
def users_dict_parent():
    return {"users": {"u1": {"user_id": "u1", "payment_methods": {"k1": {"payment_id": "pm_1", "t": "card"}}}}}


def test_st_027_nested_parent_dict():
    v = view_for(FakeInputs(users_dict_parent()))
    assert v.db("payment", "pm_1") == {"payment_id": "pm_1", "t": "card"}


def test_st_028_nested_parent_list():
    data = {"users": {"u1": {"user_id": "u1", "payment_methods": [{"payment_id": "pm_1", "t": "card"}]}}}
    v = view_for(FakeInputs(data))
    assert v.db("payment", "pm_1")["t"] == "card"


def test_st_029_nested_db_all_mixed_parents():
    data = {"users": {
        "u1": {"user_id": "u1", "payment_methods": [{"payment_id": "a"}, {"payment_id": "b"}]},
        "u2": {"user_id": "u2", "payment_methods": {"x": {"payment_id": "c"}, "y": {"payment_id": "d"}}},
    }}
    v = view_for(FakeInputs(data))
    assert [p["payment_id"] for p in v.db_all("payment")] == ["a", "b", "c", "d"]


def test_st_030_nested_path_with_brackets():
    data = {"orders": {
        "o1": {"order_id": "o1", "lines": [{"items": [{"item_id": "i1"}, {"item_id": "i2"}]}]},
        "o2": {"order_id": "o2", "lines": {"l1": {"items": {"k": {"item_id": "i3"}}},
                                             "l2": {"items": [{"item_id": "i4"}]}}},
    }}
    v = view_for(FakeInputs(data))
    assert [i["item_id"] for i in v.db_all("item")] == ["i1", "i2", "i3", "i4"]


def test_st_031_nested_first_match_wins():
    data = {"users": {
        "u1": {"user_id": "u1", "payment_methods": [{"payment_id": "dup", "who": "first"}]},
        "u2": {"user_id": "u2", "payment_methods": [{"payment_id": "dup", "who": "second"}]},
    }}
    v = view_for(FakeInputs(data))
    assert v.db("payment", "dup")["who"] == "first"


def test_st_032_nested_parent_lacks_path():
    data = {"users": {
        "u1": {"user_id": "u1"},
        "u2": {"user_id": "u2", "payment_methods": [{"payment_id": "a"}]},
    }}
    v = view_for(FakeInputs(data))
    assert [p["payment_id"] for p in v.db_all("payment")] == ["a"]
    assert v.db("payment", "a") is not None


def test_st_033_nested_non_dict_entry_skipped():
    data = {"users": {"u1": {"user_id": "u1", "payment_methods": ["junk", {"payment_id": "a"}, 5]}}}
    v = view_for(FakeInputs(data))
    assert v.db_all("payment") == [{"payment_id": "a"}]


def test_st_034_nested_id_str_match():
    data = {"users": {"u1": {"user_id": "u1", "payment_methods": [{"payment_id": 42, "k": 1}]}}}
    v = view_for(FakeInputs(data))
    assert v.db("payment", "42")["k"] == 1
    assert v.db("payment", 42)["k"] == 1


# ---------- ST-035..ST-040 empty_db ----------
def empty_view(calls=()):
    inputs = FakeInputs(has_package=False)
    return view_for(inputs, calls=calls), inputs


def test_st_035_empty_db_db_read_unknown():
    v, _ = empty_view()
    with pytest.raises(ReadUnknown):
        v.db("reservation", "R1")


def test_st_036_empty_db_db_all_read_unknown():
    v, _ = empty_view()
    with pytest.raises(ReadUnknown):
        v.db_all("reservation")


def test_st_037_empty_db_unknown_kind():
    v, _ = empty_view()
    with pytest.raises(ReadUnknown):
        v.db("nosuchtype", "x")


def test_st_038_empty_db_other_reads_work():
    inputs = FakeInputs(has_package=False, policy_text="The current time is 2024-05-15 15:00:00 EST.")
    calls = [mk_call(output='{"reservation_id": "R1", "cabin": "economy"}')]
    v = view_for(inputs, calls=calls)
    assert v.shown("reservation", "R1") == {"reservation_id": "R1", "cabin": "economy"}
    assert len(v.shown_all("reservation")) == 1
    assert len(v.events()) == 1
    assert v.today is not None and v.today.year == 2024


def test_st_039_empty_db_no_replay():
    v, inputs = empty_view(calls=[mk_call(), mk_call(index=2)])
    assert inputs.fresh_calls == 0 and inputs.run_calls == []


def test_st_040_empty_db_label():
    v, _ = empty_view()
    assert v.label == "empty_db"
