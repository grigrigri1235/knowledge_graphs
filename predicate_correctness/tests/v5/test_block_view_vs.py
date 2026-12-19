"""block_view.py --vs: side-by-side decisions per check, changed ones flagged."""
import json, subprocess, sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "block_view.py"

def _replay(d, rows):
    d.mkdir(parents=True)
    (d / "checks.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    return d

def _row(step, decision):
    return {"conv": "x/26", "step": step, "action": "a", "decision": decision}

def test_vs_shows_both_decisions_and_flags_change(tmp_path):
    a = _replay(tmp_path / "a", [_row(1, "block"), _row(2, "allow"), _row(3, "block")])
    b = _replay(tmp_path / "b", [_row(1, "allow"), _row(2, "allow"), _row(3, "block")])
    out = subprocess.run([sys.executable, str(SCRIPT), str(a), "--vs", str(b)],
                         capture_output=True, text=True, check=True).stdout
    lines = {l.split()[0]: l for l in out.splitlines() if l.startswith("26:")}
    assert "block" in lines["26:1"] and "allow" in lines["26:1"] and "CHANGED" in lines["26:1"]
    assert "CHANGED" not in lines["26:3"]
    assert "26:2" not in lines  # allow/allow is noise
