"""Part 4 round 2: RV4-1 (tagged record-free write gets wide chat), exit-2 prints its reason."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from e2e_kit import build, check_last, _draft, question_item, rule
import test_p4_fix2_transfer_branch as F

PC = Path(__file__).resolve().parents[2]
PY = os.path.expanduser("~/.venvs/v5/bin/python")


@pytest.mark.parametrize("tag", ["create", "update"])
def test_RV4_1_wide_chat_for_tagged_record_free_write(tmp_path, tag):
    env = F._env()
    from v5 import splitter
    chunks = splitter.split(F.POL.read_text())
    c8, s8 = F._find(chunks, "request cannot be handled within the scope of your actions")
    d8 = _draft()
    d8["question_items"].append(question_item("request_outside_agent_scope", F.SCOPE_ASK, F.SCOPE_SECOND, [s8]))
    d8["rules"].append(rule("r1", "transfer_to_human_agents", "request_outside_agent_scope", [s8]))
    tags = dict(F.TAGS)
    tags["transfer_to_human_agents"] = {"tag": tag, "target_type": "user"}
    tf = tmp_path / "tags.json"
    tf.write_text(json.dumps(tags))
    res = build("airline", env, F.POL, {c8: d8}, tf, tmp_path / "out")
    assert res.exit_code == 0, res.summary

    class T:
        pass
    t = T()
    t.out, t.env = tmp_path / "out", env
    fn = F.Rec(scope="no", cancel="no")
    rec = check_last(F._guard(t, fn), F._long_chat(6))
    assert any(q["window_type"] == "wide_chat" for q in rec.questions), rec.questions


def test_build_exit2_prints_reason(tmp_path):
    out = tmp_path / "stray_dir"
    out.mkdir()
    (out / "stray.txt").write_text("x")
    envv = dict(os.environ, TAU_BENCH_DIR="/home/azureuser/opt/tau-bench-59a200c/tau_bench/envs")
    p = subprocess.run([PY, "-m", "v5.build", "--domain", "airline", "--out", str(out)],
                       cwd=PC, env=envv, capture_output=True, text=True)
    assert p.returncode == 2, (p.returncode, p.stderr)
    assert "not a build dir" in p.stderr, p.stderr
    assert sorted(x.name for x in out.iterdir()) == ["stray.txt"]


def _sysp():
    from test_stage1_c import sysp
    return sysp()


def test_P7_1_no_parent_writes_rule():
    s = _sysp()
    assert "Never drop it because it has no parent" in s
    assert "is needed or allowed in some case" not in s


def test_P7_2_exception_subtype_null_for_record_free():
    s = _sysp()
    assert "unless its action names no record" in s
    assert "(a subtype of O) together" not in s


def test_P7_3_hours_since_in_p7_and_p10():
    assert _sysp().count("hours_since(x) <= N") == 2


def test_P7_4_r3_pins_hold():
    s = _sysp()
    for ph in ("names no record", "shown_all('type')", "no tool of O can carry out",
               "only arguments are free text"):
        assert ph in s, ph


# R9 (ar_rulings_part4 9b)
def test_P9_1_once_for_each_action():
    assert "once for each action the sentence names" in _sysp()


def test_P9_2_first_action_citation_not_second():
    assert "does not cover the second action" in _sysp()


def test_P9_3_p7_still_hold():
    test_P7_1_no_parent_writes_rule()
    test_P7_2_exception_subtype_null_for_record_free()
    test_P7_3_hours_since_in_p7_and_p10()
    test_P7_4_r3_pins_hold()
