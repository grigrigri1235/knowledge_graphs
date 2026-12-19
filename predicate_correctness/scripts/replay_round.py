#!/usr/bin/env python
"""Split pending replay keys into agent groups (whole convs, ~batch keys each)."""
import argparse, json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--groups-dir", required=True)
    ap.add_argument("--batch", type=int, default=9)
    a = ap.parse_args()
    rp = Path(a.run) / "replay"
    pf = rp / "pending.json"
    keys = json.loads(pf.read_text()).get("keys", []) if pf.exists() else []
    keys = [k["key"] if isinstance(k, dict) else k for k in keys]
    if not keys:
        print("pending empty")
        return
    want = set(keys)
    byconv, seen = {}, set()
    cf = rp / "checks.jsonl"
    for line in (cf.read_text().splitlines() if cf.exists() else []):
        if not line.strip():
            continue
        row = json.loads(line)
        for k in row.get("pending") or []:
            k = k["key"] if isinstance(k, dict) else k
            if k in want and k not in seen:
                seen.add(k)
                byconv.setdefault(row["conv"], []).append(k)
    groups, cur = [], []
    for conv in byconv.values():
        if len(conv) > a.batch:
            if cur:
                groups.append(cur); cur = []
            groups += [conv[i:i + a.batch] for i in range(0, len(conv), a.batch)]
        elif len(cur) + len(conv) > a.batch:
            groups.append(cur); cur = list(conv)
        else:
            cur += conv
    if cur:
        groups.append(cur)
    rest = [k for k in keys if k not in seen]
    if rest:
        groups.append(rest)
    d = Path(a.groups_dir); d.mkdir(parents=True, exist_ok=True)
    for i, g in enumerate(groups):
        (d / f"group{i}.txt").write_text("\n".join(g) + "\n")
    print(f"{len(keys)} pending in {len(groups)} groups {[len(g) for g in groups]}")


if __name__ == "__main__":
    main()
