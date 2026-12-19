"""Session C review tests, replay (FX-RP): F4-1, O15-1, O15-2."""
import pathlib

import pytest
from test_replay_c import Env, run as run_main

from v5 import backends, replay
from v5.replay import ReplayError

REAL_FILE_BACKEND = backends.FileBackend


@pytest.fixture
def env(tmp_path, monkeypatch):
    return Env(tmp_path, monkeypatch)


def test_F4_1_guard_load_gets_build_out_dir(env):
    # --compiled is <run>/compiled (contract); Guard.load wants <run>.
    assert run_main(env.argv()) == 0
    assert pathlib.Path(env.load_args[0]["dir"]) == env.compiled.parent


def test_O15_1_answers_not_a_directory_exits_2(env, tmp_path, monkeypatch):
    monkeypatch.setattr(backends, "FileBackend", REAL_FILE_BACKEND)
    afile = tmp_path / "answers_file"
    afile.write_text("x")
    argv = env.argv("--answers", str(afile), backend="file")
    assert run_main(argv) == 2


def test_O15_2_file_root_without_three_parents_raises(tmp_path):
    r = tmp_path / "r"
    r.mkdir()
    (r / "episodes.jsonl").write_text('{"task_index": 0, "executed": []}\n')
    with pytest.raises(ReplayError):
        replay.load_saved(str(r))


def test_O15_2_folder_root_is_arm_folder_raises(tmp_path):
    d = tmp_path / "airline" / "none"
    d.mkdir(parents=True)
    (d / "episodes.jsonl").write_text(
        '{"task_index": 0, "executed": [{"role": "user", "content": "hi"}]}\n')
    with pytest.raises(ReplayError):
        replay.load_saved(str(d))
