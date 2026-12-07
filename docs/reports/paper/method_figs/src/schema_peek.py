"""Print the key tree of the v1 metrics JSONs (depth-limited, no values except scalars at depth<=6)."""
import json, sys, glob
def walk(o, p, d, out):
    if d > 7: return
    if isinstance(o, dict):
        for k, v in o.items():
            walk(v, f"{p}.{k}" if p else k, d + 1, out)
    elif isinstance(o, list):
        out.append(f"{p}  [list len={len(o)}]" + (f" first={str(o[0])[:60]}" if o and not isinstance(o[0], (dict, list)) else ""))
        if o and isinstance(o[0], (dict, list)): walk(o[0], p + "[0]", d + 1, out)
    else:
        out.append(f"{p} = {str(o)[:50]}")
f = sys.argv[1]
out = []
walk(json.load(open(f)), "", 0, out)
print(f"### {f}  ({len(out)} leaves)")
print("\n".join(out))
