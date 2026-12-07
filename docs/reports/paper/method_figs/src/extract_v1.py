"""Pull the few keys the outline figures need from the three v1 metrics JSONs.

Output: method_figs/data/v1_extract.json (small). Figure code reads only this file.
Split = "all" (matches the report tables, checked in verify_extract.py).
The v3 arm is skipped on purpose (it never appears in the paper).
Run from repo root:  python docs/reports/paper/method_figs/src/extract_v1.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
LOGS = ROOT / "predicate_correctness/output/logs"
OUT = ROOT / "docs/reports/paper/method_figs/data/v1_extract.json"

FILES = {  # report name -> metrics file
    "B2'": "v4_B2v4_B2v4_20261024T084752Z_bc5a159d_metrics.json",
    "B3'": "v4_B3v4_B3v4_20261024T084809Z_7a13130e_metrics.json",
    "H": "v4_Hv4_Hv4_20261024T084820Z_e597371c_final_metrics.json",
}
ARMS = ["none", "direct", "tgr_frozen", "direct_facts_v4", "tgr_tracker_v4"]  # no v3
SPLITS = {"B2'": "all", "B3'": "stage_a", "H": "all"}  # B3v4 has only "stage_a"


def get_claim(d, split):
    """Headline success claim (v4 vs frozen TGR). H nests it under 'tgr_tracker_v4-tgr_frozen'."""
    c = d["claims"][split]
    return c["tgr_tracker_v4-tgr_frozen"] if "tgr_tracker_v4-tgr_frozen" in c else c

ARM_TABLE_KEYS = ["tasks", "conversations", "success", "success_low", "success_high",
                  "cost_per_conversation", "cost_low", "cost_high"]
GUARD_KEYS = ["guard_cost_per_conversation", "cost_per_conversation_by_role", "guard_checks",
              "checks_needing_llm", "checks_needing_llm_share", "tiny_calls_per_conversation",
              "tracker_fact_sources"]
CLAIM_KEYS = ["a", "b", "task_set", "diff", "low", "high", "margin", "rate_a", "rate_b", "n_tasks", "pass"]


def pick(d, keys):
    return {k: d.get(k) for k in keys}


def main():
    out = {"_notes": {
        "split": SPLITS,
        "harm": "old metric (any unexpected write) is NOT extracted; illegal writes need raw data (BS 14.4)",
        "cost_range": "arm_table cost_low/high = whole-conversation CI; no guard-only CI exists in the JSON",
        "arms_skipped": "tgr_tracker_v3 (v3 never appears)",
    }}
    for test, fname in FILES.items():
        d = json.loads((LOGS / fname).read_text())
        SPLIT = SPLITS[test]
        rec = {"file": fname, "split": SPLIT, "step": d.get("step"), "label": d.get("label"),
               "arms_in_file": [a for a in d["arm_table"][SPLIT] if a in ARMS], "arms": {}}
        for arm in ARMS:
            if arm not in d["arm_table"][SPLIT]:
                rec["arms"][arm] = None
                continue
            g = d["guard"][arm][SPLIT]
            a = pick(d["arm_table"][SPLIT][arm], ARM_TABLE_KEYS)
            a.update(pick(g, GUARD_KEYS))
            a["guard_llm_calls_per_conversation"] = g.get("llm_calls_per_conversation", {}).get("guard")
            a["fast_path"] = (g.get("v4_extras") or {}).get("fast_path")
            rec["arms"][arm] = a
        rec["claim"] = pick(get_claim(d, SPLIT), CLAIM_KEYS)
        rec["claim_headline"] = d["claims"].get("headline")
        out[test] = rec
    OUT.write_text(json.dumps(out, indent=1))
    print(f"wrote {OUT} ({OUT.stat().st_size} B)")
    for test in FILES:
        r = out[test]
        print(test, r["step"], "| arms:", r["arms_in_file"], "| claim:", r["claim"]["a"], "vs", r["claim"]["b"],
              "diff", round(r["claim"]["diff"], 4), "CI", round(r["claim"]["low"], 4), round(r["claim"]["high"], 4))


if __name__ == "__main__":
    main()
