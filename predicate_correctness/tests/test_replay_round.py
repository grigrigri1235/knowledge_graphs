import json, subprocess, sys
from pathlib import Path
S = Path(__file__).resolve().parents[1] / "scripts"

def _mk(tmp_path, keys, checks):
    rp = tmp_path / "run" / "replay"; rp.mkdir(parents=True)
    if keys is not None:
        (rp / "pending.json").write_text(json.dumps({"count": len(keys), "keys": keys}))
    (rp / "checks.jsonl").write_text("\n".join(json.dumps(c) for c in checks))
    return tmp_path / "run"

def _run(run, gdir, *a):
    r = subprocess.run([sys.executable, str(S / "replay_round.py"), "--run", str(run),
                        "--groups-dir", str(gdir), *a], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()

def _groups(gdir):
    return [p.read_text().split() for p in sorted(gdir.glob("group*.txt"), key=lambda p: int(p.stem[5:]))]

def test_packs_whole_convs_and_leftovers(tmp_path):
    checks = [{"conv": "a", "pending": ["k1", {"key": "k2"}]},
              {"conv": "b", "pending": ["k3", "k4"]},
              {"conv": "a", "pending": ["k5"]},
              {"conv": "c", "pending": ["k6"]}]
    run = _mk(tmp_path, ["k1", "k2", "k3", "k4", "k5", "k6", "z1"], checks)
    g = tmp_path / "g"
    out = _run(run, g, "--batch", "4")
    assert _groups(g) == [["k1", "k2", "k5"], ["k3", "k4"], ["k6"], ["z1"]] or \
           _groups(g) == [["k1", "k2", "k5"], ["k3", "k4", "k6"], ["z1"]]
    assert out.startswith("7 pending in ")

def test_big_conv_alone_is_split(tmp_path):
    keys = [f"k{i}" for i in range(5)]
    run = _mk(tmp_path, keys, [{"conv": "a", "pending": keys}])
    g = tmp_path / "g"
    out = _run(run, g, "--batch", "2")
    assert _groups(g) == [["k0", "k1"], ["k2", "k3"], ["k4"]]
    assert out == "5 pending in 3 groups [2, 2, 1]"

def test_only_pending_keys_used(tmp_path):
    run = _mk(tmp_path, ["k1"], [{"conv": "a", "pending": ["k1", "old"]}])
    g = tmp_path / "g"
    _run(run, g)
    assert _groups(g) == [["k1"]]

def test_empty(tmp_path):
    run = _mk(tmp_path, [], [])
    assert _run(run, tmp_path / "g") == "pending empty"
    run2 = _mk(tmp_path / "x", None, [])
    assert _run(run2, tmp_path / "g2") == "pending empty"
