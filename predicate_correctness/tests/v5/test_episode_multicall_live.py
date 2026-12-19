"""Session C part 3, A1b: R5 through the real `bind_live` path (replay B31, state B5/B5a).

Same core case as test_episode_multicall.py, but the guard's state source is
`v5.replay.bind_live(inputs, o, env)` (real `state.source_for(..., live_env=env)`), not a test fake.
Offline: only `inputs` (fresh_db/run_tool never used on the live path) and `o` (types) are test objects.
"""
from __future__ import annotations

import pytest
from test_episode_multicall import (FakeAgent, FakeEnv, asst, call, episode, replies,  # noqa: F401
                                    fact_eval, guard_mod, Guard, add_tool, fr, make_guard, rule)
from test_state_a import FakeInputs, RES, make_o

from v5.replay import bind_live


def build_online_live(monkeypatch, tmp_path, env):
    ctor = getattr(guard_mod, "online_guard", None)
    assert ctor is not None, "v5.guard.online_guard does not exist (multicall_interface.md)"
    e = make_guard(monkeypatch, tmp_path, rules=[rule("2", "pay IMPLIES (a)", ["S1"])],
                   circuits={"pay": ["2"]}, load_it=False)
    add_tool(e, "pay", "pay", "write")
    add_tool(e, "lookup", "lookup", "read")
    add_tool(e, "close", "close", "write")

    def evaluate(self, names, ctx):
        rec = ctx.db.db("reservation", "R1")  # real live view: reads env.data at this call
        return {n: fr(n, not rec["paid"]) for n in names}

    monkeypatch.setattr(fact_eval.FactBook, "evaluate", evaluate)
    inputs = FakeInputs({"reservations": {"R1": {"reservation_id": "R1", "paid": False}}})
    source = bind_live(inputs, make_o(RES), env)
    assert source.label == "live"
    e.guard = Guard.load(str(e.dir), backend=e.backend, state_source=source)
    return ctor(e.guard)


def run(episode, monkeypatch, tmp_path, script):
    env = FakeEnv()
    env.data["reservations"]["R1"]["reservation_id"] = "R1"
    og = build_online_live(monkeypatch, tmp_path, env)
    return env, episode.run_episode(env, FakeAgent(script), [], "wiki", og, 0, max_num_steps=30)


def test_A1b_r5_live_call_two_checked_after_call_one_ran_and_blocked(episode, monkeypatch, tmp_path):
    env, out = run(episode, monkeypatch, tmp_path,
                   [asst(call(1, "pay", reservation_id="R1"), call(2, "pay", reservation_id="R1"))])
    assert env.tool_steps == ["pay"]
    assert replies(out["messages"], "id1")[0]["content"] == "paid"
    assert "BLOCKED" in replies(out["messages"], "id2")[0]["content"]
    assert out["n_blocks"] == 1


def test_A1b_r5_live_control_call_alone_passes(episode, monkeypatch, tmp_path):
    env, out = run(episode, monkeypatch, tmp_path, [asst(call(1, "pay", reservation_id="R1"))])
    assert env.tool_steps == ["pay"]
    assert replies(out["messages"], "id1")[0]["content"] == "paid"
    assert out["n_blocks"] == 0
