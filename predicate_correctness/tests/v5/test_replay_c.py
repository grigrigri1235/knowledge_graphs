"""replay slice C: main (CLI). Cases RP-081..RP-104.

Seams (monkeypatch, set at call time): v5.guard.Guard.load, v5.envload.load_domain,
v5.state.source_for, v5.ontology.load (AMENDMENT A1, provisional), v5.paid_gate.install
(zero-refusal fake gate), v5.conversation.parse. A2/A3 are provisional (RP-088, RP-085).
All data is written to tmp_path; nothing under predicate_correctness/data/ is read.
"""
from __future__ import annotations

import builtins
import json
import pathlib
from types import SimpleNamespace

import pytest

from v5 import conversation, envload, guard, ontology, paid_gate, replay, state
from v5 import backends
from v5.guard import GuardLoadError


def _rec(step, decision="allow", pending=(), failing=(), questions=()):
    return {"step": step, "tool": "t", "action": "t", "decision": decision,
            "reason": "no_rule", "rules": [], "failing_rules": list(failing), "facts": {},
            "questions": list(questions), "db": "rebuilt", "allows": [], "errors": [],
            "pending": list(pending), "message": None}


class FakeGuard:
    """check(conv, step, set_answers={}) -> object with to_json()."""

    def __init__(self, decide=None, raises=None):
        self.decide = decide or (lambda conv, step: _rec(step.index))
        self.raises = raises
        self.calls = []
        self.compiled = SimpleNamespace(questions={"questions": []})

    def check(self, conv, step, set_answers={}):
        self.calls.append((conv, step, dict(set_answers)))
        if self.raises is not None:
            raise self.raises
        rec = self.decide(conv, step)
        return SimpleNamespace(to_json=lambda: dict(rec), **rec)


class FakeGate:
    def __init__(self, n=0):
        self._n = n

    def refused(self):
        return [object()] * self._n

    def count(self):
        return self._n


MSGS = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "ok"}]


def write_eps(root, set_="S", domain="library", arm="none", rows=None):
    d = pathlib.Path(root) / set_ / domain / arm
    d.mkdir(parents=True, exist_ok=True)
    rows = rows if rows is not None else [{"task_index": 0, "executed": MSGS}]
    (d / "episodes.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return d / "episodes.jsonl"


class Env:
    def __init__(self, tmp_path, monkeypatch):
        self.mp = monkeypatch
        self.saved = tmp_path / "saved"
        self.compiled = tmp_path / "compiled"
        self.compiled.mkdir()
        (self.compiled / "O.json").write_text("{}")
        self.answers = tmp_path / "answers"
        self.answers.mkdir()
        self.out = tmp_path / "out"
        self.guard = FakeGuard()
        self.sentinel = object()
        self.o = SimpleNamespace(domain="library")
        self.inputs = SimpleNamespace(domain="library", has_package=False)
        self.order = []
        self.load_args = []
        self.source_args = []
        self.domains = []
        self.gate = FakeGate(0)
        self.load_raises = None
        self.domain_raises = None
        write_eps(self.saved)
        self._patch()

    def _patch(self):
        mp = self.mp

        def install(*a, **k):
            self.order.append("install")
            return self.gate

        def load_domain(domain, *a, **k):
            self.domains.append(domain)
            if self.domain_raises is not None:
                raise self.domain_raises
            return self.inputs

        def source_for(inputs, o, *, live_env=None):
            self.source_args.append((inputs, o, live_env))
            return self.sentinel

        def guard_load(dir, *, backend, state_source, words=None):
            self.load_args.append({"dir": dir, "backend": backend, "state_source": state_source})
            if self.load_raises is not None:
                raise self.load_raises
            return self.guard

        def parse(messages):
            steps = [SimpleNamespace(index=i) for i, m in enumerate(messages)
                     if m.get("role") == "assistant"]
            return SimpleNamespace(steps=steps, messages=messages)

        mp.setattr(backends, "FakeBackend", RecFake)
        mp.setattr(backends, "FileBackend", RecFileBackend)
        mp.setattr(paid_gate, "install", install)
        mp.setattr(envload, "load_domain", load_domain)
        mp.setattr(state, "source_for", source_for)
        mp.setattr(ontology, "load", lambda path: self.o)
        mp.setattr(guard.Guard, "load", staticmethod(guard_load))
        mp.setattr(conversation, "parse", parse)

    def argv(self, *extra, backend="fake", data=None, with_answers=False):
        a = ["--compiled", str(self.compiled), "--data", str(data or self.saved),
             "--out", str(self.out), "--backend", backend]
        if with_answers:
            a += ["--answers", str(self.answers)]
        return a + list(extra)

    def summary(self):
        return json.loads((self.out / "summary.json").read_text())

    def lines(self, name):
        p = self.out / name
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]


class RecFake:
    def __init__(self, *args, **kwargs):
        self.args, self.kwargs = args, kwargs


class RecFileBackend(RecFake):
    pass


@pytest.fixture
def env(tmp_path, monkeypatch):
    return Env(tmp_path, monkeypatch)


def run(argv):
    try:
        return replay.main(argv)
    except SystemExit as e:
        return e.code


def test_rp_081_main_happy_path(env):
    code = run(env.argv())
    assert code == 0
    assert env.domains == ["library"]
    assert len(env.source_args) == 1
    inputs, o, live = env.source_args[0]
    assert inputs is env.inputs and o is env.o and live is None
    assert len(env.load_args) == 1
    assert str(env.load_args[0]["dir"]) == str(env.compiled.parent)
    assert env.load_args[0]["state_source"] is env.sentinel
    for name in ("checks.jsonl", "errors.jsonl", "summary.json", "replay.log"):
        assert (env.out / name).exists()
    assert not (env.out / "pending.json").exists()


def test_rp_082_fake_backend_default_policy(env):
    assert run(env.argv(backend="fake")) == 0
    be = env.load_args[0]["backend"]
    assert isinstance(be, RecFake) and not isinstance(be, RecFileBackend)
    assert be.args[0] == {}
    assert callable(be.kwargs["default"])
    assert isinstance(be.kwargs["default"]({}), str)
    assert env.summary()["backend"] == "fake"


def test_rp_083_file_backend(env):
    assert run(env.argv(backend="file", with_answers=True)) == 0
    be = env.load_args[0]["backend"]
    assert isinstance(be, RecFileBackend)
    assert str(be.args[0]) == str(env.answers)
    assert env.summary()["backend"] == "file"


def test_rp_084_fake_policy_unclear(env):
    assert run(env.argv("--policy", "unclear")) == 0
    be = env.load_args[0]["backend"]
    assert isinstance(be, RecFake)
    assert json.loads(be.kwargs["default"]({})) == {"answer": "unclear"}


@pytest.mark.parametrize("policy", ["allow", "block", None])
def test_rp_085_fake_policy_allow_block(env, policy):
    extra = ("--policy", policy) if policy else ()
    assert run(env.argv(*extra)) == 0
    # A3 reading (a): set_answers reaches every guard.check; with no questions it is empty.
    assert all(isinstance(c[2], dict) for c in env.guard.calls)


def test_rp_086_limit_and_tasks(env):
    write_eps(env.saved, rows=[{"task_index": t, "executed": MSGS} for t in (0, 1, 2)])
    assert run(env.argv("--limit", "1", "--tasks", "1")) == 0
    s = env.summary()
    assert s["conversations"] == 1
    assert [r["conv"] for r in env.lines("checks.jsonl")] == ["S/library/none/1#1"]


def test_rp_087_arm_selection(env):
    write_eps(env.saved, rows=[{"task_index": 0, "executed": MSGS}, {"task_index": 1, "executed": MSGS}])
    write_eps(env.saved, arm="arm_x", rows=[{"task_index": 0, "executed": MSGS}])
    assert run(env.argv()) == 0
    assert env.summary()["conversations"] == 2
    assert all("/none/" in r["conv"] for r in env.lines("checks.jsonl"))
    assert run(env.argv("--arm", "arm_x")) == 0
    assert env.summary()["conversations"] == 1
    assert all("/arm_x/" in r["conv"] for r in env.lines("checks.jsonl"))


def test_rp_088_domain_override(env, tmp_path):
    flat = tmp_path / "S" / "library" / "none"
    flat.mkdir(parents=True)
    (flat / "episodes.jsonl").write_text(json.dumps({"task_index": 0, "executed": MSGS}) + "\n")
    assert run(env.argv("--domain", "library", data=flat / "episodes.jsonl")) == 0
    assert env.domains == ["library"]


def test_rp_089_expect_mismatch(env, tmp_path):
    f = tmp_path / "exp.json"
    f.write_text(json.dumps({"expectations": [
        {"conv": "S/library/none/0#0", "step": 1, "decision": "block"}]}))
    assert run(env.argv("--expect", str(f))) == 1
    assert env.summary()["mismatches"]


def test_rp_090_pending(env):
    env.guard.decide = lambda conv, step: _rec(step.index, "pending", pending=["k1"])
    assert run(env.argv(backend="file", with_answers=True)) == 3
    assert json.loads((env.out / "pending.json").read_text())["keys"] == ["k1"]


def test_rp_091_no_package_is_not_an_error(env):
    env.inputs = SimpleNamespace(domain="library", has_package=False)
    assert run(env.argv()) == 0
    assert env.source_args[0][0] is env.inputs


def test_rp_092_other_envload_error(env, capsys):
    env.domain_raises = envload.EnvLoadError("boom-env")
    assert run(env.argv()) == 2
    cap = capsys.readouterr()
    assert "boom-env" in cap.err


def test_rp_093_guard_load_error_prints_all_problems(env, capsys):
    e = GuardLoadError("bad")
    e.problems = ["p1", "p2"]
    env.load_raises = e
    assert run(env.argv()) == 2
    cap = capsys.readouterr()
    text = cap.out + cap.err
    assert "p1" in text and "p2" in text


def test_rp_094_domain_mismatch(env):
    write_eps(env.saved, domain="airline")
    import shutil
    shutil.rmtree(env.saved / "S" / "library")
    assert run(env.argv()) == 2


def test_rp_095_missing_data(env, tmp_path):
    assert run(env.argv(data=tmp_path / "nope")) == 2


def test_rp_096_paid_call_refused(env):
    env.guard.raises = paid_gate.PaidCallRefused("fake")
    assert run(env.argv()) == 2
    p = env.out / "errors.jsonl"
    assert not p.exists() or p.read_text().strip() == ""


def test_rp_097_gate_refused_in_summary(env):
    env.gate = FakeGate(0)
    _c = iter([0])
    env.gate.count = lambda: next(_c, 1)  # 0 at start, 1 later: 1 refusal(s) during run
    assert run(env.argv()) == 2
    g = env.summary()["gate_refused"]
    assert g == 1 and isinstance(g, int) and not isinstance(g, list)


def test_rp_098_main_never_binds_live(env, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("bind_live called by main")
    monkeypatch.setattr(replay, "bind_live", boom)
    assert run(env.argv()) == 0


def test_rp_099_reads_no_private_data(env, monkeypatch):
    seen = []
    real_open = builtins.open
    real_read_text = pathlib.Path.read_text

    def spy_open(f, *a, **k):
        seen.append(str(f))
        return real_open(f, *a, **k)

    def spy_read_text(self, *a, **k):
        seen.append(str(self))
        return real_read_text(self, *a, **k)

    monkeypatch.setattr(builtins, "open", spy_open)
    monkeypatch.setattr(pathlib.Path, "read_text", spy_read_text)
    code = run(env.argv())
    assert code == 0
    assert seen
    bad = ("data/facts", "data/rule_tables", "data/rules", "data/questions", "data/tool_table.json")
    assert not [p for p in seen if any(b in p for b in bad)]


def test_rp_100_rerun_after_answers(env):
    state_ = {"pending": True}

    def decide(conv, step):
        if state_["pending"]:
            return _rec(step.index, "pending", pending=["k1"])
        return _rec(step.index)

    env.guard.decide = decide
    argv = env.argv(backend="file", with_answers=True)
    assert run(argv) == 3
    assert (env.out / "pending.json").exists()
    state_["pending"] = False
    assert run(argv) == 0
    assert not (env.out / "pending.json").exists()


def test_rp_101_gate_refused_beats_pending(env):
    env.gate = FakeGate(0)
    _c = iter([0])
    env.gate.count = lambda: next(_c, 2)  # 0 at start, 2 later: 2 refusal(s) during run
    env.guard.decide = lambda conv, step: _rec(step.index, "pending", pending=["k1"])
    assert run(env.argv(backend="file", with_answers=True)) == 2


def test_rp_102_main_returns_int(env):
    code = replay.main(env.argv())
    assert isinstance(code, int) and not isinstance(code, bool)
    assert code == 0


def test_rp_103_bad_tasks(env):
    assert run(env.argv("--tasks", "1,x")) == 2


def test_rp_104_bad_limit(env):
    assert run(env.argv("--limit", "abc")) == 2
