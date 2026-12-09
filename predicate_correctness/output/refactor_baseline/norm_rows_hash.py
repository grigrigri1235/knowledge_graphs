"""sha256 of a G1 rows file after dropping the fields known to change by design/race:
  - asks[].cached (index 4)  : race between shard processes for fake/count backends (not deterministic)
  - v3.v4.* / v3sj.v4.frozen / manifest_sha256 : freeze machinery (False/None in the Oct 24 files, True/hash after the VM re-freeze; removed in P1.1)
Usage: python3 norm_rows_hash.py rows.jsonl [--keep-freeze] [--keep-cached]"""
import hashlib, json, sys
def norm(r, drop_freeze=True, drop_cached=True):
    if drop_cached:
        for blk in ("v3", "v3sj"):
            if isinstance(r.get(blk), dict):
                for x in r[blk].get("asks") or []:
                    if len(x) > 4: x[4] = None
    if drop_freeze:
        for blk in ("v3", "v3sj"):
            if isinstance(r.get(blk), dict) and isinstance(r[blk].get("v4"), dict):
                r[blk]["v4"].pop("frozen", None); r[blk]["v4"].pop("manifest_sha256", None)
    return r
def h(path, drop_freeze=True, drop_cached=True):
    d = hashlib.sha256()
    for l in open(path, encoding="utf-8"):
        d.update((json.dumps(norm(json.loads(l), drop_freeze, drop_cached), sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
    return d.hexdigest()
if __name__ == "__main__":
    print(h(sys.argv[1], "--keep-freeze" not in sys.argv, "--keep-cached" not in sys.argv))
