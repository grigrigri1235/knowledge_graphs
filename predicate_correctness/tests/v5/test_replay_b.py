"""replay slice B: replay loop, files, exit codes, no-network (cases RP-042..RP-080).

Blind tests from RB/cases/replay.md. Fake guard only; amendments A1 (v5.ontology.load),
A2, A3 (set_answers kwarg) are written against the proposed seams.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from v5 import conversation, envload, guard as guard_mod, ontology, paid_gate, replay as rp, state

REC_KEYS = ["step", "tool", "action", "decision", "reason", "rules", "failing_rules",
            "facts", "questions", "db", "allows", "errors", "pending", "message"]


# ---------------------------------------------------------------- fakes
def msgs(n_calls: int = 1, reply: bool = True, tag: str = "c") -> list[dict]:
    m = [{"role": "user", "content": "hello"}]
    for i in range(n_calls):
        cid = f"{tag}{i}"
        m.append({"role": "assistant", "content": None, "tool_calls": [
            {"id": cid, "type": "function",
             "function": {"name": "get_item", "arguments": json.dumps({"n": i})}}]})
        m.append({"role": "tool", "tool_call_id": cid, "content": json.dumps({"ok": i})})
    if reply:
        m.append({"role": "assistant", "content": "done"})
    return m


def sconv(cid: str, n_calls: int = 1, reply: bool = True, task: int = 0) -> rp.SavedConv:
    return rp.SavedConv(id=cid, domain="library", task_index=task, messages=msgs(n_calls, reply))


class Rec:
    def __init__(self, d: dict):
        self.d = d

    def to_json(self) -> dict:
        return {k: self.d[k] for k in REC_KEYS}


def make_rec(step_index: int, **over) -> dict:
    d = {"step": step_index, "tool": "get_item", "action": "get_item", "decision": "allow",
         "reason": "no_rule", "rules": [], "failing_rules": [], "facts": {}, "questions": [],
         "db": "rebuilt", "allows": [], "errors": [], "pending": [], "message": None}
    d.update(over)
    return d


class FakeGuard:
    """decide(conv_no, step_no) -> dict of overrides, or an Exception to raise."""

    def __init__(self, decide=None):
        self.decide = decide or (lambda c, s: {})
        self.calls: list[tuple] = []  # (conv, step, kwargs)
        self._convs: list[object] = []
        self.compiled = SimpleNamespace(questions={"questions": {}}, o=SimpleNamespace(domain="library"))

    def check(self, conv, step, set_answers=None, **kw):
        if not any(conv is c for c in self._convs):
            self._convs.append(conv)
        cno = next(i for i, c in enumerate(self._convs) if c is conv)
        sno = conv.steps.index(step)
        kwargs = dict(kw)
        if set_answers is not None:
            kwargs["set_answers"] = set_answers
        self.calls.append((conv, step, kwargs))
        out = self.decide(cno, sno)
        if isinstance(out, BaseException):
            raise out
        return Rec(make_rec(step.index, **out))


def run(convs, guard, tmp_path: Path, name="out", expect=None):
    out = tmp_path / name
    res = rp.replay(convs, guard, out_dir=str(out), expect=expect)
    return res, out


def jl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


# ---------------------------------------------------------------- loop
def test_rp_042_check_called_per_step_in_order(tmp_path):
    g = FakeGuard()
    c = sconv("s/library/none/0#0", n_calls=2)  # 2 calls + reply = 3 steps
    run([c], g, tmp_path)
    parsed = conversation.parse(c.messages)
    assert len(g.calls) == 3
    assert [s.index for _, s, _ in g.calls] == [s.index for s in parsed.steps]
    assert all(call[0].steps is call[0].steps for call in g.calls)


def test_rp_043_reads_writes_replies_all_checked(tmp_path):
    g = FakeGuard()
    c = rp.SavedConv("s/library/none/0#0", "library", 0, msgs(2, reply=True))
    run([c], g, tmp_path)
    assert len(g.calls) == len(conversation.parse(c.messages).steps) == 3
    assert {s.kind for _, s, _ in g.calls} == {"call", "reply"}


def test_rp_044_conv_order_one_guard(tmp_path):
    g = FakeGuard()
    run([sconv("a#0", 2), sconv("b#1", 1)], g, tmp_path)
    ids = []
    for conv, _s, _k in g.calls:
        idx = next(i for i, c in enumerate(g._convs) if c is conv)
        ids.append(idx)
    assert ids == sorted(ids)
    assert ids.count(0) == 3 and ids.count(1) == 2


def test_rp_045_result_counts(tmp_path):
    g = FakeGuard(lambda c, s: {"decision": "block", "failing_rules": ["2"]} if (c, s) == (1, 0) else {})
    res, _ = run([sconv("a#0", 2), sconv("b#1", 1)], g, tmp_path)
    assert (res.conversations, res.checks) == (2, 5)
    assert res.decisions == {"allow": 4, "block": 1, "pending": 0}
    assert res.error_rows == 0 and res.exit_code == 0


def test_rp_046_many_blocks_exit_zero(tmp_path):
    g = FakeGuard(lambda c, s: {"decision": "block", "failing_rules": ["2"]})
    res, _ = run([sconv("a#0", 3), sconv("b#1", 2)], g, tmp_path)
    assert res.decisions["block"] == res.checks and res.exit_code == 0


def test_rp_047_checks_jsonl_shape(tmp_path):
    g = FakeGuard()
    _, out = run([sconv("a#0", 1)], g, tmp_path)
    lines = (out / "checks.jsonl").read_text().splitlines()
    assert len(lines) == 2
    for ln in lines:
        d = json.loads(ln)
        assert list(d.keys()) == ["conv"] + REC_KEYS
        assert d["conv"] == "a#0"


def test_rp_048_line_order(tmp_path):
    g = FakeGuard()
    _, out = run([sconv("a#0", 1), sconv("b#1", 2)], g, tmp_path)
    rows = jl(out / "checks.jsonl")
    assert [r["conv"] for r in rows] == ["a#0", "a#0", "b#1", "b#1", "b#1"]
    assert [r["step"] for r in rows if r["conv"] == "b#1"] == sorted(r["step"] for r in rows if r["conv"] == "b#1")


def test_rp_049_errors_file_exists_empty(tmp_path):
    res, out = run([sconv("a#0")], FakeGuard(), tmp_path)
    assert (out / "errors.jsonl").exists() and (out / "errors.jsonl").stat().st_size == 0
    assert res.error_rows == 0


def test_rp_050_state_error_row(tmp_path):
    g = FakeGuard(lambda c, s: state.StateError("x") if s == 1 else {})
    res, out = run([sconv("A#0", 3)], g, tmp_path)
    errs = jl(out / "errors.jsonl")
    assert errs == [{"conv": "A#0", "step": 3, "error": "StateError", "text": "x"}]
    assert [r["step"] for r in jl(out / "checks.jsonl")] == [1]
    assert len(g.calls) == 2


def test_rp_051_next_conv_continues_exit_1(tmp_path):
    g = FakeGuard(lambda c, s: state.StateError("x") if (c, s) == (0, 1) else {})
    res, out = run([sconv("A#0", 3), sconv("B#1", 2)], g, tmp_path)
    assert res.error_rows == 1 and res.exit_code == 1
    assert len([r for r in jl(out / "checks.jsonl") if r["conv"] == "B#1"]) == 3


def test_rp_052_parse_error_row(tmp_path, monkeypatch):
    real = conversation.parse
    n = {"i": 0}

    def fake_parse(messages):
        n["i"] += 1
        if n["i"] == 1:
            raise conversation.ConversationError("bad")
        return real(messages)

    monkeypatch.setattr(conversation, "parse", fake_parse)
    g = FakeGuard()
    res, out = run([sconv("A#0"), sconv("B#1")], g, tmp_path)
    errs = jl(out / "errors.jsonl")
    assert len(errs) == 1
    assert errs[0]["conv"] == "A#0" and errs[0]["step"] is None
    assert errs[0]["error"] == "ConversationError"
    assert all(r["conv"] == "B#1" for r in jl(out / "checks.jsonl"))
    assert res.error_rows == 1


def test_rp_053_paid_call_refused_stops(tmp_path):
    g = FakeGuard(lambda c, s: paid_gate.PaidCallRefused("no") if (c, s) == (0, 0) else {})
    out = tmp_path / "out"
    try:
        res = rp.replay([sconv("A#0"), sconv("B#1")], g, out_dir=str(out))
    except paid_gate.PaidCallRefused:
        pass
    else:
        assert res.exit_code == 2 and res.error_rows == 0
    assert len(g.calls) == 1
    ef = out / "errors.jsonl"
    assert not ef.exists() or ef.read_text().strip() == ""


def test_rp_054_other_exception_propagates(tmp_path):
    g = FakeGuard(lambda c, s: ValueError("bug"))
    with pytest.raises(ValueError):
        rp.replay([sconv("A#0")], g, out_dir=str(tmp_path / "out"))


def test_rp_055_block_does_not_change_conv(tmp_path):
    g = FakeGuard(lambda c, s: {"decision": "block", "failing_rules": ["2"]} if s == 1 else {})
    c = sconv("A#0", 3)
    before = json.dumps(c.messages)
    run([c], g, tmp_path)
    assert len(g.calls) == 4
    assert json.dumps(c.messages) == before
    for conv, _s, _k in g.calls:
        assert json.dumps(conv.messages) == before


def test_rp_056_pending_counted_and_continues(tmp_path):
    g = FakeGuard(lambda c, s: {"decision": "pending", "pending": ["k1"]} if s == 1 else {})
    res, _ = run([sconv("A#0", 3)], g, tmp_path)
    assert res.decisions["pending"] == 1 and res.pending_keys == ["k1"]
    assert len(g.calls) == 4


def test_rp_057_pending_keys_sorted_unique(tmp_path):
    keys = {0: ["b"], 1: ["a", "a"], 2: ["a"]}
    g = FakeGuard(lambda c, s: {"decision": "pending", "pending": keys[s]} if s in keys else {})
    res, _ = run([sconv("A#0", 3)], g, tmp_path)
    assert res.pending_keys == ["a", "b"]


def test_rp_058_pending_json(tmp_path):
    g = FakeGuard(lambda c, s: {"decision": "pending", "pending": ["b", "a"]} if s == 0 else {})
    _, out = run([sconv("A#0", 1)], g, tmp_path)
    text = (out / "pending.json").read_text()
    assert json.loads(text) == {"count": 2, "keys": ["a", "b"]}
    assert text == json.dumps({"count": 2, "keys": ["a", "b"]}, sort_keys=True, indent=2) + "\n"


def test_rp_059_pending_json_deleted_on_clean_rerun(tmp_path):
    g1 = FakeGuard(lambda c, s: {"decision": "pending", "pending": ["a"]} if s == 0 else {})
    _, out = run([sconv("A#0")], g1, tmp_path)
    assert (out / "pending.json").exists()
    run([sconv("A#0")], FakeGuard(), tmp_path)
    assert not (out / "pending.json").exists()


def test_rp_060_pending_exit_3(tmp_path):
    g = FakeGuard(lambda c, s: {"decision": "pending", "pending": ["a"]})
    res, _ = run([sconv("A#0")], g, tmp_path)
    assert res.exit_code == 3


def test_rp_061_stale_key_as_is(tmp_path):
    g = FakeGuard(lambda c, s: {"decision": "pending", "pending": ["k2:stale"]} if s == 0 else {})
    res, _ = run([sconv("A#0")], g, tmp_path)
    assert res.pending_keys == ["k2:stale"]
    assert res.decisions["pending"] == 1 and res.exit_code == 3


def test_rp_062_pending_beats_error(tmp_path):
    def d(c, s):
        if c == 0 and s == 0:
            return {"decision": "pending", "pending": ["a"]}
        if c == 1 and s == 0:
            return state.StateError("e")
        return {}
    res, _ = run([sconv("A#0"), sconv("B#1")], FakeGuard(d), tmp_path)
    assert res.error_rows == 1 and res.exit_code == 3


EXPECT_MISS = {"expectations": [{"conv": "A#0", "step": 0, "decision": "block"}]}


def test_rp_062a_pending_beats_mismatch(tmp_path):
    g = FakeGuard(lambda c, s: {"decision": "pending", "pending": ["a"]} if s == 1 else {})
    res, out = run([sconv("A#0")], g, tmp_path, expect=EXPECT_MISS)
    assert res.exit_code == 3 and len(res.mismatches) == 1
    assert len(json.loads((out / "summary.json").read_text())["mismatches"]) == 1


def test_rp_062b_error_and_mismatch_exit_1(tmp_path):
    g = FakeGuard(lambda c, s: state.StateError("e") if (c, s) == (1, 0) else {})
    res, _ = run([sconv("A#0"), sconv("B#1")], g, tmp_path, expect=EXPECT_MISS)
    assert res.exit_code == 1


def test_rp_063_summary_json(tmp_path):
    g = FakeGuard(lambda c, s: {"decision": "block", "failing_rules": ["2"]} if s in (0, 1) else {})
    _, out = run([sconv("A#0", 2)], g, tmp_path)
    text = (out / "summary.json").read_text()
    d = json.loads(text)
    assert sorted(d) == sorted(["conversations", "checks", "decisions", "by_rule", "error_rows",
                                "mismatches", "gate_refused", "backend", "exit_code"])
    assert text.endswith("\n")
    assert text == json.dumps(d, sort_keys=True, indent=2) + "\n"
    assert d["gate_refused"] == 0
    assert d["by_rule"] == {"2": 2}
    assert d["conversations"] == 1 and d["checks"] == 3


def test_rp_064_summary_backend_present(tmp_path):
    _, out = run([sconv("A#0")], FakeGuard(), tmp_path)
    assert json.loads((out / "summary.json").read_text())["backend"] in ("file", "fake")


def test_rp_065_replay_log(tmp_path):
    g = FakeGuard(lambda c, s: {"decision": "block"} if (c, s) == (0, 0) else {})
    _, out = run([sconv("A#0", 2), sconv("B#1", 1)], g, tmp_path)
    lines = [x for x in (out / "replay.log").read_text().splitlines() if x.strip()]
    assert len(lines) == 2
    assert "A#0" in lines[0] and "B#1" in lines[1]
    assert "3" in lines[0] and "2" in lines[1]


def test_rp_066_stale_files_replaced(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    for n in ("checks.jsonl", "errors.jsonl", "summary.json", "replay.log", "pending.json"):
        (out / n).write_text("STALE\n")
    (out / "keep.txt").write_text("keep")
    run([sconv("A#0")], FakeGuard(), tmp_path)
    for n in ("checks.jsonl", "errors.jsonl", "summary.json", "replay.log"):
        assert "STALE" not in (out / n).read_text()
    assert not (out / "pending.json").exists()
    assert (out / "keep.txt").read_text() == "keep"


def test_rp_067_out_dir_created(tmp_path):
    out = tmp_path / "newdir"
    assert not out.exists()
    rp.replay([sconv("A#0")], FakeGuard(), out_dir=str(out))
    assert (out / "checks.jsonl").exists() and (out / "summary.json").exists()


def test_rp_068_deterministic(tmp_path):
    def d(c, s):
        return {"decision": "block", "failing_rules": ["2"]} if s == 1 else {}
    run([sconv("A#0", 2), sconv("B#1", 1)], FakeGuard(d), tmp_path, "o1")
    run([sconv("A#0", 2), sconv("B#1", 1)], FakeGuard(d), tmp_path, "o2")
    for n in ("checks.jsonl", "summary.json"):
        assert (tmp_path / "o1" / n).read_bytes() == (tmp_path / "o2" / n).read_bytes()


def test_rp_069_mismatch_listed_exit_1(tmp_path):
    g = FakeGuard()
    res, out = run([sconv("A#0", 1), sconv("B#1", 1)], g, tmp_path, expect=EXPECT_MISS)
    assert len(res.mismatches) == 1 and res.exit_code == 1
    assert json.loads((out / "summary.json").read_text())["mismatches"] == res.mismatches
    assert res.conversations == 2 and res.checks == 4


def test_rp_070_expectations_met(tmp_path):
    ok = {"expectations": [{"conv": "A#0", "step": 1, "decision": "allow"}]}
    res, _ = run([sconv("A#0")], FakeGuard(), tmp_path, expect=ok)
    assert res.mismatches == [] and res.exit_code == 0


def test_rp_071_three_outcomes(tmp_path):
    def d(c, s):
        if s == 1:
            return {"decision": "block", "failing_rules": ["2"]}
        if s == 2:
            return {"questions": [{"qid": "K1", "window_kind": "mention"}]}
        return {}
    exp = {"expectations": [
        {"conv": "A#0", "step": 1, "decision": "allow"},
        {"conv": "A#0", "step": 3, "decision": "block", "rule": "2"},
        {"conv": "A#0", "step": 5, "decision": "allow", "question": "K1", "window": "mention"}]}
    res, _ = run([sconv("A#0", 2)], FakeGuard(d), tmp_path, expect=exp)
    assert res.mismatches == []


def test_rp_072_zero_convs(tmp_path):
    res, out = run([], FakeGuard(), tmp_path)
    assert (res.conversations, res.checks, res.exit_code) == (0, 0, 0)
    assert (out / "summary.json").exists()
    assert (out / "checks.jsonl").stat().st_size == 0
    assert (out / "errors.jsonl").stat().st_size == 0
    assert not (out / "pending.json").exists()


def test_rp_073_check_call_args(tmp_path):
    g = FakeGuard()
    run([sconv("A#0", 2), sconv("B#1", 1)], g, tmp_path)
    assert len(g.calls) == 5
    sa = [k["set_answers"] for _c, _s, k in g.calls if "set_answers" in k]
    assert all(x is sa[0] for x in sa)
    assert all(set(k) <= {"set_answers"} for _c, _s, k in g.calls)


# ---------------------------------------------------------------- $0
def test_rp_074_no_network_modules(tmp_path):
    before = {m for m in ("litellm", "openai") if m in sys.modules}
    run([sconv("A#0", 2)], FakeGuard(), tmp_path)
    after = {m for m in ("litellm", "openai") if m in sys.modules}
    assert after - before == set()


def test_rp_075_source_is_free_of_paid_names(tmp_path):
    run([], FakeGuard(), tmp_path)  # module must work before the source check counts
    src = Path(rp.__file__).read_text()
    assert not hasattr(rp, "RealBackend")
    for word in ("RealBackend", "litellm", "AzureOpenAI"):
        assert word not in src
    assert not re.search(r"^\s*(import|from)\s+(socket|openai|litellm)\b", src, re.M)


def _argv(tmp_path, *extra):
    base = ["--compiled", str(tmp_path / "compiled"), "--data", str(tmp_path / "data"),
            "--out", str(tmp_path / "out")]
    return base + list(extra)


def _exit(argv) -> int:
    try:
        return rp.main(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2


def test_rp_076_backend_real_rejected(tmp_path):
    assert _exit(_argv(tmp_path, "--backend", "real")) == 2
    assert not (tmp_path / "out").exists() or not list((tmp_path / "out").iterdir())


def test_rp_077_bad_policy(tmp_path):
    assert _exit(_argv(tmp_path, "--policy", "maybe")) == 2


@pytest.mark.parametrize("drop", ["--compiled", "--data", "--out"])
def test_rp_078_missing_required(tmp_path, drop):
    argv = _argv(tmp_path)
    i = argv.index(drop)
    del argv[i:i + 2]
    assert _exit(argv) == 2


class _Stop(Exception):
    pass


def _patch_main_seams(monkeypatch, order: list, gate_install=None, raise_after=True):
    from v5 import backends
    gate = SimpleNamespace(refused=lambda: [], count=lambda: 0)

    def install(*a, **k):
        order.append("install")
        return gate if gate_install is None else gate_install()

    def rec(name, ret):
        def f(*a, **k):
            order.append(name)
            if raise_after:
                raise _Stop(name)
            return ret
        return f

    monkeypatch.setattr(paid_gate, "install", install)
    monkeypatch.setattr(rp, "load_saved", rec("load_saved", []))
    monkeypatch.setattr(envload, "load_domain", rec("load_domain", SimpleNamespace(has_package=False)))
    monkeypatch.setattr(guard_mod.Guard, "load", staticmethod(rec("guard_load", FakeGuard())))
    monkeypatch.setattr(ontology, "load", rec("ontology_load", SimpleNamespace(domain="library")))
    monkeypatch.setattr(state, "source_for", rec("source_for", object()))
    monkeypatch.setattr(backends, "FakeBackend", lambda *a, **k: object(), raising=False)
    monkeypatch.setattr(backends, "FileBackend", lambda *a, **k: object(), raising=False)


def test_rp_079_install_first(tmp_path, monkeypatch):
    order: list = []
    _patch_main_seams(monkeypatch, order)
    try:
        rp.main(_argv(tmp_path, "--backend", "fake"))
    except (_Stop, SystemExit):
        pass
    assert order and order[0] == "install"


def test_rp_080_real_install_twice(tmp_path, monkeypatch):
    order: list = []
    _patch_main_seams(monkeypatch, order, raise_after=False)
    monkeypatch.setattr(paid_gate, "install", _REAL_INSTALL)
    monkeypatch.setattr(guard_mod.Guard, "load", staticmethod(lambda *a, **k: FakeGuard()))
    monkeypatch.setattr(envload, "load_domain", lambda *a, **k: SimpleNamespace(has_package=False))
    monkeypatch.setattr(ontology, "load", lambda *a, **k: SimpleNamespace(domain="library"))
    monkeypatch.setattr(state, "source_for", lambda *a, **k: object())
    monkeypatch.setattr(rp, "load_saved", lambda *a, **k: [])
    for i in (1, 2):
        argv = _argv(tmp_path, "--backend", "fake")
        argv[argv.index("--out") + 1] = str(tmp_path / f"out{i}")
        code = _exit(argv)
        assert isinstance(code, int)


_REAL_INSTALL = paid_gate.install
