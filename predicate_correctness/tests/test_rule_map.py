import json, subprocess, sys
from pathlib import Path
S = Path(__file__).resolve().parents[1] / "scripts"

def _mk(d, rules, sents):
    c = d / "compiled"; c.mkdir(parents=True)
    (c / "rule_set.json").write_text(json.dumps({"rules": rules, "sentences": [{"id": s, "text": s} for s in sents]}))
    return c

def test_map_added_dropped_uncited(tmp_path):
    a = _mk(tmp_path / "a", [{"id": "1", "sentences": ["S1"]}, {"id": "2", "sentences": ["S2"]}], ["S1", "S2", "S3"])
    b = _mk(tmp_path / "b", [{"id": "9", "sentences": ["S1"]}, {"id": "8", "sentences": ["S4"]}], ["S1", "S3", "S4"])
    out = subprocess.run([sys.executable, str(S / "rule_map.py"), str(a), str(b)],
                         capture_output=True, text=True, check=True).stdout.splitlines()
    assert "1 -> 9" in out[0]
    assert any(l.startswith("2 -> -") for l in out)
    assert any(l.startswith("added: 8") for l in out)
    assert any(l.startswith("uncited A: S3") for l in out)
    assert any(l.startswith("uncited B: S3") for l in out)
