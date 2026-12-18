"""Measure how often v5's pick_window uses an id mention, a retry window, or the fallback, on the saved
v4 offline-eval conversations (the 200 dev conversations). $0, read-only. Run from predicate_correctness/:
  ~/venvs/tau-bench/bin/python -B scripts/measure_window_rates.py [OUT_MD]"""
import collections, os, statistics, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())
from tracker.scoring.offline import offline_eval as OE
from tracker.extract import ontology, window as W


def main():
    OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/azureuser/code_projects/v5_architechture/rule_building/measure/window_rates.md"
    O = {d: ontology.load(f"data/v5/{d}/O0.json") for d in ("retail", "airline")}
    st = collections.defaultdict(lambda: collections.Counter())
    lens = collections.defaultdict(list)
    ex = collections.defaultdict(list)
    nconv = collections.Counter()
    errs = collections.Counter()
    for conv in OE.dev_conversations():
        nconv[conv.domain] += 1
        for chk in conv.checks():
            tool, args = chk.tool, chk.args
            o = O[chk.domain]
            t = W._tool(o, tool)
            kind = getattr(t, "kind", None) or "unknown"
            try:
                r = W.pick_window(chk.history, None, {"tool": tool, "args": args}, o)
            except Exception as e:
                errs[type(e).__name__ + ": " + str(e)[:80]] += 1
                continue
            k = (chk.domain, kind)
            c = st[k]
            c["n"] += 1
            if r.fallback_used: c["fallback"] += 1
            else: c["mention"] += 1
            if r.retry is not None: c["retry"] += 1
            if not r.keys: c["nokeys"] += 1
            lens[k].append(len(r.primary))
            if kind == "write" and r.fallback_used and len(ex[chk.domain]) < 5 and r.keys:
                chat = [e for e in W.MV.build_view(chk.history).entries if e.role in ("user", "agent")]
                ex[chk.domain].append((chk.ckey, tool, args, r.keys, [(e.role, e.text[:300]) for e in chat[-3:]]))
            elif kind == "write" and r.fallback_used and len(ex[chk.domain + "_nokey"]) < 2:
                chat = [e for e in W.MV.build_view(chk.history).entries if e.role in ("user", "agent")]
                ex[chk.domain + "_nokey"].append((chk.ckey, tool, args, r.keys, [(e.role, e.text[:300]) for e in chat[-3:]]))

    def pct(a, b): return f"{100*a/b:.1f}%" if b else "-"
    def q(v, p):
        v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else "-"
    L = ["# Window rates (pick_window on saved v4 dev conversations)", "",
         f"Set: OE.dev_conversations() = first 50 conv of 4 dev sets, agent luna. Conversations: {dict(nconv)}. "
         "Every agent step (checks). O = data/v5/<domain>/O0.json. No model calls.", "",
         "Columns: mention = primary from an id mention; retry = a wide window exists; fallback = no mention; "
         "no-key = fallback with zero usable keys (id filtered or absent); len = primary window messages.", "",
         "| domain | kind | n | mention | retry | fallback | of which no-key | len median | len p90 |", "|---|---|---|---|---|---|---|---|---|"]
    for k in sorted(st):
        c = st[k]; n = c["n"]
        L.append(f"| {k[0]} | {k[1]} | {n} | {pct(c['mention'],n)} | {pct(c['retry'],n)} | {pct(c['fallback'],n)} | "
                 f"{pct(c['nokeys'],n)} | {statistics.median(lens[k])} | {q(lens[k],0.9)} |")
    for d in ("retail", "airline"):
        n = sum(st[(d, kd)]["n"] for kd in ("read", "write", "respond"))
        L.append(f"| {d} | ALL | {n} | {pct(sum(st[(d,kd)]['mention'] for kd in ('read','write','respond')),n)} | "
                 f"{pct(sum(st[(d,kd)]['retry'] for kd in ('read','write','respond')),n)} | "
                 f"{pct(sum(st[(d,kd)]['fallback'] for kd in ('read','write','respond')),n)} | | | |")
    L += ["", f"Errors: {dict(errs)}", "", "## Write fallbacks (with keys searched; last 3 chat messages)"]
    for key, rows in ex.items():
        L += ["", f"### {key}"]
        for ck, tool, args, keys, msgs in rows:
            L += [f"- `{ck}` {tool} {args} keys={keys}"] + [f"  - {r}: {t!r}" for r, t in msgs]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write("\n".join(L) + "\n")
    print("\n".join(L[:30]))


if __name__ == "__main__":
    main()
