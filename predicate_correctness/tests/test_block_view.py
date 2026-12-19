import json, subprocess, sys
from pathlib import Path
S = Path(__file__).resolve().parents[1] / "scripts"

def _mk(tmp_path):
    rp = tmp_path / "replay"; rp.mkdir()
    comp = tmp_path / "build" / "compiled"; comp.mkdir(parents=True)
    (comp / "rule_set.json").write_text(json.dumps({"rules": [
        {"id": "3", "condition": "a_ok", "description": "Needs a.", "sentences": ["S1"]}]}))
    rows = [
        {"conv": "x/6#0", "step": 2, "action": "t", "decision": "allow", "rules": [], "questions": []},
        {"conv": "x/6#0", "step": 4, "action": "cancel", "decision": "block", "reason": "fact_false",
         "rules": ["3"], "failing_rules": ["3"],
         "questions": [{"qid": "K2", "outcome": "no", "window_type": "wide_chat", "quote": "nope"}]}]
    (rp / "checks.jsonl").write_text("\n".join(map(json.dumps, rows)))
    return rp, comp

def _run(*a):
    return subprocess.run([sys.executable, str(S / "block_view.py"), *a],
                          capture_output=True, text=True, check=True).stdout.splitlines()

def test_list_one_line_per_block(tmp_path):
    rp, comp = _mk(tmp_path)
    out = _run(str(rp), "--compiled", str(comp))
    assert len(out) == 1 and "6#0:4" in out[0] and "cancel" in out[0] and "K2=no/wide_chat" in out[0]

def test_detail_shows_rule_text(tmp_path):
    rp, comp = _mk(tmp_path)
    out = "\n".join(_run(str(rp), "6#0:4", "--compiled", str(comp)))
    assert "Needs a." in out and "a_ok" in out and "nope" in out
