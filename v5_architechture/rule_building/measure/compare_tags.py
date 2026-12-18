"""One-off measurement, not part of the pipeline or the test suite. Never imported by pipeline code.

    python compare_tags.py --o0 PATH_TO_STANDIN_O0.json --domain D

Compares the stand-in's tool tags (from its O0) with v4's hand-made data/tool_table.json changes_db.
Reading the v4 table is allowed here only because this is a measurement of the stand-in against it.
Error direction: "write tagged read" is dangerous (a write tool is not blocked); "read tagged write" is over-block.
"""
import argparse
import json
from pathlib import Path

V4 = Path(__file__).resolve().parents[3] / "predicate_correctness" / "data" / "tool_table.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--o0", required=True)
    ap.add_argument("--domain", required=True)
    a = ap.parse_args()
    o = json.loads(Path(a.o0).read_text())
    v4 = json.loads(V4.read_text())["domains"][a.domain]["tools"]
    mine = {}
    for t in o["tools"]:
        if t.get("kind") == "respond":
            continue
        mine[t.get("original") or t["name"]] = t
        mine.setdefault(t["name"], t)
    rows, bad = [], {"write tagged read": 0, "read tagged write": 0}
    for name in sorted(set(v4) | {k for k in mine}):
        v, m = v4.get(name), mine.get(name)
        v4w = None if v is None else bool(v["changes_db"])
        sw = None if m is None else bool(m["writes"])
        tag = "-" if m is None else (m.get("effect") or ("write (unknown effect)" if sw else "read"))
        direction = ""
        if v4w is not None and sw is not None and v4w != sw:
            direction = "write tagged read" if v4w else "read tagged write"
            bad[direction] += 1
        agree = "n/a" if v4w is None or sw is None else ("yes" if v4w == sw else "NO")
        rows.append((name, "-" if v4w is None else str(v4w), tag, (m or {}).get("effect") or "-",
                     (m or {}).get("target_type") or "-", (m or {}).get("target_arg") or "-", agree, direction))
    head = ("tool", "v4 changes_db", "stand-in tag", "effect", "target_type", "target_arg", "agree?", "error")
    w = [max(len(str(r[i])) for r in rows + [head]) for i in range(len(head))]
    for r in [head] + rows:
        print("  ".join(str(c).ljust(w[i]) for i, c in enumerate(r)).rstrip())
    print(f"\n{len(rows)} tools; agree {sum(1 for r in rows if r[6] == 'yes')}; "
          f"write tagged read (dangerous) {bad['write tagged read']}; read tagged write (over-block) {bad['read tagged write']}")


if __name__ == "__main__":
    main()
