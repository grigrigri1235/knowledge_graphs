"""Session C part 3, A1: run_episode runs every tool call of one assistant message (R5, plan D1-D6).

Fully offline: scripted fake agent, fake tau env (dict DB), real v5 Guard behind `online_guard`
(interface: RB/session_c/multicall_interface.md). The live DB source is a fake that re-reads
`env.data` at each check, like `bind_live` does (state B5). tau_bench is stubbed (litellm absent).
"""
from __future__ import annotations

import importlib.util
import json
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_guard_a import default_rules, fr, make as make_guard, rule  # noqa: F401
from test_guard_sc_review import add_tool

from v5 import fact_eval
from v5 import guard as guard_mod
from v5.guard import Guard

EPISODE = Path(__file__).resolve().parents[2] / "vendor" / "tgr" / "repro_online" / "episode.py"


# ---------------- stubs for tau_bench and the vendor module
@pytest.fixture
def episode(monkeypatch):
    class Action:
        def __init__(self, name, kwargs):
            self.name, self.kwargs = name, kwargs

    def message_to_action(message):
        tcs = message.get("tool_calls")
        if tcs:
            return Action(tcs[0]["function"]["name"], json.loads(tcs[0]["function"]["arguments"]))
        return Action("respond", {"content": message["content"]})

    pkg = types.ModuleType("tau_bench")
    agents = types.ModuleType("tau_bench.agents")
    tca = types.ModuleType("tau_bench.agents.tool_calling_agent")
    tca.message_to_action = message_to_action
    typ = types.ModuleType("tau_bench.types")
    typ.RESPOND_ACTION_NAME = "respond"
    typ.Action = Action
    for n, m in (("tau_bench", pkg), ("tau_bench.agents", agents),
                 ("tau_bench.agents.tool_calling_agent", tca), ("tau_bench.types", typ)):
        monkeypatch.setitem(sys.modules, n, m)
    spec = importlib.util.spec_from_file_location("episode_under_test", EPISODE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------- fake env, fake agent
def _info():
    return SimpleNamespace(model_dump=lambda: {})


class FakeEnv:
    """tools: pay(reservation_id) sets paid; lookup(x); close() ends the episode and wipes data (tau-bench trap)."""

    def __init__(self, paid=False):
        self.data = {"reservations": {"R1": {"paid": paid}}}
        self.steps = []  # action names, every env.step
        self.user = SimpleNamespace()

    def reset(self, task_index=None):
        return SimpleNamespace(observation="hi", info=_info())

    def step(self, action):
        self.steps.append(action.name)
        done, obs = False, "ok"
        if action.name == "respond":
            done = action.kwargs["content"] == "bye"
        elif action.name == "pay":
            self.data["reservations"][action.kwargs["reservation_id"]]["paid"] = True
            obs = "paid"
        elif action.name == "lookup":
            obs = "info"
        elif action.name == "close":
            done, obs = True, "closed"
            self.data = {}  # calculate_reward overwrites data
        return SimpleNamespace(observation=obs, reward=1.0 if done else 0.0, done=done, info=_info())

    @property
    def tool_steps(self):
        return [s for s in self.steps if s != "respond"]


def call(i, name, **kw):
    return {"id": f"id{i}", "type": "function", "function": {"name": name, "arguments": json.dumps(kw)}}


def asst(*calls):
    return {"role": "assistant", "content": None, "tool_calls": list(calls)}


BYE = {"role": "assistant", "content": "bye", "tool_calls": None}


class FakeAgent:
    def __init__(self, script):
        self.script = list(script) + [BYE]
        self.n = 0

    def __call__(self, **kw):
        m = self.script[min(self.n, len(self.script) - 1)]
        self.n += 1
        msg = SimpleNamespace(model_dump=lambda m=m: json.loads(json.dumps(m)))
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)], _hidden_params={"response_cost": 0.0})


class LiveEnvSource:
    label = "live"

    def __init__(self, env):
        self.env = env

    def at(self, conv, step):
        return SimpleNamespace(label="live", data=self.env.data, today=None)


def build_online(monkeypatch, tmp_path, env):
    """Real Guard (rule: pay IMPLIES not-yet-paid) behind the adapter, reading env.data live."""
    ctor = getattr(guard_mod, "online_guard", None)
    assert ctor is not None, "v5.guard.online_guard does not exist (multicall_interface.md)"
    rules = [rule("2", "pay IMPLIES (a)", ["S1"])]
    e = make_guard(monkeypatch, tmp_path, rules=rules, circuits={"pay": ["2"]}, load_it=False)
    add_tool(e, "pay", "pay", "write")
    add_tool(e, "lookup", "lookup", "read")
    add_tool(e, "close", "close", "write")

    def evaluate(self, names, ctx):
        paid = ctx.db.data["reservations"]["R1"]["paid"]
        return {n: fr(n, not paid) for n in names}

    monkeypatch.setattr(fact_eval.FactBook, "evaluate", evaluate)
    e.guard = Guard.load(str(e.dir), backend=e.backend, state_source=LiveEnvSource(env))
    return ctor(e.guard)


def run(episode, monkeypatch, tmp_path, script, *, paid=False, max_steps=30):
    env = FakeEnv(paid=paid)
    og = build_online(monkeypatch, tmp_path, env)
    out = episode.run_episode(env, FakeAgent(script), [], "wiki", og, 0, max_num_steps=max_steps)
    return env, out


def replies(msgs, cid):
    return [m for m in msgs if m.get("role") == "tool" and m.get("tool_call_id") == cid]


# ---------------- A1_r5
def test_A1_r5_call_two_checked_after_call_one_ran_and_blocked(episode, monkeypatch, tmp_path):
    env, out = run(episode, monkeypatch, tmp_path,
                   [asst(call(1, "pay", reservation_id="R1"), call(2, "pay", reservation_id="R1"))])
    assert env.tool_steps == ["pay"]  # call 2 never reached the env
    assert replies(out["messages"], "id1")[0]["content"] == "paid"
    assert "BLOCKED" in replies(out["messages"], "id2")[0]["content"]
    assert out["n_blocks"] == 1


def test_A1_r5_control_call_alone_passes(episode, monkeypatch, tmp_path):
    env, out = run(episode, monkeypatch, tmp_path, [asst(call(1, "pay", reservation_id="R1"))])
    assert env.tool_steps == ["pay"]
    assert replies(out["messages"], "id1")[0]["content"] == "paid"
    assert out["n_blocks"] == 0


# ---------------- A1_ids
@pytest.mark.parametrize("calls", [
    [call(1, "lookup", x=1), call(2, "pay", reservation_id="R1"), call(3, "lookup", x=3)],
    [call(1, "pay", reservation_id="R1"), call(2, "pay", reservation_id="R1"), call(3, "lookup", x=3)],
], ids=["all_run", "block_in_middle"])
def test_A1_ids_one_reply_per_call_in_order(episode, monkeypatch, tmp_path, calls):
    env, out = run(episode, monkeypatch, tmp_path, [asst(*calls)])
    msgs = out["messages"]
    i = next(k for k, m in enumerate(msgs) if m.get("tool_calls"))
    got = [m.get("tool_call_id") for m in msgs[i + 1:i + 1 + len(calls)]]
    assert got == [c["id"] for c in calls]
    assert all(m["role"] == "tool" for m in msgs[i + 1:i + 1 + len(calls)])
    for c in calls:
        assert len(replies(msgs, c["id"])) == 1


# ---------------- A1_block_stops
def test_A1_block_stops_later_calls_not_run(episode, monkeypatch, tmp_path):
    env, out = run(episode, monkeypatch, tmp_path,
                   [asst(call(1, "pay", reservation_id="R1"), call(2, "lookup", x=2))], paid=True)
    assert env.tool_steps == []  # 0 env.step for tool calls
    assert "BLOCKED" in replies(out["messages"], "id1")[0]["content"]
    assert "not run" in replies(out["messages"], "id2")[0]["content"]


# ---------------- A1_done_stops
def test_A1_done_stops_no_more_env_steps(episode, monkeypatch, tmp_path):
    env, out = run(episode, monkeypatch, tmp_path,
                   [asst(call(1, "close"), call(2, "lookup", x=2), call(3, "pay", reservation_id="R1"))])
    assert env.tool_steps == ["close"]
    assert out["done"] is True and out["n_exec_steps"] == 1
    for cid in ("id2", "id3"):
        r = replies(out["messages"], cid)
        assert len(r) == 1 and "not run" in r[0]["content"]


# ---------------- A1_executed_prefix
def test_A1_executed_prefix_cut_to_calls_that_ran(episode, monkeypatch, tmp_path):
    calls = [call(1, "lookup", x=1), call(2, "pay", reservation_id="R1"),
             call(3, "pay", reservation_id="R1"), call(4, "lookup", x=4)]
    env, out = run(episode, monkeypatch, tmp_path, [asst(*calls)])
    ex = out["executed"]
    i = next(k for k, m in enumerate(ex) if m.get("tool_calls"))
    assert [c["id"] for c in ex[i]["tool_calls"]] == ["id1", "id2"]
    assert [m.get("tool_call_id") for m in ex[i + 1:i + 3]] == ["id1", "id2"]
    text = json.dumps(ex)
    assert "BLOCKED" not in text and "not run" not in text
    assert replies(ex, "id3") == [] and replies(ex, "id4") == []


def test_A1_executed_prefix_nothing_ran_nothing_added(episode, monkeypatch, tmp_path):
    env, out = run(episode, monkeypatch, tmp_path,
                   [asst(call(1, "pay", reservation_id="R1"), call(2, "lookup", x=2))], paid=True)
    assert not any(m.get("tool_calls") for m in out["executed"])
    assert not any(m.get("role") == "tool" for m in out["executed"])


# ---------------- A1_steps_count_calls
def test_A1_steps_count_calls_not_messages(episode, monkeypatch, tmp_path):
    script = [asst(call(1, "lookup", x=1), call(2, "lookup", x=2)),
              asst(call(3, "lookup", x=3), call(4, "lookup", x=4))]
    env, out = run(episode, monkeypatch, tmp_path, script, max_steps=4)
    assert env.tool_steps == ["lookup"] * 4
    assert out["n_exec_steps"] == 4


def test_A1_steps_count_calls_cap_stops_mid_message(episode, monkeypatch, tmp_path):
    calls = [call(1, "lookup", x=1), call(2, "lookup", x=2), call(3, "lookup", x=3)]
    env, out = run(episode, monkeypatch, tmp_path, [asst(*calls)], max_steps=2)
    assert env.tool_steps == ["lookup"] * 2
    assert out["n_exec_steps"] == 2
    for c in calls:
        assert len(replies(out["messages"], c["id"])) == 1
