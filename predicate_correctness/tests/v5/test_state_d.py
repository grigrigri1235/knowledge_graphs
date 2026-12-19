"""state tests, slice D: cache detach, bad tables, args mutation, replay failure (ST-119..ST-124)."""
import copy
from types import SimpleNamespace

import pytest

from v5 import state
from v5.conversation import Call, Conversation, Step
from v5.formula import ReadUnknown
from v5.ontology import Field, Type


def F(*paths):
    return [Field(p, "string") for p in paths]


RES = Type("reservation", "reservation_id", F("reservation_id", "status"), {},
           original="reservations")


class FakeO:
    def __init__(self, types=(RES,)):
        self.types = list(types)
        self.tools = []

    def type(self, name):
        return next((t for t in self.types if t.name == name), None)

    def tool_by_real(self, real):
        return None

    def tool(self, name):
        return None


class FakeConv(Conversation):
    def __init__(self, calls):
        self.messages = []
        self.steps = []
        self._calls = list(calls)

    def executed_before(self, step):
        k = (step.index, step.pos)
        return sorted((c for c in self._calls if (c.index, c.pos) < k and c.executed),
                      key=lambda c: (c.index, c.pos))


def call(index, name="add", args=None, output="ok", done=True, pos=0):
    return Call(index, pos, f"c{index}_{pos}", name, {} if args is None else args,
                None, output, True, done)


def step_at(index=99, pos=0):
    return Step(index, pos, "reply", "respond", {"text": "hi"}, None)


class Inputs:
    """run_tool 'add' inserts reservation args['id']; 'boom' id raises; 'mut' mutates args."""

    def __init__(self, tables=None):
        self.tables = tables if tables is not None else {"reservations": {}}
        self.has_package = True
        self.policy_text = ""
        self.fresh_calls = 0
        self.run_calls = []

    def fresh_db(self):
        self.fresh_calls += 1
        return copy.deepcopy(self.tables)

    def run_tool(self, db, real, args):
        self.run_calls.append((real, copy.deepcopy(args)))
        if args.get("id") == "boom":
            raise RuntimeError("boom")
        i = args["id"]
        db["reservations"][i] = {"reservation_id": i, "status": "open"}
        if real == "mut":
            args["extra"] = 1
            args.clear()
        return "ok"


def ids(v):
    return sorted(r["reservation_id"] for r in v.db_all("reservation"))


def add(index, i, name="add"):
    return call(index, name, {"id": i})


# ---------------------------------------------------------------- tests

def test_st_119_detach_shared_prefix():
    inp = Inputs()
    src = state.source_for(inp, FakeO())
    a = FakeConv([add(1, "R1")])
    b = FakeConv([add(1, "R1"), add(2, "R2")])
    va = src.at(a, step_at())
    vb = src.at(b, step_at())
    assert [r[1]["id"] for r in inp.run_calls] == ["R1", "R2"]
    assert ids(va) == ["R1"]
    assert ids(vb) == ["R1", "R2"]


def test_st_120_detach_extend_twice():
    inp = Inputs()
    src = state.source_for(inp, FakeO())
    a = FakeConv([add(1, "R1")])
    b = FakeConv([add(1, "R1"), add(2, "R2"), add(3, "R3")])
    va = src.at(a, step_at())
    before = ids(va)
    vb1 = src.at(b, step_at(3))
    vb2 = src.at(b, step_at(99))
    assert ids(va) == before == ["R1"]
    assert ids(vb2) == ["R1", "R2", "R3"]
    with pytest.raises(state.StateError):
        vb1.db_all("reservation")


@pytest.mark.parametrize("bad", [None, "oops"])
@pytest.mark.parametrize("live", [True, False])
def test_st_121_bad_top_level_table(bad, live):
    inp = Inputs({"reservations": bad})
    if live:
        src = state.source_for(inp, FakeO(), live_env=SimpleNamespace(data={"reservations": bad}))
    else:
        src = state.source_for(inp, FakeO())
    v = src.at(FakeConv([]), step_at())
    with pytest.raises(ReadUnknown):
        v.db("reservation", "R1")
    with pytest.raises(ReadUnknown):
        v.db_all("reservation")


def test_st_122_replayed_tool_mutates_args():
    inp = Inputs()
    src = state.source_for(inp, FakeO())
    c1 = add(1, "R1", name="mut")
    conv1 = FakeConv([c1])
    src.at(conv1, step_at())
    conv2 = FakeConv([c1, add(2, "R2")])
    v = src.at(conv2, step_at())
    assert inp.fresh_calls == 1
    assert [r[1]["id"] for r in inp.run_calls] == ["R1", "R2"]
    assert c1.args == {"id": "R1"}
    assert ids(v) == ["R1", "R2"]


def test_st_123_run_tool_raises_midway():
    inp = Inputs()
    src = state.source_for(inp, FakeO())
    x = FakeConv([add(1, "X1")])
    vx = src.at(x, step_at())
    b = FakeConv([add(1, "R1"), add(2, "boom")])
    with pytest.raises(state.StateError):
        src.at(b, step_at())
    fresh_before = inp.fresh_calls
    b2 = FakeConv([add(1, "R1")])
    vb = src.at(b2, step_at())
    assert inp.fresh_calls > fresh_before
    assert ids(vb) == ["R1"]
    assert ids(vx) == ["X1"]


def test_st_124_no_copy_of_shared_db_when_extending():
    counter = {"n": 0}

    class Tracked(dict):
        def __deepcopy__(self, memo):
            counter["n"] += 1
            return Tracked({k: copy.deepcopy(v, memo) for k, v in self.items()})

    class TInputs(Inputs):
        def fresh_db(self):
            self.fresh_calls += 1
            return {"reservations": Tracked()}

    inp = TInputs()
    src = state.source_for(inp, FakeO())
    calls = [add(i, f"R{i}") for i in range(1, 6)]
    conv = FakeConv(calls)
    src.at(conv, step_at(2))
    n0 = counter["n"]
    for k in range(3, 7):
        src.at(conv, step_at(k))
    assert counter["n"] == n0
    assert inp.fresh_calls == 1
