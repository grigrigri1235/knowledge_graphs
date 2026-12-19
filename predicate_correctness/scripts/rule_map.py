#!/usr/bin/env python3
"""Usage: rule_map.py <compiled_dir_A> <compiled_dir_B>
Maps A rules to B rules by shared cited sentence ids. Lists added, dropped, uncited sentences."""
import json, sys
from pathlib import Path

def load(d):
    s = json.load(open(Path(d) / "rule_set.json"))
    return {str(r["id"]): set(r.get("sentences", [])) for r in s["rules"]}, [x["id"] for x in s.get("sentences", [])]

ra, sa = load(sys.argv[1]); rb, sb = load(sys.argv[2])
hit_b = set()
for k, ss in ra.items():
    m = [j for j, t in rb.items() if ss & t]
    hit_b.update(m)
    print(f'{k} -> {",".join(m) or "-"}')
print("added: " + ",".join(j for j in rb if j not in hit_b))
for n, r, s in (("A", ra, sa), ("B", rb, sb)):
    cited = set().union(*r.values()) if r else set()
    print(f"uncited {n}: " + ",".join(x for x in s if x not in cited))
