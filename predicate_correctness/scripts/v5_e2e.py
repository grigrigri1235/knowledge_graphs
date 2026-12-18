"""v5 end to end, offline, $0: the tracker_v5 arm on saved v4 conversations.

    python scripts/v5_e2e.py --compile smoke [--domain airline|retail|both] [--out DIR] [--per-domain 3]
    python scripts/v5_e2e.py --folder DIR  [--conv 'dataset|domain/task/trial' ...] [--policy yes|no|unclear|bad_quote]

--compile smoke : compile the smoke fixtures (scripts/v5_smoke.py) into DIR/<domain>/ (default output/v5_e2e), then run.
--folder DIR    : DIR/<domain>/ holds compiled files (O.json or O0.json, rule_set.json, rule_table_<d>.json, facts.json,
                  questions.json). Nothing is compiled.
--conv          : saved v4 development conversations by key. Default: the first --per-domain ones per domain that have a
                  check of a tool with a rule (other than respond). Dev data only (offline_eval.side_conversations).

Per check the arm session (tracker/guard/arms.py, tracker_v5, mode offline, messages = rule) is run with the saved
history. Every check of the conversation is run (tools and respond). Answers: questions.FakeBackend (counting subclass of
offline_eval.fake_backend) on an in-memory store. No LLM client is built, the network and every LLM call are refused
(offline_eval.safety), and the fake backend's call count, the network events and the judge-call counters are printed.

No workarounds: the arm, the rule ids, the event log and the answers hook are used as the library gives them.
Rule ids in the compiled files are digits; the summary maps them to readable ids (C1.r2) through rule_set["rule_ids"].
v5 ask events are read from the check record, rec["v4"]["v5_events"].
Fake question backend (V5Fake, below): policy "yes" answers yes with a quote copied verbatim from the latest message of
the required speaker (quote_speaker of the question) in the window, and "no" when the window has none, so the allow path
runs. Other policies are the stock FakeBackend ones.

Exit 1 when a pass criterion fails. Standard library only (plus the repo). Never makes a paid call.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence

PC = Path(__file__).resolve().parents[1]
if str(PC) not in sys.path:
    sys.path.insert(0, str(PC))

from tracker import env as _env                                         # noqa: E402
_env.setup_imports("tau")

DOMAINS = ("airline", "retail")
DEFAULT_OUT = PC / "output" / "v5_e2e"
CRITERIA = ("arm loads the files", "every action checked", "a rule fires", "a question asked (window rule)",
            "zero paid calls")


def _smoke() -> Any:
    import importlib.util
    spec = importlib.util.spec_from_file_location("v5_smoke", PC / "scripts" / "v5_smoke.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def compile_smoke(domains: Sequence[str], out: Path) -> Dict[str, dict]:
    """Compile the smoke fixtures into out/<domain>/ (v5_smoke.run_domain). Returns {domain: its result}."""
    sm = _smoke()
    res = {}
    for d in domains:
        od = Path(out) / d
        od.mkdir(parents=True, exist_ok=True)
        res[d] = sm.run_domain(d, od)
    return res


def make_v5_fake(policy: str, exhaustive: bool = False) -> Any:
    """Counting fake question backend that knows the v5 window. policy "yes": yes + a verbatim quote from the latest
    message of the required speaker in the span (messages read "<role>: <text>"); no such message: no. Any other
    policy: the stock FakeBackend answer. Records every (key, qid) asked in .asked."""
    from tracker.scoring.offline import offline_eval as OE
    base = OE.fake_backend(policy, exhaustive=exhaustive, counting=True)
    cls = type(base).__mro__[1]                                           # tracker.questions.questions.FakeBackend

    class V5Fake(type(base)):
        def answer(self, *, qid: str, inputs: dict, norm: dict, key: str, wording: int = 1, doc: Any = None,
                   **kw: Any) -> dict:
            if policy != "yes":
                return super().answer(qid=qid, inputs=inputs, norm=norm, key=key, wording=wording, doc=doc, **kw)
            self.asked.append((str(key), qid))
            self.calls += 1
            self.wordings[wording] += 1
            q = ((doc or self.doc or {}).get("questions") or {}).get(qid) or {}
            who = {"user": ("user",), "agent": ("agent",)}.get(q.get("quote_speaker") or "either", ("user", "agent"))
            for m in reversed(list(inputs.get("span") or [])):
                role, sep, text = str(m).partition(": ")
                if sep and role in who and text.strip():
                    w = re.match(r"\S+(?:\s+\S+){0,24}", text.strip())
                    return {"answer": "yes", "quote": w.group(0), "missing": ""}
            return {"answer": "no", "quote": "", "missing": self.missing}

    v = V5Fake(base.policy, exhaustive=exhaustive)
    assert isinstance(v, cls)
    return v


def default_convs(domain: str, folder: Path, n: int) -> List[Any]:
    """The first n dev conversations of the domain with a check of a tool that has a rule (not respond)."""
    from tracker.scoring.offline import offline_eval as OE
    with open(folder / domain / "rule_set.json", encoding="utf-8") as f:
        ruled = {a for a, ids in json.load(f)["circuits"].items() if ids} - {"respond"}
    out = []
    for conv in OE.dev_conversations(limit=None):
        if conv.domain != domain:
            continue
        if any(ch.tool in ruled for ch in conv.checks()):
            out.append(conv)
            if len(out) >= n:
                break
    return out


def find_conv(key: str) -> Any:
    from tracker.scoring.offline import offline_eval as OE
    for conv in OE.dev_conversations(limit=None):
        if conv.conv_key == key:
            return conv
    raise KeyError(f"no saved dev conversation {key!r}")


def _kinds(rec: dict) -> List[str]:
    v4 = rec.get("v4") or {}
    out = []
    for k in ("state_errors", "fact_errors"):
        for e in v4.get(k) or []:
            out.append(f"{k[:-1]}:{(e.get('kind') if isinstance(e, dict) else None) or 'unknown'}")
    return out


def run_conversation(domain: str, folder: Path, conv: Any, *, policy: str = "yes") -> dict:
    """Run every saved check of one conversation through the v5 arm. Returns the stats (see main's table)."""
    from tracker.guard import arms
    from tracker.runner import answers as A
    from tracker.scoring.offline import offline_eval as OE
    dd = str(Path(folder) / domain)
    Q = OE._Q()
    backend = make_v5_fake(policy, exhaustive=(policy == "yes"))
    store = Q.MemoryStore()
    hook = OE.make_questions(backend, store)
    with open(Path(dd) / "rule_set.json", encoding="utf-8") as fh:
        rid = json.load(fh).get("rule_ids") or {}                      # "1" -> "C1.r2"
    res = {"conv": conv.conv_key, "domain": domain, "checks": 0, "actions": len(list(conv.checks())), "blocks": 0,
           "rules_in_circuit": 0, "fired": collections.Counter(), "asks": 0, "window_events": 0,
           "branches": collections.Counter(), "results": collections.Counter(), "quote_ok": 0,
           "errors": collections.Counter(), "exceptions": [], "per_check": [], "loaded": False}
    ans = A.make_v5_answers(hook, domain, data_dir=dd)
    try:
        sess, info = arms.build("tracker_v5", domain, mode="offline", answers=ans, data_dir=dd,
                                messages="rule", lazy=True)
    except Exception as e:  # noqa: BLE001 - reported
        res["exceptions"].append(f"load: {type(e).__name__}: {str(e)[:200]}")
        return res
    res["loaded"] = True
    res["state_source"] = info.get("state_source")
    sess.new_conversation()
    for ch in conv.checks():
        calls0 = len(backend.asked)
        row = {"i": ch.check_idx, "tool": ch.tool}
        try:
            rec = sess.check(ch.history, ch.msg, ch.past, n_exec=ch.n_exec, judged={})
        except Exception as e:  # noqa: BLE001 - a check that raised is not a checked action
            res["exceptions"].append(f"check {ch.check_idx} {ch.tool}: {type(e).__name__}: {str(e)[:160]}")
            row["error"] = type(e).__name__
            res["per_check"].append(row)
            continue
        res["checks"] += 1
        circ = [rid.get(c, c) for c in rec.get("circuit") or []]
        viol = [rid.get(v["rule_id"], v["rule_id"]) for v in rec.get("violated_rules") or []]
        blocked = rec.get("action_allowed") is False
        res["rules_in_circuit"] += len(circ)
        res["blocks"] += int(blocked)
        res["fired"].update(viol if blocked else [])
        ev = [e for e in (rec.get("v4") or {}).get("v5_events") or [] if e.get("v5") == "ask"]
        res["window_events"] += len(ev)
        res["branches"].update(e.get("branch") for e in ev)
        res["results"].update(e.get("result") for e in ev)
        res["quote_ok"] += sum(1 for e in ev for c in e.get("calls") or [] if c.get("quote_ok"))
        asked = len(backend.asked) - calls0
        res["asks"] += asked
        for k in _kinds(rec):
            res["errors"][k] += 1
        row.update(circuit=circ, blocked=blocked, violated=viol, asks=asked)
        res["per_check"].append(row)
    res["fake_backend"] = type(backend).__mro__[2].__module__ + "." + type(backend).__mro__[2].__name__
    res["fake_calls"] = backend.calls
    return res


def evidence() -> dict:
    """Zero-paid-call evidence: no real backend, no network event, no LLM call (offline_eval.safety counters)."""
    from tracker.scoring.offline import offline_eval as OE
    from tracker.scoring.offline import walk as W
    Q = OE._Q()
    return {"network_events": len(Q.network_events()), "judge_calls": dict(W.COUNT)}


def judge(results: List[dict]) -> Dict[str, bool]:
    ok = lambda f: bool(results) and all(f(r) for r in results)          # noqa: E731
    return {
        CRITERIA[0]: ok(lambda r: r["loaded"]),
        CRITERIA[1]: ok(lambda r: r["loaded"] and not r["exceptions"] and r["checks"] == r["actions"] > 0),
        CRITERIA[2]: any(r["blocks"] > 0 for r in results),
        CRITERIA[3]: any(r["asks"] > 0 and r["window_events"] > 0 for r in results),
        CRITERIA[4]: True,                       # set by main from the evidence
    }


def table(results: List[dict]) -> str:
    head = f"{'conversation':52} {'acts':>4} {'chk':>4} {'blk':>3} {'asks':>4} {'v5ev':>4} {'yes':>4} {'unres':>5}  errors"
    rows = [head]
    for r in results:
        err = ", ".join(f"{k}={v}" for k, v in sorted(r["errors"].items())) or "-"
        if r["exceptions"]:
            err += f" | raised {len(r['exceptions'])}"
        rows.append(f"{r['conv'][-52:]:52} {r['actions']:>4} {r['checks']:>4} {r['blocks']:>3} {r['asks']:>4} "
                    f"{r['window_events']:>4} {r['results'].get('yes', 0):>4} {r['results'].get('unresolved', 0):>5}  {err}")
    return "\n".join(rows)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--compile", choices=("smoke",))
    g.add_argument("--folder")
    ap.add_argument("--domain", default="both", choices=("both",) + DOMAINS)
    ap.add_argument("--out", default=None)
    ap.add_argument("--conv", action="append", default=[])
    ap.add_argument("--per-domain", type=int, default=3)
    ap.add_argument("--policy", default="yes", choices=("yes", "no", "unclear", "bad_quote"))
    ap.add_argument("--no-safety", action="store_true")
    a = ap.parse_args(argv)
    domains = DOMAINS if a.domain == "both" else (a.domain,)
    if a.compile:
        folder = Path(a.out) if a.out else DEFAULT_OUT
        r = compile_smoke(domains, folder)
        for d, x in r.items():
            print(f"compiled {d}: rules={x['rules']} facts={x['facts']} questions={x['questions']} problems={x['problems']}")
    else:
        folder = Path(a.folder)
    if not a.no_safety:
        from tracker.scoring.offline import offline_eval as OE
        OE.safety(True)
    convs = []
    for k in a.conv:
        c = find_conv(k)
        convs.append(c)
    for d in domains:
        if not any(c.domain == d for c in convs):
            convs += default_convs(d, folder, a.per_domain) if not a.conv else []
    results = []
    for c in convs:
        if c.domain in domains:
            results.append(run_conversation(c.domain, folder, c, policy=a.policy))
    print(table(results))
    for r in results:
        for e in r["exceptions"][:3]:
            print("  EXC", r["conv"][-40:], e)
    ev = evidence()
    verdict = judge(results)
    verdict[CRITERIA[4]] = ev["network_events"] == 0 and not any(ev["judge_calls"].values())
    print("fake backend:", sorted({r.get("fake_backend", "?") for r in results}), "fake calls:",
          sum(r.get("fake_calls", 0) for r in results), "| network events:", ev["network_events"],
          "| judge calls:", ev["judge_calls"])
    br: collections.Counter = collections.Counter()
    for r in results:
        br.update(r["branches"])
    print("v5 ask branches:", dict(br), "| quote_ok calls:", sum(r["quote_ok"] for r in results))
    print("state source:", sorted({r.get("state_source", "?") for r in results}), "| workarounds: none")
    for k, v in verdict.items():
        print(f"{'PASS' if v else 'FAIL'}  {k}")
    return 0 if all(verdict.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
