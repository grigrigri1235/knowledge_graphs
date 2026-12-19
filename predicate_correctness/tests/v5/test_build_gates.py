"""build gates, rates, stubs (BLD-70..96). Seam fakes only; no network."""
from __future__ import annotations

import pytest

from g2_build_fakes import (
    SUMMARY_KEYS, install_default_fakes, make_cfg, make_chunk, make_compiled, make_drop,
    make_dropped_rule, make_rule, make_rule_set, make_stage1_result, make_stage1_stub, make_stub,
    run_main,
)


def _run(w, tmp_path, **cfgkw):
    from v5.build import run_build
    return run_build(make_cfg(tmp_path, **cfgkw))


@pytest.fixture
def w(monkeypatch, tmp_path):
    return install_default_fakes(monkeypatch, tmp_path)


def _res(w, tmp_path, **kw):
    return _run(w, tmp_path, **kw)


def _interrupt(kind, status, chunk="C1"):
    from v5 import stage1
    cls = stage1.Stage1Aborted if kind == "abort" else stage1.Stage1Pending
    e = cls()
    e.status, e.chunk_id, e.partial = status, chunk, make_stage1_result()
    return e


def test_BLD_70_ok_world(w, tmp_path):
    r = _res(w, tmp_path)
    s = r.summary
    assert r.exit_code == 0 and s["failed"] is False and s["pending"] is False
    assert s["reasons"] == [] and s["rules"] == 2 and s["stub_rate"] == 0.0 and s["gate_refused"] == 0


def test_BLD_71_stage1_drop(w, tmp_path, capsys, monkeypatch):
    d = make_dropped_rule("R1", "A", ("S1",), "bad reason", ["p"])
    w.stage1 = make_stage1_result(dropped_rules=[d])
    code, out, _ = run_main(["--domain", "airline", "--out", str(tmp_path / "out")], capsys)
    assert code == 6
    assert "DROPPED RULE R1 A: bad reason" in out
    s = __import__("json").loads((tmp_path / "out" / "summary.json").read_text())
    assert s["reasons"] == ["dropped rule"] and s["dropped_rules"] == [d] and s["failed"] is True
    assert not (tmp_path / "out" / "compiled" / "build_ok.json").exists()


def test_BLD_72_stage2_drop(w, tmp_path):
    w.stage1 = make_stage1_result(rules=[make_rule("C1.r1", sentences=("S1",), action="A"),
                                          make_rule("C1.r2", sentences=("S2",))])
    w.compiled = make_compiled(rule_set=make_rule_set(1), drops=[make_drop("C1.r2", "C1", "why")])
    r = _res(w, tmp_path)
    assert r.exit_code == 6
    e = r.summary["dropped_rules"]
    assert len(e) == 1
    assert e[0]["id"] == "C1.r2" and e[0]["sentences"] == ["S2"] and e[0]["reason"] == "why"
    assert e[0]["problems"] == [] and e[0]["action"] == "A"
    assert r.summary["rules"] == 1


def test_BLD_73_order_and_lines(w, tmp_path, capsys):
    d1 = make_dropped_rule("R1", "A", ("S1",), "one")
    w.stage1 = make_stage1_result(dropped_rules=[d1], rules=[make_rule("C1.r2", sentences=("S2",), action="B")])
    w.compiled = make_compiled(rule_set=make_rule_set(0), drops=[make_drop("C1.r2", "C1", "two")])
    code, out, _ = run_main(["--domain", "airline", "--out", str(tmp_path / "out")], capsys)
    s = __import__("json").loads((tmp_path / "out" / "summary.json").read_text())
    assert code == 6
    assert [e["id"] for e in s["dropped_rules"]] == ["R1", "C1.r2"]
    lines = [l for l in out if l.startswith("DROPPED RULE")]
    assert lines == ["DROPPED RULE R1 A: one", "DROPPED RULE C1.r2 B: two"]


def test_BLD_74_respond_drop_reason_verbatim(w, tmp_path, capsys):
    w.stage1 = make_stage1_result(rules=[make_rule("C1.r1", action="Respond")])
    w.compiled = make_compiled(rule_set=make_rule_set(0), drops=[make_drop("C1.r1", "C1", "respond text xyz")])
    code, out, _ = run_main(["--domain", "airline", "--out", str(tmp_path / "out")], capsys)
    assert code == 6
    assert any("respond text xyz" in l and l.startswith("DROPPED RULE") for l in out)


def test_BLD_75_dropped_in_lost_chunk(w, tmp_path):
    w.stage1 = make_stage1_result(status="incomplete", lost_chunks=["C2"], lost_sentences={"C2": ["S3"]},
                                  dropped_rules=[make_dropped_rule("R1")])
    r = _res(w, tmp_path)
    assert r.exit_code == 6
    assert "dropped rule" in r.summary["reasons"] and "lost chunk" in r.summary["reasons"]
    assert [e["id"] for e in r.summary["dropped_rules"]] == ["R1"]


def test_BLD_76_dropped_helper_alone(w, tmp_path):
    h = {"name": "h1", "chunk": "C1", "reason": "bad"}
    w.stage1 = make_stage1_result(dropped_helpers=[h])
    r = _res(w, tmp_path)
    assert r.exit_code == 0 and "dropped rule" not in r.summary["reasons"]
    assert r.summary["dropped_helpers"] == [h]


def test_BLD_77_lost_chunk(w, tmp_path):
    w.stage1 = make_stage1_result(status="incomplete", lost_chunks=["C2"], lost_sentences={"C2": ["S3", "S4"]})
    r = _res(w, tmp_path)
    assert r.exit_code == 6
    assert "lost chunk" in r.summary["reasons"] and "stage 1 incomplete" in r.summary["reasons"]
    assert r.summary["lost_sentences"] == {"C2": ["S3", "S4"]}


def test_BLD_78_incomplete_only(w, tmp_path):
    w.stage1 = make_stage1_result(status="incomplete")
    r = _res(w, tmp_path)
    assert r.exit_code == 6 and "stage 1 incomplete" in r.summary["reasons"]


def test_BLD_79_no_rules(w, tmp_path):
    w.compiled = make_compiled(rule_set=make_rule_set(0))
    r = _res(w, tmp_path)
    assert r.exit_code == 6 and "no rules" in r.summary["reasons"] and r.summary["rules"] == 0


def test_BLD_80_rate_equal_limit(w, tmp_path):
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X")], added_parts=10)
    r = _res(w, tmp_path, max_stub_rate=10.0)
    assert r.summary["stub_rate"] == 10.0 and r.exit_code == 0


def test_BLD_81_rate_above(w, tmp_path, capsys):
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X")], added_parts=9)
    code, out, _ = run_main(["--domain", "airline", "--out", str(tmp_path / "out")], capsys)
    assert code == 5
    assert "STUB RATE 11.11% above limit 10.00%" in out
    s = __import__("json").loads((tmp_path / "out" / "summary.json").read_text())
    assert "stub rate above limit" in s["reasons"]


def test_BLD_82_exact_not_rounded(w, tmp_path, capsys):
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X")], added_parts=3)
    code, out, _ = run_main(["--domain", "airline", "--out", str(tmp_path / "out"),
                             "--max-stub-rate", "33.33"], capsys)
    s = __import__("json").loads((tmp_path / "out" / "summary.json").read_text())
    assert code == 5 and "stub rate above limit" in s["reasons"]
    assert s["stub_rate"] == pytest.approx(100 / 3, abs=1e-9)
    assert "STUB RATE 33.33% above limit 33.33%" in out


def test_BLD_83_float_equal(w, tmp_path):
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X")], added_parts=4)
    r = _res(w, tmp_path, max_stub_rate=25.0)
    assert r.summary["stub_rate"] == 25.0 and r.exit_code == 0


def test_BLD_84_zero_denominator(w, tmp_path):
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X")], added_parts=0)
    r = _res(w, tmp_path)
    assert r.summary["stub_rate"] == 0.0 and r.exit_code == 0


def test_BLD_85_same_name_two_chunks(w, tmp_path):
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X", "C1"), make_stage1_stub("X", "C2")],
                                  added_parts=10)
    r = _res(w, tmp_path)
    assert r.summary["stub_rate"] == 10.0
    assert len(r.summary["stubs"]) == 2 and all(row["stage"] == 1 for row in r.summary["stubs"])


def test_BLD_86_stage1_and_stage2_same_name(w, tmp_path):
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X")], added_parts=10)
    w.compiled = make_compiled(stubs=[make_stub("X", "r", counts_in_rate=True)])
    r = _res(w, tmp_path)
    assert r.summary["stub_rate"] == 10.0 and len(r.summary["stubs"]) == 2
    assert sorted(row["stage"] for row in r.summary["stubs"]) == [1, 2]


def test_BLD_87_counts_in_rate_false(w, tmp_path):
    w.stage1 = make_stage1_result(added_parts=10)
    w.compiled = make_compiled(stubs=[make_stub("y", "reason", counts_in_rate=False)])
    r = _res(w, tmp_path)
    assert r.summary["stub_rate"] == 0.0 and len(r.summary["stubs"]) == 1


def test_BLD_88_stage2_stub_row(w, tmp_path):
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X", "C1", "fact", "why")], added_parts=10)
    w.compiled = make_compiled(stubs=[make_stub("Y", "rsn", counts_in_rate=True)])
    r = _res(w, tmp_path, max_stub_rate=100.0)
    assert r.summary["stub_rate"] == 20.0
    rows = {row["stage"]: row for row in r.summary["stubs"]}
    assert list(rows[2]) == ["stage", "chunk", "kind", "name", "reason"]
    assert rows[2]["chunk"] is None and rows[2]["name"] == "Y" and rows[2]["reason"] == "rsn"
    assert rows[1]["name"] == "X" and rows[1]["chunk"] == "C1" and rows[1]["kind"] == "fact"
    assert rows[1]["reason"] == "why"


def test_BLD_89_exact_float(w, tmp_path):
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X")], added_parts=9)
    r = _res(w, tmp_path)
    assert r.summary["stub_rate"] == 100 / 9


def test_BLD_90_unbound_stub_in_problems(w, tmp_path):
    w.compiled = make_compiled(stubs=[make_stub("x_field", "unbound name x_field", False)])
    r = _res(w, tmp_path)
    assert r.exit_code == 0 and r.summary["reasons"] == []
    assert any("x_field" in p for p in r.summary["problems"])


def test_BLD_91_check_problems(w, tmp_path):
    w.check_result = ["p1", "p2"]
    r = _res(w, tmp_path)
    s = r.summary
    assert r.exit_code == 1 and s["reasons"] == ["cross-file problem"] and s["problems"] == ["p1", "p2"]
    assert s["failed"] is True
    assert not (tmp_path / "out" / "compiled" / "build_ok.json").exists()


class _P:
    def __init__(self, t):
        self.t = t

    def __str__(self):
        return self.t


def test_BLD_92_ontology_validate(w, tmp_path):
    from v5 import formula
    s1 = make_stage1_result()
    w.stage1 = s1
    w.validate_result = [_P("prob a"), _P("prob b")]
    r = _res(w, tmp_path)
    assert r.exit_code == 1 and r.summary["reasons"] == ["cross-file problem"]
    assert "prob a" in r.summary["problems"] and "prob b" in r.summary["problems"]
    assert w.calls.count("validate") == 1
    assert w.calls.index("validate") > w.calls.index("run_stage1")
    a, k = w.args["validate"]
    assert a[0] is s1.o and k["content_check"] is formula.content_problems


def test_BLD_93_gates_1_5_6(w, tmp_path):
    w.check_result = ["p"]
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X")], added_parts=1,
                                  dropped_rules=[make_dropped_rule()])
    r = _res(w, tmp_path)
    assert r.exit_code == 6
    for x in ("cross-file problem", "stub rate above limit", "dropped rule"):
        assert x in r.summary["reasons"]


def test_BLD_94_gates_1_5(w, tmp_path):
    w.check_result = ["p"]
    w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X")], added_parts=1)
    r = _res(w, tmp_path)
    assert r.exit_code == 5
    assert "cross-file problem" in r.summary["reasons"] and "stub rate above limit" in r.summary["reasons"]


@pytest.mark.parametrize("pair", ["1+6", "5+6"])
def test_BLD_95_gates_with_6(w, tmp_path, pair):
    kw = dict(dropped_rules=[make_dropped_rule()])
    if pair == "1+6":
        w.check_result = ["p"]
        want = ["cross-file problem", "dropped rule"]
    else:
        kw.update(stubs=[make_stage1_stub("X")], added_parts=1)
        want = ["stub rate above limit", "dropped rule"]
    w.stage1 = make_stage1_result(**kw)
    r = _res(w, tmp_path)
    assert r.exit_code == 6
    for x in want:
        assert x in r.summary["reasons"]


@pytest.mark.parametrize("code", [0, 1, 2, 3, 5, 6])
def test_BLD_96_exit_codes(w, tmp_path, code):
    if code == 1:
        w.check_result = ["p"]
    elif code == 2:
        w.stage1 = _interrupt("abort", "aborted at C1")
    elif code == 3:
        w.stage1 = _interrupt("pend", "pending at C1")
    elif code == 5:
        w.stage1 = make_stage1_result(stubs=[make_stage1_stub("X")], added_parts=1)
    elif code == 6:
        w.stage1 = make_stage1_result(dropped_rules=[make_dropped_rule()])
    r = _res(w, tmp_path)
    s = r.summary
    assert r.exit_code == code
    assert s["failed"] is (code not in (0, 3))
    assert s["pending"] is (code == 3)
