"""build slice C2 XG cases (BLD-120, 121, 124): need real G1 bodies. Run in Session C."""
import pytest

from g2_build_fakes import (
    SUMMARY_KEYS, install_default_fakes, make_compiled, make_cfg, make_stub, make_stage1_result, real_env_root,
    run_main,
)


def test_BLD_120_real_stage2_real_formula(monkeypatch, tmp_path):
    import v5.stage2 as s2
    orig = (s2.compile, s2.check, s2.write)
    w = install_default_fakes(monkeypatch, tmp_path)
    s2.compile, s2.check, s2.write = orig
    monkeypatch.setattr(s2, "compile", orig[0]); monkeypatch.setattr(s2, "check", orig[1])
    monkeypatch.setattr(s2, "write", orig[2])
    from v5.build import run_build
    cfg = make_cfg(tmp_path)
    r = run_build(cfg)
    assert r.exit_code == 0
    assert any((cfg.out_dir / "compiled").iterdir())


def test_BLD_121_full_airline_smoke(tmp_path, capsys):
    code, lines, err = run_main(["--domain", "airline", "--smoke", "--out", str(tmp_path / "o"),
                                  "--env-root", str(real_env_root())], capsys)
    assert code == 0
    import json
    s = json.loads((tmp_path / "o" / "summary.json").read_text())
    assert list(s) == SUMMARY_KEYS


def test_BLD_124_stage2_stub_kind_from_O(monkeypatch, tmp_path):
    w = install_default_fakes(monkeypatch, tmp_path)
    from g2_build_fakes import make_o
    from v5.ontology import Item
    o = make_o(tag="o2")
    o.items.append(Item(name="added_sub", kind="code", provenance="x", sentences=[], derived_from=[]))
    w.compiled = make_compiled(o=o, stubs=[make_stub("added_sub", "unbound name added_sub", True)])
    from v5.build import run_build
    r = run_build(make_cfg(tmp_path))
    row = [s for s in r.summary["stubs"] if s["stage"] == 2][0]
    assert row["chunk"] is None and row["name"] == "added_sub"
    assert isinstance(row["kind"], str)
