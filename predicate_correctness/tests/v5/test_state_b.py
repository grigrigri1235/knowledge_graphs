"""Slice B of state cases (ST-041..ST-068, ST-101..ST-108, ST-113, ST-115, ST-116).

Fakes: inputs, O, Conversation. conversation.parse and skeleton methods of other modules are never called.
"""
import copy
from datetime import datetime
from types import SimpleNamespace

import pytest

from v5.conversation import Call, Conversation, Step
from v5.formula import ReadUnknown
from v5.ontology import Field, Type
from v5.state import StateError, source_for

START = {
    "reservations": {
        "R1": {"reservation_id": "R1", "status": "open"},
        "R2": {"reservation_id": "R2", "status": "open"},
    },
}


class FakeO:
    def __init__(self):
        self.types = [Type(name="reservation", id_field="reservation_id",
                           fields=[Field("reservation_id", "str"), Field("status", "str")],
                           foreign_keys={}, original="reservations")]

    def type(self, name):
        for t in self.types:
            if t.name == name:
                return t
        return None

    def tool_by_real(self, real):
        return None


class FakeInputs:
    def __init__(self, has_package=True, policy_text="", start=None):
        self.has_package = has_package
        self.policy_text = policy_text
        self.start = start if start is not None else START
        self.fresh_count = 0
        self.runs = []  # (real, args) in order
        self.fail_on = set()

    def fresh_db(self):
        self.fresh_count += 1
        return copy.deepcopy(self.start)

    def run_tool(self, db, real, args):
        if args is None:
            raise AssertionError("run_tool called with None args")
        self.runs.append((real, copy.deepcopy(args)))
        if real in self.fail_on:
            raise ValueError("boom " + real)
        rid = args.get("id")
        if real == "cancel":
            db["reservations"][rid]["status"] = "cancelled"
        elif real == "close":
            db["reservations"][rid]["status"] = "closed"
        elif real == "half_error":
            db["reservations"][rid]["status"] = "half"
            return "Error: nope"
        return "ok"


class FakeConv(Conversation):
    def __init__(self, calls):
        self.messages = []
        self.calls = list(calls)
        self.steps = []

    def executed_before(self, step):
        key = (step.index, step.pos)
        return [c for c in self.calls if (c.index, c.pos) < key and c.executed]


def call(index, pos, name, args, output="ok", done=True, executed=True):
    return Call(index=index, pos=pos, call_id=f"c{index}_{pos}", name=name, args=args,
                args_error=None if args is not None else "bad json", output=output,
                executed=executed, done=done)


def step(index, pos=0, kind="reply"):
    return Step(index=index, pos=pos, kind=kind, name="", args=None, call=None)


def rebuilt(inputs=None):
    inputs = inputs or FakeInputs()
    return inputs, source_for(inputs, FakeO())


def status(view, rid):
    return view.db("reservation", rid)["status"]


def fresh_replay_statuses(calls, at_step):
    inp = FakeInputs()
    v = source_for(inp, FakeO()).at(FakeConv(calls), at_step)
    return {r["reservation_id"]: r["status"] for r in v.db_all("reservation")}


# ---- replay ----

def test_st_041_replay_applies_env_change():
    inp, src = rebuilt()
    v = src.at(FakeConv([call(2, 0, "cancel", {"id": "R1"})]), step(4))
    assert status(v, "R1") == "cancelled"
    assert status(v, "R2") == "open"


def test_st_042_call_not_before_itself():
    inp, src = rebuilt()
    c = call(2, 0, "cancel", {"id": "R1"})
    v = src.at(FakeConv([c]), step(2, 0, "call"))
    assert status(v, "R1") == "open"
    assert inp.runs == []


def test_st_043_no_calls_start_data():
    inp, src = rebuilt()
    v = src.at(FakeConv([]), step(1))
    assert v.label == "rebuilt"
    assert {r["reservation_id"]: r["status"] for r in v.db_all("reservation")} == {"R1": "open", "R2": "open"}


def test_st_044_step_before_every_call():
    inp, src = rebuilt()
    v = src.at(FakeConv([call(2, 0, "cancel", {"id": "R1"})]), step(1))
    assert v.db("reservation", "R1") == START["reservations"]["R1"]
    assert inp.runs == []


def test_st_045_same_message_lower_pos_replayed():
    inp, src = rebuilt()
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"}), call(2, 1, "cancel", {"id": "R2"})])
    v = src.at(conv, step(2, 1, "call"))
    assert status(v, "R1") == "cancelled"
    assert status(v, "R2") == "open"


def test_st_046_same_message_step_pos0_none_replayed():
    inp, src = rebuilt()
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"}), call(2, 1, "cancel", {"id": "R2"})])
    v = src.at(conv, step(2, 0, "call"))
    assert status(v, "R1") == "open"
    assert inp.runs == []


def test_st_047_replay_in_order():
    inp, src = rebuilt()
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"}), call(3, 0, "close", {"id": "R2"}),
                     call(4, 0, "cancel", {"id": "R2"})])
    src.at(conv, step(9))
    assert [r[0] for r in inp.runs] == ["cancel", "close", "cancel"]
    assert [r[1]["id"] for r in inp.runs] == ["R1", "R2", "R2"]


def test_st_048_not_done_call_skipped():
    inp, src = rebuilt()
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"}),
                     call(3, 0, "close", {"id": "R2"}, output="Error: no", done=False),
                     call(4, 0, "cancel", {"id": "R2"})])
    v = src.at(conv, step(9))
    assert [r[0] for r in inp.runs] == ["cancel", "cancel"]
    assert status(v, "R2") == "cancelled"


def test_st_049_dict_output_done_replayed():
    inp, src = rebuilt()
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"}, output={"a": 1}, done=True)])
    v = src.at(conv, step(5))
    assert status(v, "R1") == "cancelled"


def test_st_050_no_output_not_replayed():
    inp, src = rebuilt()
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"}, output=None, done=False, executed=False)])
    v = src.at(conv, step(5))
    assert status(v, "R1") == "open"
    assert inp.runs == []


def test_st_051_real_name_and_args():
    inp, src = rebuilt()
    args = {"id": "R2", "extra": [1, {"k": "v"}]}
    src.at(FakeConv([call(2, 0, "cancel", args)]), step(5))
    assert inp.runs == [("cancel", args)]


def test_st_052_saved_output_not_compared():
    inp, src = rebuilt()
    v = src.at(FakeConv([call(2, 0, "cancel", {"id": "R1"}, output="totally different")]), step(5))
    assert status(v, "R1") == "cancelled"


def test_st_053_error_text_from_run_tool_kept():
    inp, src = rebuilt()
    v = src.at(FakeConv([call(2, 0, "half_error", {"id": "R1"})]), step(5))
    assert status(v, "R1") == "half"


def test_st_054_run_tool_raises_state_error():
    inp = FakeInputs()
    inp.fail_on = {"close"}
    src = source_for(inp, FakeO())
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"}), call(3, 0, "close", {"id": "R2"})])
    with pytest.raises(StateError) as e:
        src.at(conv, step(6))
    msg = str(e.value)
    assert "close" in msg
    assert "3" in msg


def test_st_055_no_partial_view():
    inp = FakeInputs()
    inp.fail_on = {"close"}
    src = source_for(inp, FakeO())
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"}), call(3, 0, "close", {"id": "R2"})])
    got = None
    with pytest.raises(StateError):
        got = src.at(conv, step(6))
    assert got is None


def test_st_056_args_none_raises_state_error():
    inp, src = rebuilt()
    conv = FakeConv([call(2, 0, "cancel", None, output="ok", done=True)])
    with pytest.raises(StateError):
        src.at(conv, step(5))
    assert inp.runs == []


# ---- cache ----

def test_st_057_same_step_twice_cached():
    inp, src = rebuilt()
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"})])
    src.at(conv, step(5))
    fc, nr = inp.fresh_count, len(inp.runs)
    v = src.at(conv, step(5))
    assert (inp.fresh_count, len(inp.runs)) == (fc, nr)
    assert status(v, "R1") == "cancelled"


def test_st_058_extend_replays_only_new_call():
    inp, src = rebuilt()
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"}), call(4, 0, "cancel", {"id": "R2"})])
    src.at(conv, step(3))
    assert len(inp.runs) == 1
    v = src.at(conv, step(6))
    assert inp.fresh_count == 1
    assert [r[1]["id"] for r in inp.runs] == ["R1", "R2"]
    assert status(v, "R2") == "cancelled"


def test_st_059_extended_equals_fresh_replay():
    calls = [call(2, 0, "cancel", {"id": "R1"}), call(4, 0, "close", {"id": "R2"}),
             call(6, 0, "close", {"id": "R1"})]
    inp, src = rebuilt()
    conv = FakeConv(calls)
    src.at(conv, step(3))
    src.at(conv, step(5))
    v = src.at(conv, step(8))
    got = {r["reservation_id"]: r["status"] for r in v.db_all("reservation")}
    assert got == fresh_replay_statuses(calls, step(8)) == {"R1": "closed", "R2": "closed"}


def test_st_060_fewer_calls_drops_cache():
    calls = [call(2, 0, "cancel", {"id": "R1"}), call(4, 0, "cancel", {"id": "R2"})]
    inp, src = rebuilt()
    conv = FakeConv(calls)
    src.at(conv, step(6))
    assert inp.fresh_count == 1
    v = src.at(conv, step(3))
    assert inp.fresh_count == 2
    assert status(v, "R1") == "cancelled"
    assert status(v, "R2") == "open"


def test_st_061_args_differ_restarts():
    inp, src = rebuilt()
    src.at(FakeConv([call(2, 0, "cancel", {"id": "R1"})]), step(5))
    conv2 = FakeConv([call(2, 0, "cancel", {"id": "R2"}), call(3, 0, "cancel", {"id": "R1"})])
    v = src.at(conv2, step(5))
    assert inp.fresh_count == 2
    assert status(v, "R1") == "cancelled"
    assert status(v, "R2") == "cancelled"


def test_st_062_name_differs_restarts():
    inp, src = rebuilt()
    src.at(FakeConv([call(2, 0, "cancel", {"id": "R1"})]), step(5))
    conv2 = FakeConv([call(2, 0, "close", {"id": "R1"}), call(3, 0, "cancel", {"id": "R2"})])
    v = src.at(conv2, step(5))
    assert inp.fresh_count == 2
    assert status(v, "R1") == "closed"
    assert status(v, "R2") == "cancelled"


def test_st_063_sources_share_no_cache():
    inp = FakeInputs()
    o = FakeO()
    s1, s2 = source_for(inp, o), source_for(inp, o)
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"})])
    s1.at(conv, step(5))
    assert inp.fresh_count == 1
    s2.at(conv, step(5))
    assert inp.fresh_count == 2


# ---- stale view ----

def test_st_064_old_view_stale_db_and_db_all():
    inp, src = rebuilt()
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"})])
    old = src.at(conv, step(3))
    src.at(conv, step(5))
    with pytest.raises(StateError, match="stale view"):
        old.db("reservation", "R1")
    with pytest.raises(StateError, match="stale view"):
        old.db_all("reservation")


def test_st_065_old_view_stale_other_reads():
    inp, src = rebuilt()
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"})])
    old = src.at(conv, step(3))
    src.at(conv, step(5))
    for fn in (lambda: old.shown("reservation", "R1"), lambda: old.shown_all("reservation"),
               lambda: old.events()):
        with pytest.raises(StateError, match="stale view"):
            fn()


def test_st_066_latest_view_stays_valid():
    inp, src = rebuilt()
    conv = FakeConv([call(2, 0, "cancel", {"id": "R1"})])
    src.at(conv, step(3))
    v = src.at(conv, step(5))
    for _ in range(3):
        assert status(v, "R1") == "cancelled"
        assert len(v.db_all("reservation")) == 2
        v.shown_all("reservation")
        v.events()


def test_st_067_live_view_stale():
    env = SimpleNamespace(data=copy.deepcopy(START))
    src = source_for(FakeInputs(), FakeO(), live_env=env)
    conv = FakeConv([])
    old = src.at(conv, step(3))
    src.at(conv, step(5))
    with pytest.raises(StateError, match="stale view"):
        old.db("reservation", "R1")


def test_st_068_empty_db_stale_beats_read_unknown():
    src = source_for(FakeInputs(has_package=False), FakeO())
    conv = FakeConv([])
    old = src.at(conv, step(3))
    src.at(conv, step(5))
    with pytest.raises(StateError) as e:
        old.db("reservation", "R1")
    assert not isinstance(e.value, ReadUnknown)


def test_st_113_other_conversation_does_not_stale_view():
    inp, src = rebuilt()
    convA = FakeConv([call(2, 0, "cancel", {"id": "R1"})])
    convB = FakeConv([call(2, 0, "close", {"id": "R2"})])
    v1 = src.at(convA, step(5))
    src.at(convB, step(5))
    assert status(v1, "R1") == "cancelled"
    assert status(v1, "R2") == "open"


def test_st_115_prefix_reuse_across_conversation_objects():
    inp, src = rebuilt()
    c1 = call(2, 0, "cancel", {"id": "R1"})
    src.at(FakeConv([c1]), step(5))
    conv2 = FakeConv([call(2, 0, "cancel", {"id": "R1"}), call(4, 0, "cancel", {"id": "R2"})])
    v = src.at(conv2, step(6))
    assert inp.fresh_count == 1
    assert [r[1]["id"] for r in inp.runs] == ["R1", "R2"]
    assert status(v, "R2") == "cancelled"


def test_st_116_outputs_not_compared_for_prefix():
    inp, src = rebuilt()
    src.at(FakeConv([call(2, 0, "cancel", {"id": "R1"}, output="first")]), step(5))
    conv2 = FakeConv([call(2, 0, "cancel", {"id": "R1"}, output="other"), call(4, 0, "cancel", {"id": "R2"})])
    src.at(conv2, step(6))
    assert inp.fresh_count == 1
    assert len(inp.runs) == 2


# ---- today ----

def today_of(policy, has_package=True, step_index=3):
    src = source_for(FakeInputs(has_package=has_package, policy_text=policy), FakeO())
    return src.at(FakeConv([]), step(step_index)).today


def test_st_101_today_parsed_naive():
    t = today_of("The current time is 2024-05-15 15:00:00 EST.")
    assert t == datetime(2024, 5, 15, 15, 0, 0)
    assert t.tzinfo is None


def test_st_102_no_line_none():
    assert today_of("No time here.\nJust policy.") is None


def test_st_103_first_line_wins():
    p = "The current time is 2024-05-15 15:00:00 EST.\nThe current time is 2025-01-01 01:01:01 EST."
    assert today_of(p) == datetime(2024, 5, 15, 15, 0, 0)


@pytest.mark.parametrize("tz", ["UTC", "PST", "EST", ""])
def test_st_104_tz_word_ignored(tz):
    line = "The current time is 2024-05-15 15:00:00" + (" " + tz if tz else "") + "."
    assert today_of(line) == datetime(2024, 5, 15, 15, 0, 0)


def test_st_105_today_same_everywhere():
    pol = "The current time is 2024-05-15 15:00:00 EST."
    want = datetime(2024, 5, 15, 15, 0, 0)
    calls = [call(2, 0, "cancel", {"id": "R1"})]
    env = SimpleNamespace(data=copy.deepcopy(START))
    for src in (source_for(FakeInputs(policy_text=pol), FakeO(), live_env=env),
                source_for(FakeInputs(policy_text=pol), FakeO()),
                source_for(FakeInputs(has_package=False, policy_text=pol), FakeO())):
        conv = FakeConv(calls)
        for i in (1, 3, 6):
            assert src.at(conv, step(i)).today == want


def test_st_106_embedded_line_other_dates_ignored():
    pol = ("Policy v1 written 2020-01-01 09:00:00.\nRefunds within 2021-02-02 10:00:00 days.\n"
           "Note: The current time is 2024-05-15 15:00:00 EST.\nLater 2030-03-03 03:03:03 text.")
    assert today_of(pol) == datetime(2024, 5, 15, 15, 0, 0)


def test_st_107_invalid_date_none_no_raise():
    assert today_of("The current time is 2024-13-40 10:00:00 EST.") is None


def test_st_108_empty_policy_none():
    assert today_of("") is None
