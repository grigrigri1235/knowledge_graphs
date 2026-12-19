#!/usr/bin/env python3
"""Usage: block_view.py <replay_dir> [conv#step e.g. 26#13:4] [--compiled DIR] [--vs OTHER_REPLAY_DIR]
No id: one line per block. With id: check, rule text, questions (key, window_type, quote)."""
import json, sys, argparse
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("replay"); ap.add_argument("id", nargs="?")
ap.add_argument("--compiled"); ap.add_argument("--vs", help="other replay dir: decisions side by side")
a = ap.parse_args()
rp = Path(a.replay)
comp = Path(a.compiled) if a.compiled else rp.parent / "airline_build" / "compiled"
rules = {}
if (comp / "rule_set.json").exists():
    rules = {str(r["id"]): r for r in json.load(open(comp / "rule_set.json"))["rules"]}
rows = [json.loads(l) for l in open(rp / "checks.jsonl") if l.strip()]
blocks = [r for r in rows if r.get("decision") == "block"]

def tag(r): return f'{r["conv"].rsplit("/", 1)[-1]}:{r["step"]}'
def qs(r): return " ".join(f'{q["qid"]}={q.get("outcome")}/{q.get("window_type")}' for q in r.get("questions", []))

if a.vs:
    other = {tag(r): r for r in (json.loads(l) for l in open(Path(a.vs) / "checks.jsonl") if l.strip())}
    mine = {tag(r): r for r in rows}
    for t in sorted(set(mine) | set(other)):
        x, y = mine.get(t, {}).get("decision"), other.get(t, {}).get("decision")
        if "block" in (x, y) or x != y:
            print(f'{t} {x} | {y}{" CHANGED" if x != y else ""}')
    sys.exit()
if not a.id:
    for r in blocks:
        print(f'{tag(r)} {r.get("action")} {r.get("reason")} fail={",".join(r.get("failing_rules", []))} {qs(r)}')
    sys.exit()
hit = [r for r in rows if tag(r) == a.id or tag(r).startswith(a.id)]
for r in hit:
    print(f'{tag(r)} {r.get("action")} {r.get("decision")} {r.get("reason")}')
    for rid in r.get("failing_rules") or r.get("rules", []):
        ru = rules.get(str(rid), {})
        print(f'  rule {rid}: {ru.get("condition")} | {ru.get("description")}')
    for q in r.get("questions", []):
        print(f'  {q["qid"]} {q.get("outcome")} {q.get("window_type")} {q.get("window_kind")} quote={q.get("quote")!r}')
