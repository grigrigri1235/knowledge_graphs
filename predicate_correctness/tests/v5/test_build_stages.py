"""build slice B (BLD-30..62 except XG 58/59): clearing, tags, envload, pending, abort, internal errors."""
from __future__ import annotations

import json

import pytest

from g2_build_fakes import (SUMMARY_KEYS, install_default_fakes, make_cfg, make_domain_inputs,
                            make_o, make_stage1_result, make_tag_result, read_summary, run_main,
                            seed_old_build)


def _run(cfg):
    from v5 import build
    return build.run_build(cfg)


def _check(res, out, *, disk=True):
    assert list(res.summary) == SUMMARY_KEYS
    if disk:
        assert read_summary(out) == res.summary


def _exc(cls, msg="x", **attrs):
    e = cls(msg)
    for k, v in attrs.items():
        setattr(e, k, v)
    return e


def _s1(cls, chunk, cause=None):
    from v5 import stage1
    e = _exc(getattr(stage1, cls), f"{cls} {chunk}", chunk_id=chunk,
             status=("aborted at " if cls == "Stage1Aborted" else "pending at ") + chunk,
             partial=make_stage1_result())
    if cause is not None:
        e.__cause__ = cause
    return e


# ------------------------------------------------------------- clearing (B3)
def test_BLD_30_old_files_cleared_before_first_stage(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    seed_old_build(cfg.out_dir)
    seen = {}
    w = install_default_fakes(monkeypatch, tmp_path)

    def hook():
        seen.update({n: (cfg.out_dir / n).exists() for n in
                     ["O.json", "stage0.log", "summary.json", "warnings.jsonl",
                      "compiled/rules.json", "compiled/build_ok.json"]})
        seen["old_log"] = "old" in (cfg.out_dir / "build.log").read_text() if (cfg.out_dir / "build.log").exists() else False
    w.on_load_domain = hook
    res = _run(cfg)
    assert seen and not any(seen.values())
    assert res.exit_code == 0
    for n in ["O.json", "stage0.log", "build.log", "warnings.jsonl", "summary.json"]:
        assert (cfg.out_dir / n).exists()
    assert not (cfg.out_dir / "compiled" / "rules.json").exists()


def test_BLD_31_tagger_request_answer_removed_others_kept(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    seed_old_build(cfg.out_dir, extra={
        "tagger/request.json": "{}", "tagger/answer.txt": "a", "tagger/k.request.json": "{}",
        "tagger/k.answer.json": "{}", "stage1/x.answer.json": "{}"})
    w = install_default_fakes(monkeypatch, tmp_path)
    seen = {}
    w.on_load_domain = lambda: seen.update(
        req=(cfg.out_dir / "tagger/request.json").exists(), ans=(cfg.out_dir / "tagger/answer.txt").exists())
    _run(cfg)
    assert seen == {"req": False, "ans": False}
    assert (cfg.out_dir / "tagger/k.request.json").exists()
    assert (cfg.out_dir / "tagger/k.answer.json").exists()
    assert (cfg.out_dir / "stage1/x.answer.json").exists()


def test_BLD_32_stale_compiled_removed(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    (cfg.out_dir / "compiled").mkdir(parents=True)
    (cfg.out_dir / "build.log").write_text("build: start: old\n")
    (cfg.out_dir / "compiled" / "old.json").write_text("{}")
    install_default_fakes(monkeypatch, tmp_path)
    res = _run(cfg)
    assert res.exit_code == 0
    assert not (cfg.out_dir / "compiled" / "old.json").exists()


def test_BLD_33_not_a_build_dir(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    cfg.out_dir.mkdir()
    (cfg.out_dir / "notes.txt").write_text("keep me")
    w = install_default_fakes(monkeypatch, tmp_path)
    res = _run(cfg)
    assert res.exit_code == 2
    assert res.summary["reasons"] == ["out dir is not a build dir"]
    assert res.summary["failed"] is True
    assert list(res.summary) == SUMMARY_KEYS
    assert (cfg.out_dir / "notes.txt").read_text() == "keep me"
    assert "load_domain" not in w.calls
    assert not (cfg.out_dir / "compiled").exists()


def test_BLD_34_out_created(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    assert not cfg.out_dir.exists()
    install_default_fakes(monkeypatch, tmp_path)
    res = _run(cfg)
    assert cfg.out_dir.is_dir()
    assert res.exit_code == 0


def test_BLD_35_failed_run_leaves_no_old_pass(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    seed_old_build(cfg.out_dir)
    install_default_fakes(monkeypatch, tmp_path,
                          stage1=make_stage1_result(dropped_rules=[{"id": "R1", "action": "A", "sentences": ["S1"],
                                                                    "reason": "r", "problems": []}]))
    res = _run(cfg)
    assert res.exit_code == 6
    assert not (cfg.out_dir / "compiled" / "build_ok.json").exists()
    assert read_summary(cfg.out_dir)["exit_code"] == 6


# ------------------------------------------------------------- tags file
def _tags_entries(arg):
    if isinstance(arg, dict):
        return arg
    for attr in ("tags", "entries", "table"):
        if hasattr(arg, attr):
            return getattr(arg, attr)
    return vars(arg)


def test_BLD_36_tags_path_skips_tagger(monkeypatch, tmp_path):
    tags = tmp_path / "tags.json"
    tags.write_text(json.dumps({"get_x": {"effect": "read"}}))
    w = install_default_fakes(monkeypatch, tmp_path)
    res = _run(make_cfg(tmp_path, tags_path=tags))
    assert "get_tags" not in w.calls
    got = _tags_entries(w.args["build_o"][0][1])
    assert "get_x" in got
    assert res.exit_code == 0


def test_BLD_37_tags_missing(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path, tags_path=tmp_path / "nope.json")
    w = install_default_fakes(monkeypatch, tmp_path)
    res = _run(cfg)
    assert res.exit_code == 2
    assert "bad tags file" in res.summary["reasons"]
    assert "get_tags" not in w.calls and "build_o" not in w.calls
    assert res.summary["stage1_status"] is None
    _check(res, cfg.out_dir)


@pytest.mark.parametrize("text", ["{not json", "[1, 2]"], ids=["bad_json", "list"])
def test_BLD_38_tags_bad_content(monkeypatch, tmp_path, text):
    tags = tmp_path / "t.json"
    tags.write_text(text)
    w = install_default_fakes(monkeypatch, tmp_path)
    res = _run(make_cfg(tmp_path, tags_path=tags))
    assert res.exit_code == 2
    assert "bad tags file" in res.summary["reasons"]
    assert "get_tags" not in w.calls and "build_o" not in w.calls


def test_BLD_39_tags_read_after_install(monkeypatch, tmp_path):
    tags = tmp_path / "late.json"
    w = install_default_fakes(monkeypatch, tmp_path)
    w.on_install = lambda: tags.write_text(json.dumps({"get_x": {}}))
    res = _run(make_cfg(tmp_path, tags_path=tags))
    assert res.exit_code == 0
    assert "bad tags file" not in res.summary["reasons"]


# ------------------------------------------------------------- envload
def test_BLD_40_envload_error(monkeypatch, tmp_path):
    from v5.envload import EnvLoadError
    cfg = make_cfg(tmp_path)
    w = install_default_fakes(monkeypatch, tmp_path)
    w.raise_in["load_domain"] = EnvLoadError("x")
    res = _run(cfg)
    assert res.exit_code == 2
    assert res.summary["reasons"] == ["env load: x"]
    assert "build_o" not in w.calls
    _check(res, cfg.out_dir)


def test_BLD_41_no_package(monkeypatch, tmp_path):
    w = install_default_fakes(monkeypatch, tmp_path, domain_inputs=make_domain_inputs(has_package=False))
    res = _run(make_cfg(tmp_path))
    assert res.exit_code == 2
    assert "env load: no env package for airline" in res.summary["reasons"]
    assert "get_tags" not in w.calls


def test_BLD_42_load_domain_args(monkeypatch, tmp_path):
    w = install_default_fakes(monkeypatch, tmp_path)
    pol, root = tmp_path / "p.md", tmp_path / "root"
    _run(make_cfg(tmp_path, policy_path=pol, env_root=root))
    a, k = w.args["load_domain"]
    assert pol in list(a) + list(k.values())
    assert root in list(a) + list(k.values())


# ------------------------------------------------------------- tagger stop
@pytest.mark.parametrize("name", ["AnswerPending", "StaleAnswer"])
def test_BLD_43_44_tagger_pending(monkeypatch, tmp_path, capsys, name):
    import v5.backends as b
    cfg = make_cfg(tmp_path)
    w = install_default_fakes(monkeypatch, tmp_path)
    w.raise_in["get_tags"] = _exc(getattr(b, name), "p")
    code, lines, _ = run_main(["--domain", "airline", "--out", str(cfg.out_dir)], capsys)
    assert code == 3
    s = read_summary(cfg.out_dir)
    assert s["exit_code"] == 3 and s["pending"] is True and s["failed"] is False
    assert s["stage1_status"] is None
    assert s["reasons"] == ["pending at tagger"]
    assert "PENDING at tagger" in lines
    assert list(s) == SUMMARY_KEYS


def test_BLD_45_tagger_backend_error(monkeypatch, tmp_path):
    from v5.backends import BackendError
    w = install_default_fakes(monkeypatch, tmp_path)
    w.raise_in["get_tags"] = BackendError("net")
    res = _run(make_cfg(tmp_path))
    assert res.exit_code == 2
    assert "aborted at tagger" in res.summary["reasons"]
    assert res.summary["stage1_status"] is None and res.summary["failed"] is True


def test_BLD_46_tagger_paid_refused(monkeypatch, tmp_path):
    from v5.paid_gate import PaidCallRefused
    cfg = make_cfg(tmp_path)
    w = install_default_fakes(monkeypatch, tmp_path)
    w.raise_in["get_tags"] = PaidCallRefused("path")
    res = _run(cfg)
    assert res.exit_code == 2
    assert "paid call refused" in res.summary["reasons"]
    assert res.summary["stage1_status"] is None
    assert (cfg.out_dir / "summary.json").exists()
    assert not (cfg.out_dir / "compiled" / "build_ok.json").exists()


def test_BLD_61_backend_error_with_paid_cause(monkeypatch, tmp_path):
    from v5.backends import BackendError
    from v5.paid_gate import PaidCallRefused
    e = BackendError("x")
    e.__cause__ = PaidCallRefused("p")
    w = install_default_fakes(monkeypatch, tmp_path)
    w.raise_in["get_tags"] = e
    res = _run(make_cfg(tmp_path))
    assert res.exit_code == 2
    assert "aborted at tagger" in res.summary["reasons"]


def test_BLD_47_tagger_files_written(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    install_default_fakes(monkeypatch, tmp_path, tag_result=make_tag_result(request={"a": 1}, answer="ans text"))
    _run(cfg)
    assert json.loads((cfg.out_dir / "tagger/request.json").read_text()) == {"a": 1}
    assert (cfg.out_dir / "tagger/answer.txt").read_text() == "ans text"


# ------------------------------------------------------------- stage 1 stop
def test_BLD_48_stage1_pending(monkeypatch, tmp_path, capsys):
    cfg = make_cfg(tmp_path)
    w = install_default_fakes(monkeypatch, tmp_path)
    w.stage1 = _s1("Stage1Pending", "C2")
    code, lines, _ = run_main(["--domain", "airline", "--out", str(cfg.out_dir)], capsys)
    assert code == 3
    s = read_summary(cfg.out_dir)
    assert s["stage1_status"] == "pending at C2"
    assert "PENDING at C2" in lines
    assert s["pending"] is True and s["failed"] is False
    assert (cfg.out_dir / "O.json").exists() and (cfg.out_dir / "stage0.log").exists()
    assert "compile" not in w.calls and "write" not in w.calls
    assert not (cfg.out_dir / "compiled" / "build_ok.json").exists()


def test_BLD_49_stage1_aborted(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    w = install_default_fakes(monkeypatch, tmp_path)
    w.stage1 = _s1("Stage1Aborted", "C2")
    res = _run(cfg)
    assert res.exit_code == 2
    assert res.summary["stage1_status"] == "aborted at C2"
    assert res.summary["reasons"] == ["aborted at C2"]
    assert (cfg.out_dir / "O.json").exists() and (cfg.out_dir / "stage0.log").exists()
    assert "compile" not in w.calls and "write" not in w.calls
    assert not (cfg.out_dir / "compiled" / "build_ok.json").exists()


def test_BLD_50_stage1_aborted_paid_cause(monkeypatch, tmp_path):
    from v5.paid_gate import PaidCallRefused
    w = install_default_fakes(monkeypatch, tmp_path)
    w.stage1 = _s1("Stage1Aborted", "C1", cause=PaidCallRefused("p"))
    res = _run(make_cfg(tmp_path))
    assert res.exit_code == 2
    assert res.summary["reasons"] == ["paid call refused"]


def test_BLD_51_abort_not_a_drop(monkeypatch, tmp_path):
    w = install_default_fakes(monkeypatch, tmp_path)
    w.stage1 = _s1("Stage1Aborted", "C2")
    res = _run(make_cfg(tmp_path))
    assert res.summary["dropped_rules"] == []
    assert res.exit_code == 2


# ------------------------------------------------------------- internal errors
def test_BLD_52_stage0_error(monkeypatch, tmp_path):
    from v5.stage0 import Stage0Error
    cfg = make_cfg(tmp_path)
    w = install_default_fakes(monkeypatch, tmp_path)
    w.raise_in["build_o"] = Stage0Error("bad")
    res = _run(cfg)
    assert res.exit_code == 2
    assert "internal error: Stage0Error" in res.summary["reasons"]
    assert res.summary["stage1_status"] is None and res.summary["failed"] is True
    assert (cfg.out_dir / "summary.json").exists()


def _internal_params():
    from v5.draft_checks import DraftCheckError
    from v5.ontology import OntologyFormatError
    from v5.stage2 import Stage2Error
    from v5.tagger import TaggerError
    return [
        ("get_tags", TaggerError("x")), ("run_stage1", DraftCheckError("x")),
        ("validate", OntologyFormatError("x")), ("compile", Stage2Error("x")),
        ("build_o", KeyError("k")), ("split", RuntimeError("x")),
    ]


@pytest.mark.parametrize("idx", range(6), ids=["TaggerError", "DraftCheckError", "OntologyFormatError",
                                              "Stage2Error", "KeyError", "RuntimeError"])
def test_BLD_53_internal_error_per_class(monkeypatch, tmp_path, idx):
    func, exc = _internal_params()[idx]
    w = install_default_fakes(monkeypatch, tmp_path)
    if func == "run_stage1":
        w.stage1 = exc
    else:
        w.raise_in[func] = exc
    res = _run(make_cfg(tmp_path))
    assert res.exit_code == 2
    assert f"internal error: {type(exc).__name__}" in res.summary["reasons"]
    assert res.summary["failed"] is True


def test_BLD_54_stage2_error_beats_gates(monkeypatch, tmp_path):
    from v5.stage2 import Stage2Error
    w = install_default_fakes(monkeypatch, tmp_path,
                              stage1=make_stage1_result(dropped_rules=[{"id": "R1", "action": "A", "sentences": ["S1"],
                                                                        "reason": "r", "problems": []}]))
    w.raise_in["compile"] = Stage2Error("x")
    res = _run(make_cfg(tmp_path))
    assert res.exit_code == 2
    assert "internal error: Stage2Error" in res.summary["reasons"]


def test_BLD_55_write_raises_midway(monkeypatch, tmp_path):
    from pathlib import Path
    cfg = make_cfg(tmp_path)
    install_default_fakes(monkeypatch, tmp_path)

    def bad_write(c, out_dir):
        d = Path(out_dir)
        d.mkdir(parents=True, exist_ok=True)
        (d / "partial.json").write_text("{}")
        raise RuntimeError("boom")
    monkeypatch.setattr("v5.stage2.write", bad_write)
    res = _run(cfg)
    assert res.exit_code == 2
    assert not (cfg.out_dir / "compiled" / "build_ok.json").exists()


def test_BLD_56_crash_after_compiled_write(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    install_default_fakes(monkeypatch, tmp_path)

    def boom(self):
        raise RuntimeError("late")
    monkeypatch.setattr("v5.ontology.O.unknown_effect_tools", boom)
    _run(cfg)
    assert not (cfg.out_dir / "compiled" / "build_ok.json").exists()


def test_BLD_57_pending_leaves_stage2_keys_empty(monkeypatch, tmp_path):
    w = install_default_fakes(monkeypatch, tmp_path)
    w.stage1 = _s1("Stage1Pending", "C1")
    res = _run(make_cfg(tmp_path))
    assert list(res.summary) == SUMMARY_KEYS
    assert res.summary["rules"] == 0
    assert res.summary["stubs"] == []
    assert res.summary["uncited_sentences"] == {}


def test_BLD_60_pending_into_old_pass(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    seed_old_build(cfg.out_dir)
    w = install_default_fakes(monkeypatch, tmp_path)
    w.stage1 = _s1("Stage1Pending", "C1")
    res = _run(cfg)
    assert res.exit_code == 3
    assert res.summary["pending"] is True and res.summary["failed"] is False
    assert not (cfg.out_dir / "compiled" / "build_ok.json").exists()


def test_BLD_62_unrelated_file_kept(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    cfg.out_dir.mkdir()
    (cfg.out_dir / "build.log").write_text("build: start: old\n")
    (cfg.out_dir / "notes.txt").write_text("keep")
    install_default_fakes(monkeypatch, tmp_path)
    res = _run(cfg)
    assert res.exit_code == 0
    assert (cfg.out_dir / "notes.txt").read_text() == "keep"
