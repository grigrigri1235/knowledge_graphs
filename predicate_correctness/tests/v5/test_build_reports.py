"""build slice C2 (BLD-97..119, 122, 123): gate timing, reports, smoke, main, summary shape.
XG cases (BLD-120, 121, 124) live in test_build_xgroup_c.py."""
import json

import pytest

from g2_build_fakes import (
    SUMMARY_KEYS, install_default_fakes, make_chunk, make_compiled, make_cfg, make_dropped_rule,
    make_drop, make_o, make_rule, make_rule_set, make_stage1_result, make_stage1_stub, make_stub,
    make_tag_result, make_domain_inputs, read_summary, read_warnings, run_main, make_backend_class,
)


@pytest.fixture
def w(monkeypatch, tmp_path):
    return install_default_fakes(monkeypatch, tmp_path)


def go(tmp_path, **kw):
    from v5.build import run_build
    cfg = make_cfg(tmp_path, **kw)
    return run_build(cfg), cfg.out_dir


def interrupt(cls, status, chunk, partial=None):
    e = cls(status)
    e.status, e.chunk_id, e.partial = status, chunk, partial
    return e


def smoke_cfg(tmp_path, **kw):
    d = tmp_path / "drafts"
    d.mkdir(exist_ok=True)
    (d / "tags.json").write_text(json.dumps({"tools": []}))
    (d / "C1.json").write_text(json.dumps({"rules": [], "no_rule_reason": "x"}))
    kw.setdefault("drafts_dir", d)
    return make_cfg(tmp_path, backend="canned", smoke=True, **kw)


def run_cfg(cfg):
    from v5.build import run_build
    return run_build(cfg), cfg.out_dir


def raising(e):
    return e


# ---------------------------------------------------------------- BLD-97
@pytest.mark.parametrize("cid,make,reason", [
    ("aborted", lambda: interrupt(__import__("v5.stage1", fromlist=["x"]).Stage1Aborted, "aborted at C1", "C1"), "aborted at C1"),
    ("pending", lambda: interrupt(__import__("v5.stage1", fromlist=["x"]).Stage1Pending, "pending at C1", "C1"), "pending at C1"),
])
def test_BLD_97_stop_before_end_no_check(w, tmp_path, cid, make, reason):
    w.stage1 = make()
    r, out = go(tmp_path)
    assert "check" not in w.calls
    assert r.summary["reasons"] == [reason]


def test_BLD_97_stage2_error_no_check(w, tmp_path):
    from v5.stage2 import Stage2Error
    w.raise_in["compile"] = Stage2Error("x")
    r, out = go(tmp_path)
    assert "check" not in w.calls
    assert r.summary["reasons"] == ["internal error: Stage2Error"]


# ---------------------------------------------------------------- BLD-98
@pytest.mark.parametrize("n", [1, 5, 6])
def test_BLD_98_gate_exit_still_writes_compiled(w, tmp_path, n):
    if n == 1:
        w.check_result = ["p"]
    elif n == 5:
        w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X")], added_parts=2)
    else:
        w.stage1 = make_stage1_result(dropped_rules=[make_dropped_rule()])
    r, out = go(tmp_path)
    assert r.exit_code == n
    assert "write" in w.calls
    assert not (out / "compiled" / "build_ok.json").exists()


# ---------------------------------------------------------------- BLD-99
def test_BLD_99_five_drops_still_exit_6_no_accept_flag(w, tmp_path):
    from v5.build import BuildArgError, parse_args
    w.stage1 = make_stage1_result(dropped_rules=[make_dropped_rule(f"R{i}") for i in range(5)])
    r, _ = go(tmp_path)
    assert r.exit_code == 6
    with pytest.raises(BuildArgError):
        parse_args(["--domain", "airline", "--accept", "R1"])


# ---------------------------------------------------------------- BLD-100/101
@pytest.mark.parametrize("ids,folded", [(["C1.r1"], None), (["C1.r1", "C9.r9"], None), (["C1.x1"], ["C1.x1"])],
                         ids=["one", "unkept_id", "folded"])
def test_BLD_100_rules_reaching_stub_percent_of_kept(w, tmp_path, ids, folded):
    rs = make_rule_set(4)
    if folded:
        rs["rules"][1]["folded"] = folded
    w.stage1 = make_stage1_result(rules_reaching_stub=ids)
    w.compiled = make_compiled(rule_set=rs)
    r, out = go(tmp_path)
    assert r.summary["rules_reaching_stub"] == 25.0
    assert isinstance(r.summary["rules_reaching_stub"], float)
    assert r.exit_code == 0


@pytest.mark.parametrize("ids", [[], ["C1.r1"]], ids=["empty", "dropped_by_stage2"])
def test_BLD_101_zero_rules(w, tmp_path, ids):
    w.stage1 = make_stage1_result(rules=[], rules_reaching_stub=ids)
    w.compiled = make_compiled(rule_set=make_rule_set(0, dispositions=[]))
    r, out = go(tmp_path)
    assert r.summary["rules_reaching_stub"] == 0.0
    assert isinstance(r.summary["rules_reaching_stub"], float)
    assert r.exit_code == 6
    assert "no rules" in r.summary["reasons"]


# ---------------------------------------------------------------- BLD-102..105
def disp(sentence, d, rule_ids=()):
    return {"sentence": sentence, "disposition": d, "rule_ids": list(rule_ids), "reason": "",
            "model_rule_ids": []}


def test_BLD_102_uncited_no_rule(w, tmp_path):
    w.chunks = [make_chunk("C1", ("S1", "S2", "S3"))]
    w.compiled = make_compiled(rule_set=make_rule_set(1, dispositions=[
        disp("S1", "rule", ["1"]), disp("S2", "no_rule"), disp("S3", "no_rule")]))
    r, _ = go(tmp_path)
    assert r.summary["uncited_sentences"] == {"C1": ["S2", "S3"]}
    assert r.exit_code == 0


def test_BLD_103_exception_counts_as_cited(w, tmp_path):
    w.compiled = make_compiled(rule_set=make_rule_set(1, dispositions=[
        disp("S1", "exception", ["1"]), disp("S2", "no_rule")]))
    r, _ = go(tmp_path)
    assert r.summary["uncited_sentences"] == {"C1": ["S2"]}


def test_BLD_104_lost_chunk_left_out(w, tmp_path):
    w.chunks = [make_chunk("C1", ("S1", "S2")), make_chunk("C2", ("S3",))]
    w.stage1 = make_stage1_result(status="incomplete", lost_chunks=["C2"], lost_sentences={"C2": ["S3"]})
    w.compiled = make_compiled(rule_set=make_rule_set(1, dispositions=[
        disp("S3", "no_rule"), disp("S1", "rule", ["1"])]))
    r, _ = go(tmp_path)
    assert "C2" not in r.summary["uncited_sentences"]
    assert r.summary["lost_sentences"] == {"C2": ["S3"]}


def test_BLD_105_never_written_rule_not_a_drop(w, tmp_path):
    w.compiled = make_compiled(rule_set=make_rule_set(1, dispositions=[
        disp("S1", "rule", ["1"]), disp("S2", "no_rule")]))
    r, _ = go(tmp_path)
    assert r.summary["uncited_sentences"] == {"C1": ["S2"]}
    assert "dropped rule" not in r.summary["reasons"]
    assert r.exit_code == 0


# ---------------------------------------------------------------- BLD-106..110
def test_BLD_106_unknown_effect_tools(w, tmp_path):
    w.unknown_effect_tools = ["x_tool"]
    r, _ = go(tmp_path)
    assert r.summary["unknown_effect_tools"] == ["x_tool"]
    assert r.exit_code == 0


def test_BLD_107_unchecked_reads(w, tmp_path):
    w.stage1 = make_stage1_result(unchecked_reads=3)
    r, _ = go(tmp_path)
    assert r.summary["unchecked_reads"] == 3
    assert r.exit_code == 0


def test_BLD_108_stage0_fallback_lines(w, tmp_path):
    w.stage0_log = ["stage0: row_ignored: t1: d", "stage0: tool_unclear: t2: d", "stage0: tool_ok: t3: d"]
    r, out = go(tmp_path)
    assert r.summary["stage0_fallback_lines"] == 2
    assert (out / "stage0.log").exists()


def test_BLD_109_report_only_keys_no_gate(w, tmp_path):
    w.unknown_effect_tools = ["x"]
    w.stage1 = make_stage1_result(unchecked_reads=4, rules_reaching_stub=["C1.r1"])
    w.stage0_log = ["stage0: row_ignored: t: d"]
    w.compiled = make_compiled(rule_set=make_rule_set(1, dispositions=[
        disp("S1", "rule", ["1"]), disp("S2", "no_rule")]))
    r, _ = go(tmp_path)
    assert r.exit_code == 0


@pytest.mark.parametrize("status", ["complete", "incomplete"])
def test_BLD_110_stage1_status(w, tmp_path, status):
    if status == "incomplete":
        w.stage1 = make_stage1_result(status=status, lost_chunks=["C2"], lost_sentences={"C2": ["S3"]})
    r, out = go(tmp_path)
    assert r.summary["stage1_status"] == status
    assert read_summary(out)["stage1_status"] == status


# ---------------------------------------------------------------- smoke 111..117
def test_BLD_111_smoke_clean(w, tmp_path):
    cfg = smoke_cfg(tmp_path)
    r, out = run_cfg(cfg)
    import v5.backends as b
    inst = b.CannedDraftBackend.instances
    assert r.exit_code == 0
    assert inst
    keys = set(inst[-1].mapping)
    assert {"stage1_C1", "tag_airline"} <= keys


def _norm(v):
    return json.loads(v) if isinstance(v, str) else v


def test_BLD_112_smoke_no_draft_default(w, tmp_path):
    w.chunks = [make_chunk("C1", ("S1", "S2")), make_chunk("C2", ("S3",))]
    cfg = smoke_cfg(tmp_path)
    r, out = run_cfg(cfg)
    import v5.backends as b
    m = b.CannedDraftBackend.instances[-1].mapping
    assert _norm(m["stage1_C2"]) == {"rules": [], "no_rule_reason": "smoke: no draft"}
    assert r.exit_code == 0
    assert r.summary["dropped_rules"] == [] and r.summary["lost_sentences"] == {}


def test_BLD_113_smoke_problem_exit_1(w, tmp_path):
    w.check_result = ["p"]
    r, _ = run_cfg(smoke_cfg(tmp_path))
    assert r.exit_code == 1
    assert "cross-file problem" in r.summary["reasons"]


def test_BLD_114_smoke_drop_exit_1(w, tmp_path):
    w.stage1 = make_stage1_result(dropped_rules=[make_dropped_rule()])
    r, _ = run_cfg(smoke_cfg(tmp_path))
    assert r.exit_code == 1
    assert "dropped rule" in r.summary["reasons"]


def test_BLD_114_smoke_rate_above_limit_exit_1(w, tmp_path):
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X")], added_parts=2)
    r, _ = run_cfg(smoke_cfg(tmp_path))
    assert r.exit_code == 1
    assert "stub rate above limit" in r.summary["reasons"]


def test_BLD_115_smoke_stub_below_limit_exit_1(w, tmp_path):
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X")], added_parts=1000)
    r, _ = run_cfg(smoke_cfg(tmp_path))
    assert r.exit_code == 1


@pytest.mark.parametrize("kind,code", [("pending", 3), ("aborted", 2)])
def test_BLD_116_smoke_pending_aborted_not_mapped(w, tmp_path, kind, code):
    import v5.stage1 as s1
    cls = s1.Stage1Pending if kind == "pending" else s1.Stage1Aborted
    w.stage1 = interrupt(cls, f"{kind} at C1", "C1")
    r, _ = run_cfg(smoke_cfg(tmp_path))
    assert r.exit_code == code


def test_BLD_117_no_sentences_no_draft_not_served(w, tmp_path):
    w.chunks = [make_chunk("C1", ("S1", "S2")), make_chunk("C2", ())]
    r, _ = run_cfg(smoke_cfg(tmp_path))
    import v5.backends as b
    assert "stage1_C2" not in b.CannedDraftBackend.instances[-1].mapping


# ---------------------------------------------------------------- main 118, 119
def test_BLD_118_main_ok(w, tmp_path, capsys):
    code, lines, err = run_main(["--domain", "airline", "--out", str(tmp_path / "o")], capsys)
    assert code == 0
    assert lines[-1] == "build: exit 0"


def _case_drop(w):
    w.stage1 = make_stage1_result(dropped_rules=[make_dropped_rule("R1", "A", reason="why")])
    return "DROPPED RULE R1 A: why"


def _case_rate(w):
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X"), make_stage1_stub("Y")], added_parts=10)
    return "STUB RATE 20.00% above limit 10.00%"


def _case_pending(w):
    import v5.stage1 as s1
    w.stage1 = interrupt(s1.Stage1Pending, "pending at C1", "C1")
    return "PENDING at C1"


def _case_aborted(w):
    import v5.stage1 as s1
    w.stage1 = interrupt(s1.Stage1Aborted, "aborted at C1", "C1")
    return None


@pytest.mark.parametrize("n,case", [(6, _case_drop), (5, _case_rate), (3, _case_pending), (2, _case_aborted)])
def test_BLD_119_main_report_lines(w, tmp_path, capsys, n, case):
    line = case(w)
    code, lines, err = run_main(["--domain", "airline", "--out", str(tmp_path / "o")], capsys)
    assert code == n
    assert lines[-1] == f"build: exit {n}"
    if line:
        assert line in lines
        assert lines.index(line) < len(lines) - 1


# ---------------------------------------------------------------- BLD-122
EMPTY = {"stage1_status": None, "rules": 0, "dropped_rules": [], "lost_sentences": {}, "stubs": [],
         "uncited_sentences": {}, "problems": [], "unchecked_reads": 0, "stage0_fallback_lines": 0}


def _stage0_error(w):
    from v5.stage0 import Stage0Error
    w.raise_in["build_o"] = Stage0Error("x")
    return 2


def _tagger_pending(w):
    from v5.backends import AnswerPending
    w.raise_in["get_tags"] = AnswerPending("tag_airline", __import__("pathlib").Path("x"))
    return 3


@pytest.mark.parametrize("setup", [_stage0_error, _tagger_pending])
def test_BLD_122_summary_shape_on_early_stop(w, tmp_path, setup):
    n = setup(w)
    r, out = go(tmp_path)
    assert r.exit_code == n
    for s in (r.summary, read_summary(out)):
        assert list(s) == SUMMARY_KEYS
        for k, v in EMPTY.items():
            assert s[k] == v, k


# ---------------------------------------------------------------- BLD-123
def test_BLD_123_canned_without_smoke_drop_exit_6(w, tmp_path):
    w.stage1 = make_stage1_result(dropped_rules=[make_dropped_rule()])
    d = tmp_path / "drafts"
    d.mkdir()
    (d / "tags.json").write_text(json.dumps({"tools": []}))
    cfg = make_cfg(tmp_path, backend="canned", smoke=False, drafts_dir=d)
    r, _ = run_cfg(cfg)
    assert r.exit_code == 6
