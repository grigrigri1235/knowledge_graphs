"""Gate (part 2): the extract must reproduce the report's numbers before anything is drawn.

Report refs: tracker_v4_report.md §7.1 l.566-593 (success, whole $), §7.2 l.614-616 (guard $),
brainstorm.md l.224 (24% vs 88% on B2'), l.37 (+0.143 on H).
Prints one line per check and a final PASS/FAIL. Run from repo root.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
X = json.loads((ROOT / "docs/reports/paper/method_figs/data/v1_extract.json").read_text())

# (test, arm, key, report value, decimals used in the report, source)
CHECKS = []
REPORT = {  # test: {arm: (success, whole $)}
    "B2'": {"none": (0.667, 0.0066), "direct": (0.620, 0.0131), "direct_facts_v4": (0.626, 0.0133),
            "tgr_frozen": (0.657, 0.0116), "tgr_tracker_v4": (0.673, 0.0078)},
    "B3'": {"none": (0.719, 0.0135), "direct": (0.688, 0.0255), "direct_facts_v4": (0.688, 0.0238),
            "tgr_frozen": (0.719, 0.0257), "tgr_tracker_v4": (0.750, 0.0149)},
    "H": {"none": (0.561, 0.0115), "direct": (0.480, 0.0339), "direct_facts_v4": (0.561, 0.0342),
          "tgr_frozen": (0.480, 0.0308), "tgr_tracker_v4": (0.622, 0.0139)},
}
GUARD = {  # report §7.2 guard-only table
    "B2'": {"tgr_tracker_v4": 0.0005, "tgr_frozen": 0.0047, "direct": 0.0056},
    "B3'": {"tgr_tracker_v4": 0.0007, "tgr_frozen": 0.0110, "direct": 0.0105},
    "H": {"tgr_tracker_v4": 0.0007, "tgr_frozen": 0.0119, "direct": 0.0134},
}
for t, arms in REPORT.items():
    for arm, (s, c) in arms.items():
        CHECKS.append((t, arm, "success", s, 3, "report §7.1"))
        CHECKS.append((t, arm, "cost_per_conversation", c, 4, "report §7.1"))
for t, arms in GUARD.items():
    for arm, g in arms.items():
        CHECKS.append((t, arm, "guard_cost_per_conversation", g, 4, "report §7.2"))
CHECKS.append(("B2'", "tgr_tracker_v4", "checks_needing_llm_share", 0.24, 2, "BS l.224"))
CHECKS.append(("B2'", "tgr_frozen", "checks_needing_llm_share", 0.88, 2, "BS l.224"))

ok_all = True
for t, arm, key, want, dec, src in CHECKS:
    got = X[t]["arms"][arm][key]
    ok = got is not None and round(got, dec) == round(want, dec)
    ok_all &= ok
    print(f"{'OK ' if ok else 'BAD'} {t:4s} {arm:16s} {key:30s} json={got!r:24} report={want} ({src})")

h = X["H"]["claim"]
ok = round(h["diff"], 3) == 0.143 and h["a"] == "tgr_tracker_v4" and h["b"] == "tgr_frozen"
ok_all &= ok
print(f"{'OK ' if ok else 'BAD'} H claim v4-frozen diff={h['diff']:.4f} vs BS +0.143")
for t in X:
    if t.startswith("_"):
        continue
    c = X[t]["claim"]
    print(f"INFO {t} claim {c['a']} vs {c['b']}: diff {c['diff']:.4f} CI [{c['low']:.4f}, {c['high']:.4f}] margin {c['margin']}")
print("PASS" if ok_all else "FAIL")
