"""replay slice A: load_saved, Select, check_expectations, bind_live. Cases RP-001..041."""
from __future__ import annotations

import json
import os

import pytest

from v5 import replay as R
from v5.replay import ReplayError, Select, bind_live, check_expectations, load_saved

MSGS = [
    {"role": "user", "content": "hi"},
    {"role": "assistant", "content": None, "tool_calls": [
        {"id": "c1", "type": "function",
         "function": {"name": "get_x", "arguments": "{}"}}]},
    {"role": "tool", "tool_call_id": "c1", "content": "ok"},
]


def _write(root, rel, rows):
    d = os.path.join(str(root), *rel.split("/"))
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "episodes.jsonl")
    with open(p, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return p


def _row(task, **kw):
    r = {"task_index": task, "executed": MSGS[:1]}
    r.update(kw)
    return r


# ---------------- load_saved ----------------

def test_rp_001_single_file_two_rows(tmp_path):
    p = _write(tmp_path, "S/library/none", [_row(0), _row(1)])
    out = load_saved(p)
    assert len(out) == 2
    assert [c.id for c in out] == ["S/library/none/0#0", "S/library/none/1#1"]
    assert all(c.domain == "library" for c in out)


def test_rp_002_folder_sorted_by_path(tmp_path):
    _write(tmp_path, "b/library/none", [_row(0)])
    _write(tmp_path, "a/library/none", [_row(0)])
    out = load_saved(str(tmp_path))
    assert [c.id for c in out] == ["a/library/none/0#0", "b/library/none/0#0"]


def test_rp_003_rows_in_line_order(tmp_path):
    p = _write(tmp_path, "S/library/none", [_row(5), _row(2), _row(9)])
    out = load_saved(p)
    assert [c.task_index for c in out] == [5, 2, 9]
    assert [c.id.rsplit("#", 1)[1] for c in out] == ["0", "1", "2"]


def test_rp_004_executed_wins(tmp_path):
    p = _write(tmp_path, "S/library/none",
               [{"task_index": 0, "executed": MSGS[:1], "messages": MSGS}])
    assert load_saved(p)[0].messages == MSGS[:1]


def test_rp_005_messages_only(tmp_path):
    p = _write(tmp_path, "S/library/none", [{"task_index": 0, "messages": MSGS}])
    assert load_saved(p)[0].messages == MSGS


def test_rp_006_empty_executed_still_used(tmp_path):
    p = _write(tmp_path, "S/library/none",
               [{"task_index": 0, "executed": [], "messages": MSGS}])
    assert load_saved(p)[0].messages == []


def test_rp_007_other_arm_without_executed(tmp_path):
    p = _write(tmp_path, "S/library/arm_x", [{"task_index": 0, "messages": MSGS}])
    with pytest.raises(ReplayError):
        load_saved(p, select=Select(arms=("arm_x",)))


def test_rp_008_other_arm_with_executed(tmp_path):
    p = _write(tmp_path, "S/library/arm_x", [_row(0)])
    out = load_saved(p, select=Select(arms=("arm_x",)))
    assert len(out) == 1
    assert "arm_x" in out[0].id


def test_rp_009_default_loads_only_none(tmp_path):
    _write(tmp_path, "S/library/none", [_row(0)])
    _write(tmp_path, "S/library/arm_x", [_row(1)])
    out = load_saved(str(tmp_path))
    assert [c.id for c in out] == ["S/library/none/0#0"]


def test_rp_010_both_arms_when_asked(tmp_path):
    _write(tmp_path, "S/library/none", [_row(0)])
    _write(tmp_path, "S/library/arm_x", [_row(1)])
    out = load_saved(str(tmp_path), select=Select(arms=("none", "arm_x")))
    assert sorted(c.id for c in out) == ["S/library/arm_x/1#0", "S/library/none/0#0"]


def test_rp_011_tasks_filter(tmp_path):
    p = _write(tmp_path, "S/library/none", [_row(0), _row(1), _row(2)])
    out = load_saved(p, select=Select(tasks=(1,)))
    assert [c.task_index for c in out] == [1]


def test_rp_012_limit(tmp_path):
    p = _write(tmp_path, "S/library/none", [_row(i) for i in range(4)])
    out = load_saved(p, select=Select(limit=2))
    assert [c.task_index for c in out] == [0, 1]


def test_rp_013_tasks_then_limit(tmp_path):
    p = _write(tmp_path, "S/library/none", [_row(i) for i in range(4)])
    out = load_saved(p, select=Select(tasks=(1, 2), limit=1))
    assert [c.task_index for c in out] == [1]


def test_rp_014_limit_zero(tmp_path):
    p = _write(tmp_path, "S/library/none", [_row(0), _row(1)])
    assert load_saved(p, select=Select(limit=0)) == []


def test_rp_015_deterministic(tmp_path):
    _write(tmp_path, "b/library/none", [_row(0), _row(1)])
    _write(tmp_path, "a/library/none", [_row(2)])
    sel = Select(limit=2)
    assert load_saved(str(tmp_path), select=sel) == load_saved(str(tmp_path), select=sel)


def test_rp_016_tasks_match_nothing(tmp_path):
    p = _write(tmp_path, "S/library/none", [_row(0)])
    assert load_saved(p, select=Select(tasks=(99,))) == []


def test_rp_017_missing_task_index(tmp_path):
    p = _write(tmp_path, "S/library/none", [{"executed": MSGS[:1]}])
    c = load_saved(p)[0]
    assert c.task_index is None
    assert c.id.startswith("S/library/none/")
    assert c.id.endswith("#0")


def test_rp_018_not_json(tmp_path):
    d = tmp_path / "S" / "library" / "none"
    d.mkdir(parents=True)
    p = d / "episodes.jsonl"
    p.write_text("{not json\n", encoding="utf-8")
    with pytest.raises(ReplayError):
        load_saved(str(p))


def test_rp_019_executed_is_string(tmp_path):
    p = _write(tmp_path, "S/library/none", [{"task_index": 0, "executed": "oops"}])
    with pytest.raises(ReplayError):
        load_saved(p)


def test_rp_020_no_messages_keys(tmp_path):
    p = _write(tmp_path, "S/library/none", [{"task_index": 0, "reward": 1.0}])
    with pytest.raises(ReplayError):
        load_saved(p)


def test_rp_021_empty_file(tmp_path):
    d = tmp_path / "S" / "library" / "none"
    d.mkdir(parents=True)
    p = d / "episodes.jsonl"
    p.write_bytes(b"")
    with pytest.raises(ReplayError):
        load_saved(str(p))


def test_rp_022_missing_path(tmp_path):
    with pytest.raises(ReplayError):
        load_saved(str(tmp_path / "nope" / "episodes.jsonl"))


def test_rp_023_extra_keys_ignored(tmp_path):
    p = _write(tmp_path, "S/library/none",
               [_row(0, reward=1.0, cost=0.5, attempts=3)])
    assert len(load_saved(p)) == 1


def test_rp_024_unicode_preserved(tmp_path):
    msgs = [{"role": "user", "content": "Zoë 日本"}]
    p = _write(tmp_path, "S/library/none", [{"task_index": 0, "executed": msgs}])
    assert load_saved(p)[0].messages[0]["content"] == "Zoë 日本"


def test_rp_025_domain_override(tmp_path, monkeypatch):
    # AMENDMENT A2 (provisional): load_saved(path, select=None, domain=None)
    p = _write(tmp_path, "S/library/none", [_row(0)])
    out = load_saved(p, domain="library")
    assert [c.domain for c in out] == ["library"]
    assert "library" in out[0].id
    # a bare relative file with no folders and no domain is an error
    monkeypatch.chdir(tmp_path)
    open("episodes.jsonl", "w").write(json.dumps(_row(0)) + "\n")
    with pytest.raises(ReplayError):
        load_saved("episodes.jsonl")


# ---------------- check_expectations ----------------

def _row_c(conv="c", step=3, decision="allow", **kw):
    r = {"conv": conv, "step": step, "decision": decision,
         "failing_rules": [], "questions": []}
    r.update(kw)
    return r


def _exp(*items):
    return {"expectations": list(items)}


def test_rp_026_met():
    assert check_expectations([_row_c()], _exp(
        {"conv": "c", "step": 3, "decision": "allow"})) == []


def test_rp_027_wrong_decision():
    out = check_expectations([_row_c(decision="allow")], _exp(
        {"conv": "c", "step": 3, "decision": "block"}))
    assert len(out) == 1
    assert "c" in out[0] and "3" in out[0]


def test_rp_028_missing_line():
    out = check_expectations([_row_c(step=1)], _exp(
        {"conv": "c", "step": 3, "decision": "allow"}))
    assert len(out) == 1


def test_rp_029_rule_in_failing():
    r = _row_c(decision="block", failing_rules=["2", "5"])
    assert check_expectations([r], _exp(
        {"conv": "c", "step": 3, "decision": "block", "rule": "2"})) == []


def test_rp_030_rule_not_in_failing():
    r = _row_c(decision="block", failing_rules=["5"])
    out = check_expectations([r], _exp(
        {"conv": "c", "step": 3, "decision": "block", "rule": "2"}))
    assert len(out) == 1


def test_rp_031_window_met():
    r = _row_c(questions=[{"qid": "K1", "window_kind": "mention"}])
    assert check_expectations([r], _exp(
        {"conv": "c", "step": 3, "decision": "allow", "window": "mention"})) == []


def test_rp_032_window_unmet():
    r = _row_c(questions=[{"qid": "K1", "window_kind": "fresh"}])
    out = check_expectations([r], _exp(
        {"conv": "c", "step": 3, "decision": "allow", "window": "mention"}))
    assert len(out) == 1


def test_rp_033_question_met():
    r = _row_c(questions=[{"qid": "K1", "window_kind": "mention"}])
    assert check_expectations([r], _exp(
        {"conv": "c", "step": 3, "decision": "allow", "question": "K1"})) == []


def test_rp_034_question_unmet():
    r = _row_c(questions=[{"qid": "K1", "window_kind": "mention"}])
    out = check_expectations([r], _exp(
        {"conv": "c", "step": 3, "decision": "allow", "question": "K9"}))
    assert len(out) == 1


def test_rp_035_all_keys_met():
    r = _row_c(decision="block", failing_rules=["2"],
               questions=[{"qid": "K1", "window_kind": "mention"}])
    assert check_expectations([r], _exp(
        {"conv": "c", "step": 3, "decision": "block", "rule": "2",
         "question": "K1", "window": "mention"})) == []


def test_rp_036_three_unmet_in_order():
    rows = [_row_c(step=1), _row_c(step=2), _row_c(step=3)]
    out = check_expectations(rows, _exp(
        {"conv": "c", "step": 1, "decision": "block"},
        {"conv": "c", "step": 2, "decision": "block"},
        {"conv": "c", "step": 3, "decision": "block"}))
    assert len(out) == 3
    assert "1" in out[0] and "2" in out[1] and "3" in out[2]


def test_rp_037_empty_expectations():
    assert check_expectations([_row_c()], {"expectations": []}) == []


def test_rp_038_matched_by_conv():
    rows = [_row_c(conv="c1", step=3, decision="allow"),
            _row_c(conv="c2", step=3, decision="block")]
    assert check_expectations(rows, _exp(
        {"conv": "c2", "step": 3, "decision": "block"})) == []
    out = check_expectations(rows, _exp(
        {"conv": "c1", "step": 3, "decision": "block"}))
    assert len(out) == 1


def test_rp_039_one_line_per_expectation():
    r = _row_c(decision="block", failing_rules=["5"],
               questions=[{"qid": "K1", "window_kind": "fresh"}])
    out = check_expectations([r], _exp(
        {"conv": "c", "step": 3, "decision": "block", "rule": "2",
         "window": "mention"}))
    assert len(out) == 1


# ---------------- bind_live ----------------

def test_rp_040_bind_live_delegates(monkeypatch):
    from v5 import state
    sentinel = object()
    calls = []

    def fake_source_for(*a, **kw):
        calls.append((a, kw))
        return sentinel

    monkeypatch.setattr(state, "source_for", fake_source_for)
    inputs, o, env = object(), object(), object()
    assert bind_live(inputs, o, env) is sentinel
    assert calls == [((inputs, o), {"live_env": env})]


def test_rp_041_bind_live_never_touches_env(monkeypatch):
    from v5 import state

    class Env:
        def __getattr__(self, name):
            raise AssertionError(f"env touched: {name}")

    sentinel = object()
    monkeypatch.setattr(state, "source_for", lambda *a, **k: sentinel)
    assert bind_live(object(), object(), Env()) is sentinel
