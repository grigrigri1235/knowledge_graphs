"""Session C blind tests, replay: gate_refused delta, errors.jsonl step."""
import json

import pytest
from test_replay_b import FakeGuard, jl, run as run_replay, sconv
from test_replay_c import Env, FakeGate, run as run_main

from v5 import conversation, state


@pytest.fixture
def env(tmp_path, monkeypatch):
    return Env(tmp_path, monkeypatch)


def test_g3_gate_refused_counts_only_this_run(env):
    env.gate = FakeGate(1)  # one refusal before the run, none during
    assert run_main(env.argv()) != 2
    assert env.summary()["gate_refused"] == 0


def test_g3_errors_step_is_step_index(tmp_path):
    c = sconv("A#0", 3)
    g = FakeGuard(lambda cn, s: state.StateError("x") if s == 2 else {})
    _, out = run_replay([c], g, tmp_path)
    steps = conversation.parse(c.messages).steps
    errs = jl(out / "errors.jsonl")
    assert len(errs) == 1 and errs[0]["step"] == steps[2].index
    assert errs[0]["step"] != 2
