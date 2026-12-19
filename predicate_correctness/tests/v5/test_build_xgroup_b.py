"""XG cases for build slice B: need real backends and tagger (G1). Run in Session C."""
from __future__ import annotations

from g2_build_fakes import real_env_root, run_main


def test_BLD_58_file_backend_empty_tagger_dir(tmp_path, capsys):
    out = tmp_path / "out"
    code, lines, _ = run_main(["--domain", "airline", "--backend", "file", "--out", str(out),
                            "--env-root", str(real_env_root())], capsys)
    assert code == 3
    assert any(p.name.endswith(".request.json") for p in (out / "tagger").iterdir())
    assert "PENDING at tagger" in lines


def test_BLD_59_file_backend_stage1_answer_missing(tmp_path, capsys):
    """Setup: tagger answer present, stage1 answer missing. Needs the real tagger key; the
    answer is produced by running once, then writing the answer file the request names."""
    import json
    out = tmp_path / "out"
    run_main(["--domain", "airline", "--backend", "file", "--out", str(out),
                            "--env-root", str(real_env_root())], capsys)
    for req in (out / "tagger").glob("*.request.json"):
        key = req.name[: -len(".request.json")]
        h = json.loads(req.read_text())["request_hash"]  # FileBackend answer shape (backends B5)
        (out / "tagger" / f"{key}.answer.json").write_text(
            json.dumps({"request_hash": h, "text": json.dumps({"tools": []})}))
    code, lines, _ = run_main(["--domain", "airline", "--backend", "file", "--out", str(out),
                            "--env-root", str(real_env_root())], capsys)
    assert code == 3
    assert any(l.startswith("PENDING at C") for l in lines)
    assert any(p.name.endswith(".request.json") for p in (out / "stage1").iterdir())
