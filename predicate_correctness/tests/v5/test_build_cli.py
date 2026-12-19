"""build tests, slice A (BLD-1..28): args, CLI, run folder, order, files. Fakes: g2_build_fakes."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

from g2_build_fakes import (
    FORBID_READS, SUMMARY_KEYS, FakeGate, install_default_fakes, log_events, make_backend_class,
    make_cfg, make_compiled, make_rule_set, make_stage1_result, read_log, read_summary,
    read_warnings, run_main,
)

EVENTS = ["start", "backend", "clear", "tags", "stage0", "split", "stage1", "stage2", "check", "gate", "end"]


def _build():
    from v5 import build
    return build


def ok_world(monkeypatch, tmp_path, **kw):
    w = install_default_fakes(monkeypatch, tmp_path, **kw)
    return w, make_cfg(tmp_path)


def run(cfg):
    return _build().run_build(cfg)


def _arg(w, name, pos, key):
    a, k = w.args[name]
    return k[key] if key in k else a[pos]


def _subsequence(sub, seq):
    it = iter(seq)
    return all(x in it for x in sub)


# ------------------------------------------------------------------ args
def test_BLD_1_defaults():
    cfg = _build().parse_args(["--domain", "airline"])
    assert cfg.domain == "airline" and cfg.backend == "file"
    assert cfg.max_stub_rate == 10.0 and cfg.smoke is False
    assert re.fullmatch(r"build_airline_\d{8}T\d{6}Z", Path(cfg.out_dir).name)
    assert Path(cfg.out_dir).parent.name == "output"


def test_BLD_2_domain_required():
    b = _build()
    assert issubclass(b.BuildArgError, ValueError)
    with pytest.raises(b.BuildArgError):
        b.parse_args([])


def test_BLD_3_main_no_args(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    code, _out, err = run_main([], capsys)
    assert code == 2 and err.strip()
    assert list(tmp_path.iterdir()) == []


def test_BLD_4_all_flags(tmp_path):
    cfg = _build().parse_args(
        ["--domain", "airline", "--policy", "p.md", "--env-root", "er", "--tags", "t.json",
         "--out", "o", "--backend", "canned", "--drafts-dir", "dd", "--max-stub-rate", "5"])
    assert cfg.policy_path == Path("p.md") and cfg.env_root == Path("er")
    assert cfg.tags_path == Path("t.json") and Path(cfg.out_dir) == Path("o")
    assert cfg.backend == "canned" and cfg.drafts_dir == Path("dd") and cfg.max_stub_rate == 5.0


def test_BLD_5_unknown_flag(tmp_path, capsys):
    b = _build()
    with pytest.raises(b.BuildArgError):
        b.parse_args(["--domain", "airline", "--bogus"])
    code, _o, _e = run_main(["--domain", "airline", "--bogus"], capsys)
    assert code == 2


def test_BLD_6_bad_backend():
    b = _build()
    with pytest.raises(b.BuildArgError):
        b.parse_args(["--domain", "airline", "--backend", "xyz"])


@pytest.mark.parametrize("val", ["abc", "nan", "inf", "-inf"])
def test_BLD_7_bad_stub_rate(val, tmp_path, capsys):
    b = _build()
    with pytest.raises(b.BuildArgError):
        b.parse_args(["--domain", "airline", "--max-stub-rate", val])
    out = tmp_path / "o"
    code, _o, err = run_main(["--domain", "airline", "--out", str(out), "--max-stub-rate", val], capsys)
    assert code == 2 and err.strip() and not out.exists()


def test_BLD_8_negative_rate():
    b = _build()
    with pytest.raises(b.BuildArgError):
        b.parse_args(["--domain", "airline", "--max-stub-rate", "-1"])


def test_BLD_9_zero_rate():
    cfg = _build().parse_args(["--domain", "airline", "--max-stub-rate", "0"])
    assert cfg.max_stub_rate == 0.0


def test_BLD_10_smoke():
    cfg = _build().parse_args(["--domain", "airline", "--smoke"])
    assert cfg.backend == "canned" and cfg.smoke is True
    assert not Path(cfg.out_dir).name.startswith("build_")
    assert Path(cfg.drafts_dir).as_posix().endswith("tests/fixtures/v5_smoke/airline")


def test_BLD_11_help(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    code, out, err = run_main(["--help"], capsys)
    text = ("\n".join(out) + err).lower()
    assert code == 0 and text.strip()
    for bad in ("model", "key", "endpoint", "spend"):
        assert bad not in text.replace("keys", "")
    assert list(tmp_path.iterdir()) == []


# ------------------------------------------------------------------ run folder, order, files
def test_BLD_12_drafts_dir_ignored_warning(monkeypatch, tmp_path):
    w, cfg = ok_world(monkeypatch, tmp_path)
    cfg = make_cfg(tmp_path, drafts_dir=tmp_path / "dd")
    r = run(cfg)
    assert r.exit_code == 0
    lines = read_warnings(cfg.out_dir)
    assert any(l["stage"] == "build" and l["chunk"] is None and l["part"] is None
               and l["kind"] == "ignored_flag" for l in lines)
    first = [l for l in lines if l["kind"] == "ignored_flag"][0]
    assert list(first) == ["stage", "chunk", "part", "kind", "detail"]


def test_BLD_13_files(monkeypatch, tmp_path):
    w, cfg = ok_world(monkeypatch, tmp_path)
    assert run(cfg).exit_code == 0
    out = Path(cfg.out_dir)
    for n in ("O.json", "stage0.log", "build.log", "warnings.jsonl", "summary.json"):
        assert (out / n).is_file(), n
    assert (out / "compiled").is_dir()
    assert json.loads((out / "compiled" / "build_ok.json").read_text()) == {"exit_code": 0}


def test_BLD_14_call_order(monkeypatch, tmp_path):
    w, cfg = ok_world(monkeypatch, tmp_path)
    assert run(cfg).exit_code == 0
    seq = [c for c in w.calls if c != "validate"]
    # changed per D-G2-2 ruling, 2026-12-19: fake ontology.save records "save".
    # Contract B1 / files table fix no slot for save: only after build_o, before the compiled/ write.
    assert seq.count("save") == 1
    assert seq.index("build_o") < seq.index("save") < seq.index("write")
    assert [c for c in seq if c != "save"] == ["install", "load_domain", "get_tags", "build_o", "split",
                                               "run_stage1", "compile", "check", "write"]
    out = Path(cfg.out_dir)
    assert (out / "compiled" / "build_ok.json").stat().st_mtime_ns >= (out / "summary.json").stat().st_mtime_ns


def test_BLD_15_o_flows(monkeypatch, tmp_path):
    w, cfg = ok_world(monkeypatch, tmp_path)
    run(cfg)
    assert _arg(w, "run_stage1", 1, "o") is w.o0
    assert _arg(w, "compile", 0, "o") is w.stage1.o


def test_BLD_16_install_first(monkeypatch, tmp_path):
    w, cfg = ok_world(monkeypatch, tmp_path)
    run(cfg)
    assert w.calls[0] == "install"
    assert set(w.forbid_reads) == FORBID_READS


def test_BLD_17_build_log_stable(monkeypatch, tmp_path):
    w, cfg = ok_world(monkeypatch, tmp_path)
    run(cfg)
    texts = []
    for _ in range(2):
        run(cfg)
        texts.append((Path(cfg.out_dir) / "build.log").read_bytes())
    assert texts[0] == texts[1]
    text = texts[0].decode()
    assert not re.search(r"\d{4}-\d{2}-\d{2}|\d{2}:\d{2}", text)
    lines = text.splitlines()
    assert all(l.startswith("build: ") for l in lines)
    evs = log_events(cfg.out_dir)
    assert set(evs) <= set(EVENTS) and "start" in evs and "backend" in evs and "end" in evs


def test_BLD_18_event_order(monkeypatch, tmp_path):
    w, cfg = ok_world(monkeypatch, tmp_path)
    run(cfg)
    assert _subsequence(EVENTS, log_events(cfg.out_dir))


def test_BLD_19_empty_warnings(monkeypatch, tmp_path):
    w, cfg = ok_world(monkeypatch, tmp_path)
    run(cfg)
    assert (Path(cfg.out_dir) / "warnings.jsonl").read_text() == ""


def test_BLD_20_stage_warnings(monkeypatch, tmp_path):
    # stage0 warnings have no seam in the fakes; only stage1 and stage2 lines are covered here
    w1 = {"stage": "stage1", "chunk": "C1", "part": "rule 1", "kind": "fixup", "detail": "d1."}
    w2 = {"stage": "stage2", "chunk": None, "part": "x", "kind": "wording", "detail": "d2."}
    w, cfg = ok_world(monkeypatch, tmp_path)
    w.stage1 = make_stage1_result(events=[w1])
    w.compiled = make_compiled(warnings=[w2])
    run(cfg)
    lines = read_warnings(cfg.out_dir)
    assert w1 in lines and w2 in lines
    for l in lines:
        assert list(l) == ["stage", "chunk", "part", "kind", "detail"]
    assert read_warnings(cfg.out_dir).count(w1) == 1


def test_BLD_21_summary_shape(monkeypatch, tmp_path):
    w, cfg = ok_world(monkeypatch, tmp_path)
    r = run(cfg)
    text = (Path(cfg.out_dir) / "summary.json").read_text()
    assert text.rstrip("\n") == json.dumps(r.summary, indent=2)
    s = json.loads(text)
    assert list(s) == SUMMARY_KEYS and list(r.summary) == SUMMARY_KEYS
    assert isinstance(s["exit_code"], int) and isinstance(s["failed"], bool)
    assert isinstance(s["pending"], bool) and isinstance(s["reasons"], list)
    assert isinstance(s["rules"], int) and isinstance(s["stub_rate"], float)
    assert isinstance(s["max_stub_rate"], float) and isinstance(s["rules_reaching_stub"], float)
    assert isinstance(s["uncited_sentences"], dict) and isinstance(s["gate_refused"], int)


def test_BLD_23_real_backend_refused(monkeypatch, tmp_path):
    from v5.paid_gate import PaidCallRefused
    w, _ = ok_world(monkeypatch, tmp_path)
    cls = make_backend_class("RealBackend", raises=PaidCallRefused("real"))
    monkeypatch.setattr("v5.backends.RealBackend", cls, raising=False)

    def get_tags(domain, tool_schemas, **k):
        w.calls.append("get_tags")
        be = k.get("backend") or next(v for v in k.values() if hasattr(v, "complete"))
        be.complete("tag_airline", {})
        return w.tag_result

    monkeypatch.setattr("v5.tagger.get_tags", get_tags, raising=False)
    cfg = make_cfg(tmp_path, backend="real")
    r = run(cfg)
    assert r.exit_code == 2 and r.summary["reasons"] == ["paid call refused"]
    assert (Path(cfg.out_dir) / "summary.json").is_file()
    assert not (Path(cfg.out_dir) / "compiled" / "build_ok.json").exists()


def test_BLD_24_gate_count_rises(monkeypatch, tmp_path):
    w, cfg = ok_world(monkeypatch, tmp_path)
    w.gate = FakeGate(0, 2)
    r = run(cfg)
    assert r.exit_code == 2 and "paid call refused" in r.summary["reasons"]
    assert r.summary["gate_refused"] == 2 and r.summary["failed"] is True
    assert not (Path(cfg.out_dir) / "compiled" / "build_ok.json").exists()


def test_BLD_25_count_is_difference(monkeypatch, tmp_path):
    w, cfg = ok_world(monkeypatch, tmp_path)
    w.gate = FakeGate(3, 3)
    r = run(cfg)
    assert r.summary["gate_refused"] == 0 and r.exit_code == 0


def test_BLD_26_end_line_difference(monkeypatch, tmp_path):
    w, cfg = ok_world(monkeypatch, tmp_path)
    w.gate = FakeGate(1, 3)
    run(cfg)
    end = [l for l in read_log(cfg.out_dir) if l.startswith("build: end")][0]
    assert "2" in end and "3" not in end


def test_BLD_27_no_guard_no_tau(monkeypatch, tmp_path):
    import v5.build as b
    text = Path(b.__file__).read_text()
    assert "tau_bench" not in text and "litellm" not in text
    assert not re.search(r"v5\.guard|v5\.replay|from v5 import[^\n]*\b(guard|replay)\b|import (guard|replay)\b", text)
    import v5.guard as guard

    def boom(*a, **k):
        raise AssertionError("guard called")

    for name in dir(guard):
        if not name.startswith("_") and callable(getattr(guard, name)):
            monkeypatch.setattr(guard, name, boom, raising=False)
    w, cfg = ok_world(monkeypatch, tmp_path)
    assert run(cfg).exit_code == 0


def test_BLD_28_canned_default_drafts():
    cfg = _build().parse_args(["--domain", "airline", "--backend", "canned"])
    assert Path(cfg.drafts_dir).as_posix().endswith("tests/fixtures/v5_smoke/airline")
    assert cfg.smoke is False


def test_missing_env_keeps_compiled(monkeypatch, tmp_path):
    """Retro C6: a missing TAU_BENCH_DIR must exit non-zero and leave compiled/ untouched."""
    monkeypatch.delenv("TAU_BENCH_DIR", raising=False)
    out = tmp_path / "b"
    (out / "compiled").mkdir(parents=True)
    (out / "compiled" / "keep.txt").write_text("x")
    (out / "build.log").write_text("")
    cfg = _build().parse_args(["--domain", "airline", "--out", str(out)])
    code = _build().run_build(cfg)
    assert code != 0
    assert (out / "compiled" / "keep.txt").read_text() == "x"
