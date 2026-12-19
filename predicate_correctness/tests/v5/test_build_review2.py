"""build review-2 follow-up (BLD-125..128): O.json survives an early stop, saved exactly once."""
from __future__ import annotations

import json

import pytest

from g2_build_fakes import install_default_fakes, make_cfg, seed_old_build


def _run(cfg):
    from v5 import build
    return build.run_build(cfg)


def _o_json(out):
    return json.loads((out / "O.json").read_text())


def _stop(cls, chunk):
    from v5 import stage1
    e = getattr(stage1, cls)(f"{cls} {chunk}")
    e.chunk_id = chunk
    e.status = ("aborted at " if cls == "Stage1Aborted" else "pending at ") + chunk
    e.partial = None
    return e


def test_BLD_125_o_json_after_split_crash(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    seed_old_build(cfg.out_dir)
    w = install_default_fakes(monkeypatch, tmp_path)
    w.raise_in["split"] = RuntimeError("boom")
    res = _run(cfg)
    assert res.exit_code == 2
    assert "internal error: RuntimeError" in res.summary["reasons"]
    assert _o_json(cfg.out_dir) == {"domain": "airline"}
    assert w.calls.count("save") == 1


def test_BLD_126_o_json_after_stage1_crash(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    seed_old_build(cfg.out_dir)
    w = install_default_fakes(monkeypatch, tmp_path)
    w.stage1 = RuntimeError("boom")
    res = _run(cfg)
    assert res.exit_code == 2
    assert _o_json(cfg.out_dir) == {"domain": "airline"}
    assert w.calls.count("save") == 1
    assert not (cfg.out_dir / "compiled" / "build_ok.json").exists()


@pytest.mark.parametrize("cls,code", [("Stage1Aborted", 2), ("Stage1Pending", 3)])
def test_BLD_127_o_json_after_stop_without_partial(monkeypatch, tmp_path, cls, code):
    cfg = make_cfg(tmp_path)
    seed_old_build(cfg.out_dir)
    w = install_default_fakes(monkeypatch, tmp_path)
    w.stage1 = _stop(cls, "C1")
    res = _run(cfg)
    assert res.exit_code == code
    assert _o_json(cfg.out_dir) == {"domain": "airline"}
    assert w.calls.count("save") == 1


def test_BLD_128_good_run_saves_once(monkeypatch, tmp_path):
    cfg = make_cfg(tmp_path)
    seed_old_build(cfg.out_dir)
    w = install_default_fakes(monkeypatch, tmp_path)
    res = _run(cfg)
    assert res.exit_code == 0
    assert w.calls.count("save") == 1
    assert _o_json(cfg.out_dir) == {"domain": "airline"}
