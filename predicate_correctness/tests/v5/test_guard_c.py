"""guard slice C: context, window, record shape, misc. Cases GD-075..GD-103.

Seams (all faked; no G1/G2 real code runs): monkeypatch v5.stage2.load/check,
v5.formula.parse_condition/atoms/eval_condition (on v5.formula and v5.formula.condition),
FactBook.__init__/.evaluate, HelperSet.from_o, v5.window.windows; test-owned
backend, state source, conversation and O.
"""
from __future__ import annotations

import copy
import dataclasses
import json
import os
import re

import pytest

import v5.formula
import v5.formula.condition
import v5.stage2
import v5.window
from v5.conversation import Call, Step
from v5.fact_eval import FactBook, FactResult
from v5.guard import CheckRecord, Guard
from v5.helpers import HelperSet
from v5.ontology import Arg, Tool
from v5.questions import CallLog, QResult
from v5.stage2 import Compiled
from v5.window import Pending


# ---------------------------------------------------------------- fake formula
def _tokens(text):
    return re.findall(r"\(|\)|[^\s()]+", text)


def _parse(toks):
    def or_():
        left = and_()
        while toks and toks[0] == "OR":
            toks.pop(0)
            left = ("or", left, and_())
        return left

    def and_():
        left = not_()
        while toks and toks[0] == "AND":
            toks.pop(0)
            left = ("and", left, not_())
        return left

    def not_():
        if toks and toks[0] == "NOT":
            toks.pop(0)
            return ("not", not_())
        return prim()

    def prim():
        t = toks.pop(0)
        if t == "(":
            x = or_()
            toks.pop(0)
            return x
        return ("atom", t)

    return or_()


def fake_parse_condition(text):
    body = text.split("IMPLIES", 1)[1].strip() if "IMPLIES" in text else text.strip()
    try:
        return _parse(_tokens(body))
    except IndexError as e:
        raise v5.formula.FormulaSyntaxError(text) from e


def fake_atoms(tree):
    out = []

    def walk(t):
        if t[0] == "atom":
            if t[1] not in out:
                out.append(t[1])
        else:
            for c in t[1:]:
                walk(c)

    walk(tree)
    return out


def fake_eval_condition(tree, values):
    def val(n):
        v = values[n]
        return v() if callable(v) else v

    def ev(t):
        if t[0] == "atom":
            return val(t[1])
        if t[0] == "not":
            return not ev(t[1])
        if t[0] == "and":
            return ev(t[1]) and ev(t[2])
        return ev(t[1]) or ev(t[2])

    return ev(tree)


# ---------------------------------------------------------------- fakes
class FakeO:
    def __init__(self, tools):
        self.tools = tools
        self.real_calls = []

    def tool_by_real(self, name):
        self.real_calls.append(name)
        for t in self.tools:
            if t.original == name:
                return t
        return None


def default_tools():
    return [
        Tool(name="book", original="Book_Flight", writes=True, kind="write",
             args=[Arg("reservation_id", "string"), Arg("payment.id", "string")]),
        Tool(name="lookup", original="lookup_x", writes=False, kind="read", args=[]),
        Tool(name="respond", original="respond", writes=False, kind="respond", args=[]),
    ]


def default_rule_set():
    return {
        "rules": [
            {"id": "2", "logic": "book IMPLIES (a AND b)", "sentences": ["S5", "S3"], "model_id": "m"},
            {"id": "10", "logic": "book IMPLIES (c)", "sentences": ["S9"], "model_id": "m"},
            {"id": "3", "logic": "respond IMPLIES (r)", "sentences": ["S1"], "model_id": "m"},
        ],
        "circuits": {"book": ["2", "10"], "respond": ["3"]},
        "action_names": ["book", "lookup", "respond"],
    }


class FakeConv:
    def __init__(self):
        self.messages = [{"role": "user", "content": "hi"}]
        self.steps = []
        self.talk_args = []
        self.exec_args = []

    def talk_before(self, i):
        self.talk_args.append(i)
        return []

    def executed_before(self, step):
        self.exec_args.append(step)
        return []

    def add_call(self, name, args, index=None, pos=0, args_error=None):
        index = len(self.steps) + 1 if index is None else index
        call = Call(index=index, pos=pos, call_id=f"c{index}", name=name, args=args,
                    args_error=args_error, output=None, executed=False, done=False)
        st = Step(index=index, pos=pos, kind="call", name=name, args=args, call=call)
        self.steps.append(st)
        self.messages.append({"role": "assistant", "tool_calls": []})
        return st

    def add_reply(self, text, index=None, pos=0):
        index = len(self.steps) + 1 if index is None else index
        st = Step(index=index, pos=pos, kind="reply", name="respond", args={"text": text}, call=None)
        self.steps.append(st)
        self.messages.append({"role": "assistant", "content": text})
        return st


class FakeDb:
    pass


class FakeState:
    def __init__(self, label="rebuilt"):
        self.label = label
        self.at_args = []
        self.dbs = []

    def at(self, conv, step):
        self.at_args.append((conv, step))
        db = FakeDb()
        self.dbs.append(db)
        return db


class FakeBackend:
    def complete(self, key, request):
        raise AssertionError("no backend call expected in guard tests")


class Rig:
    def __init__(self, tmp_path, monkeypatch, *, rule_set=None, tools=None, state_label="rebuilt"):
        self.mp = monkeypatch
        self.dir = tmp_path
        (tmp_path / "compiled").mkdir()
        (tmp_path / "compiled" / "build_ok.json").write_text("{}")
        self.o = FakeO(tools or default_tools())
        self.compiled = Compiled(o=self.o, policy_text="", rule_set=rule_set or default_rule_set(),
                                 facts={}, questions={}, rule_table={}, drops=[], stubs=[], warnings=[])
        self.backend = FakeBackend()
        self.state = FakeState(state_label)
        self.values = {}            # atom -> bool (default True)
        self.results = {}           # atom -> FactResult override
        self.eval_names = []
        self.eval_ctxs = []
        self.on_eval = None         # fn(names, ctx)
        self.win_calls = []
        self.win_obj = object()
        self.fb_inits = []

        mp = monkeypatch
        mp.setattr(v5.stage2, "load", lambda d: self.compiled)
        mp.setattr(v5.stage2, "check", lambda c: [])
        for mod in (v5.formula, v5.formula.condition):
            mp.setattr(mod, "parse_condition", fake_parse_condition)
            mp.setattr(mod, "atoms", fake_atoms)
            mp.setattr(mod, "eval_condition", fake_eval_condition)
        mp.setattr(HelperSet, "from_o", classmethod(lambda cls, o: "HELPERS"))

        def fb_init(fb_self, compiled, o, helpers):
            self.fb_inits.append((compiled, o, helpers))

        def fb_eval(fb_self, names, ctx):
            self.eval_names.append(list(names))
            self.eval_ctxs.append(ctx)
            if self.on_eval:
                self.on_eval(list(names), ctx)
            out = {}
            for n in names:
                out[n] = self.results.get(n) or FactResult(
                    name=n, value=self.values.get(n, True), how="combine", fault=None,
                    parts={}, question=None, allowed_unclear=False, pending=())
            return out

        mp.setattr(FactBook, "__init__", fb_init)
        mp.setattr(FactBook, "evaluate", fb_eval)

        def fake_windows(conv, step, pending, o, *, words=None):
            self.win_calls.append((conv, step, pending, o, words))
            return self.win_obj

        mp.setattr(v5.window, "windows", fake_windows)

    def load(self, **kw):
        kw.setdefault("backend", self.backend)
        return Guard.load(str(self.dir), state_source=self.state, **kw)


@pytest.fixture
def rig(tmp_path, monkeypatch):
    return Rig(tmp_path, monkeypatch)


def book_conv(args=None):
    conv = FakeConv()
    st = conv.add_call("Book_Flight", args if args is not None else {"reservation_id": "X", "payment": {"id": "g1"}})
    return conv, st


# ---------------------------------------------------------------- tests
def test_gd_075_ctx_backend_is_load_backend(rig):
    g = rig.load()
    conv, st = book_conv()
    g.check(conv, st)
    assert rig.eval_ctxs[0].backend is rig.backend


def test_gd_076_cache_same_dict_across_checks(rig):
    g = rig.load()
    conv, st = book_conv()
    g.check(conv, st)
    g.check(conv, st)
    c1, c2 = rig.eval_ctxs
    assert isinstance(c1.cache, dict)
    assert c1.cache is c2.cache


def test_gd_077_cache_value_visible_in_second_check(rig):
    seen = []

    def on_eval(names, ctx):
        seen.append(dict(ctx.cache))
        ctx.cache["k"] = "v"

    rig.on_eval = on_eval
    g = rig.load()
    conv, st = book_conv()
    g.check(conv, st)
    g.check(conv, st)
    assert "k" not in seen[0]
    assert seen[1].get("k") == "v"


def test_gd_078_two_guards_distinct_caches(rig):
    g1 = rig.load()
    g2 = rig.load()
    conv, st = book_conv()
    g1.check(conv, st)
    g2.check(conv, st)
    assert rig.eval_ctxs[0].cache is not rig.eval_ctxs[1].cache


def test_gd_079_pending_from_call_args(rig):
    g = rig.load()
    conv, st = book_conv({"reservation_id": "X", "payment": {"id": "g1"}})
    g.check(conv, st)
    p = rig.eval_ctxs[0].pending
    assert isinstance(p, Pending)
    assert p.action == "book"
    assert p.args["reservation_id"] == "X"
    assert p.args["payment.id"] == "g1"


def test_gd_080_pending_for_reply(rig):
    g = rig.load()
    conv = FakeConv()
    st = conv.add_reply("hello there")
    g.check(conv, st)
    p = rig.eval_ctxs[0].pending
    assert p.action == "respond"
    assert dict(p.args) == {"text": "hello there"}
    assert p.reply_text == "hello there"


def test_gd_081_call_reply_text_none(rig):
    g = rig.load()
    conv, st = book_conv()
    g.check(conv, st)
    assert rig.eval_ctxs[0].pending.reply_text is None


def test_gd_082_args_error_blocks(rig):
    g = rig.load()
    conv = FakeConv()
    st = conv.add_call("Book_Flight", None, args_error="bad json")
    rec = g.check(conv, st)
    assert rec.decision == "block"
    assert rec.reason == "guard_error"
    assert rec.errors == ["args_error"]
    assert rig.eval_names == []


def test_gd_083_windows_lazy_callable(rig):
    g = rig.load()
    conv, st = book_conv()
    g.check(conv, st)
    assert callable(rig.eval_ctxs[0].windows)
    assert rig.win_calls == []


def test_gd_084_windows_memoized_args(rig):
    seen = []

    def on_eval(names, ctx):
        seen.append(ctx.windows())
        seen.append(ctx.windows())

    rig.on_eval = on_eval
    g = rig.load(words={"foo"})
    conv, st = book_conv()
    g.check(conv, st)
    assert len(rig.win_calls) == 1
    assert seen[0] is rig.win_obj and seen[1] is rig.win_obj
    c, s, p, o, words = rig.win_calls[0]
    assert c is conv and s is st
    assert isinstance(p, Pending) and p.action == "book"
    assert o is rig.compiled.o


def test_gd_085_words_passed_unchanged(rig):
    rig.on_eval = lambda n, ctx: ctx.windows()
    w = {"foo"}
    g = rig.load(words=w)
    conv, st = book_conv()
    g.check(conv, st)
    assert rig.win_calls[0][4] == {"foo"}


def test_gd_086_words_none(rig):
    rig.on_eval = lambda n, ctx: ctx.windows()
    g = rig.load(words=None)
    conv, st = book_conv()
    g.check(conv, st)
    assert rig.win_calls[0][4] is None


def test_gd_087_windows_memo_per_check(rig):
    rig.on_eval = lambda n, ctx: ctx.windows()
    g = rig.load()
    conv, st = book_conv()
    g.check(conv, st)
    g.check(conv, st)
    assert len(rig.win_calls) == 2


def test_gd_088_check_does_not_mutate_conv(rig):
    g = rig.load()
    conv, st = book_conv()
    msgs, steps = copy.deepcopy(conv.messages), copy.deepcopy(conv.steps)
    g.check(conv, st)
    assert conv.messages == msgs
    assert conv.steps == steps


def test_gd_089_same_inputs_same_record(rig):
    g = rig.load()
    conv, st = book_conv()
    r1 = g.check(conv, st)
    r2 = g.check(conv, st)
    assert r1 == r2
    assert r1.to_json() == r2.to_json()


def test_gd_090_only_steps_up_to_checked(rig):
    g = rig.load()
    conv = FakeConv()
    first = conv.add_call("Book_Flight", {"reservation_id": "X", "payment": {"id": "g1"}})
    conv.add_reply("later reply")
    conv.add_call("Book_Flight", {"reservation_id": "Y", "payment": {"id": "g2"}})
    g.check(conv, first)
    assert all(i <= first.index for i in conv.talk_args)
    assert all(s == first for s in conv.exec_args)
    assert [s for _, s in rig.state.at_args] == [first]


def test_gd_091_every_step_kind_gets_record(rig):
    g = rig.load()
    conv = FakeConv()
    read = conv.add_call("lookup_x", {})
    write = conv.add_call("Book_Flight", {"reservation_id": "X", "payment": {"id": "g1"}})
    reply = conv.add_reply("hi")
    for st in (read, write, reply):
        rec = g.check(conv, st)
        assert isinstance(rec, CheckRecord)
        assert rec.step == st.index


def test_gd_092_record_step_is_message_index(rig):
    g = rig.load()
    conv = FakeConv()
    st = conv.add_call("Book_Flight", {"reservation_id": "X", "payment": {"id": "g1"}}, index=7, pos=2)
    assert g.check(conv, st).step == 7


def test_gd_093_baggage_and_confirmation_rules(tmp_path, monkeypatch):
    rs = {
        "rules": [
            {"id": "5", "logic": "update_bag IMPLIES (free_bags_match)", "sentences": ["S22", "S23", "S24"], "model_id": "m"},
            {"id": "9", "logic": "update_bag IMPLIES (user_confirmed)", "sentences": ["S30"], "model_id": "m"},
        ],
        "circuits": {"update_bag": ["5", "9"]},
        "action_names": ["update_bag"],
    }
    tools = [Tool(name="update_bag", original="update_reservation_baggages", writes=True, kind="write",
                  args=[Arg("reservation_id", "string")])]
    r = Rig(tmp_path, monkeypatch, rule_set=rs, tools=tools)
    q = QResult(qid="K2", outcome="yes", answer="yes", branch="yes_first",
                calls=(CallLog(1, "first", "key", False, "yes", "go ahead"),),
                quote="go ahead", window_kind="mention", detail="")
    r.results["free_bags_match"] = FactResult("free_bags_match", False, "combine", None, {}, None, False, ())
    r.results["user_confirmed"] = FactResult("user_confirmed", True, "combine", None, {}, q, False, ())
    g = r.load()
    conv = FakeConv()
    st = conv.add_call("update_reservation_baggages", {"reservation_id": "FQ8APE"}, index=11)
    rec = g.check(conv, st)
    assert rec.decision == "block"
    assert rec.failing_rules == ["5"]
    assert rec.rules == ["5", "9"]
    assert [x["qid"] for x in rec.questions] == ["K2"]


def test_gd_094_db_view_identity(rig):
    g = rig.load()
    conv, st = book_conv()
    g.check(conv, st)
    assert rig.eval_ctxs[0].db is rig.state.dbs[0]


EXAMPLE = {
    "step": 11, "tool": "update_reservation_baggages", "action": "update_reservation_baggages",
    "decision": "block", "reason": "rule_failed", "rules": ["5", "9"], "failing_rules": ["5"],
    "facts": {"free_bags_match": {"value": False, "how": "combine"},
              "user_confirmed": {"value": True, "how": "combine"}},
    "questions": [{"qid": "K2", "branch": "ask", "outcome": "yes", "answer": "yes",
                   "calls": [{"wording": "Did the user confirm?", "window": "mention", "cached": False,
                              "status": "yes"}],
                   "quote": "yes, go ahead", "window_kind": "mention", "window_type": "generic_v5"}],
    "db": "rebuilt", "allows": [], "errors": [], "pending": [],
    "message": "BLOCKED by policy guardrail: rule 5 (S22, S23, S24).",
}


def _example_record():
    return CheckRecord(**EXAMPLE)


def test_gd_095_to_json_key_order():
    keys = list(_example_record().to_json())
    assert keys == ["step", "tool", "action", "decision", "reason", "rules", "failing_rules", "facts",
                    "questions", "db", "allows", "errors", "pending", "message"]


def test_gd_096_to_json_equals_example():
    assert _example_record().to_json() == EXAMPLE


def test_gd_097_to_json_round_trips():
    d = _example_record().to_json()
    assert json.loads(json.dumps(d)) == d


def test_gd_098_record_frozen(rig):
    g = rig.load()
    conv, st = book_conv()
    rec = g.check(conv, st)
    with pytest.raises(dataclasses.FrozenInstanceError):
        rec.decision = "block"


def test_gd_099_no_block_memory(rig):
    g = rig.load()
    conv, st = book_conv()
    rig.values["a"] = False
    assert g.check(conv, st).decision == "block"
    rig.values["a"] = True
    assert g.check(conv, st).decision == "allow"


def test_gd_100_guard_writes_no_files(rig):
    def listing():
        return sorted(os.path.join(r, f) for r, ds, fs in os.walk(rig.dir) for f in fs + ds)

    g = rig.load()
    before = listing()
    conv, st = book_conv()
    g.check(conv, st)
    rig.values["a"] = False
    g.check(conv, st)
    assert listing() == before


def test_gd_101_compiled_property(rig):
    g = rig.load()
    assert g.compiled is rig.compiled


def test_gd_102_tool_name_case_uses_tool_by_real_only(rig):
    g = rig.load()
    conv = FakeConv()
    st = conv.add_call("book_flight", {})
    rec = g.check(conv, st)
    assert rec.decision == "block"
    assert rec.reason == "unknown_tool"
    assert rec.tool == "book_flight"
    assert rig.eval_names == []


def test_gd_103_unicode_tool_and_args(tmp_path, monkeypatch):
    tools = default_tools()
    tools[0] = Tool(name="book", original="Réserver_✈", writes=True, kind="write",
                    args=[Arg("reservation_id", "string"), Arg("payment.id", "string")])
    r = Rig(tmp_path, monkeypatch, tools=tools)
    g = r.load()
    conv = FakeConv()
    st = conv.add_call("Réserver_✈", {"reservation_id": "ünï-✓", "payment": {"id": "金"}})
    rec = g.check(conv, st)
    assert rec.tool == "Réserver_✈"
    assert rec.action == "book"
    assert r.eval_ctxs[0].pending.args["reservation_id"] == "ünï-✓"
