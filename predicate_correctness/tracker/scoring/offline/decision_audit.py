"""The decision audit of the offline development check (tracker.scoring.offline.decision_audit). $0: no LLM call.

The live part of tracker v3's decision audit (v3_audit.py: the classes, the rule tables; v3_offline_eval.py: Ana,
sec_audit, sec_classes, the p4 buckets), moved verbatim (reorg P4c). tracker/scoring/offline/v4_offline_eval.py's
summary imports it:

    an = Ana(rows, load_tables())
    sec_audit(an)      the p4 buckets per arm and part (write checks, τ-bench's labels)
    sec_classes(an)    the changed decisions by class
"""
from __future__ import annotations

import collections
import copy
import hashlib
import json
import os
import sys
from typing import Any, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

sys.dont_write_bytecode = True

from tracker import env                              # noqa: E402
from tracker.scoring.offline import labels as L                                # noqa: E402

PC = env.ROOT
TABLE = os.path.join(os.path.dirname(env.data("rules")), "rule_tables", "rule_table_{}.json")   # data/rule_tables/
FIG_DIR = os.path.normpath(os.path.join(PC, "..", "docs", "reports", "figures"))
DOMAINS = ("retail", "airline")
CLASSES = ("too_strict", "delayed", "unclear_done_before", "unclear_near_block", "unclear_other_block",
           "block_tool_refuses", "right_allow", "unclear_near_allow", "allowed_unwanted", "allow_tool_refuses")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path: str) -> str:
    return os.path.relpath(os.path.abspath(path), PC)


def decision_class(decision: str, cap: bool, match: str, accepted: bool, done_later: bool,
                   done_before: bool) -> str:
    """The class of one write check (CLASSES; CLASS_TEXT has the definitions). decision = the guard's decision
    ('allow' / 'block'; a cap override is a block that ran)."""
    if decision == "block":
        if not accepted:
            return "block_tool_refuses"
        if match == "exact":
            if done_before:
                return "unclear_done_before"
            if cap or done_later:
                return "delayed"
            return "too_strict"
        return "unclear_near_block" if match == "near" else "unclear_other_block"
    if not accepted:
        return "allow_tool_refuses"
    if match == "exact":
        return "right_allow"
    return "unclear_near_allow" if match == "near" else "allowed_unwanted"


# ----------------------------------------------------------------------------------------------- rule tables
def load_tables(domains: Iterable[str] = DOMAINS) -> Dict[str, dict]:
    """{domain: {"rules": {id: entry}, "rows": {(id, action, values tuple): row}, "sha256"}} of the p2 tables."""
    out = {}
    for d in domains:
        path = TABLE.format(d)
        with open(path, encoding="utf-8") as f:
            t = json.load(f)
        out[d] = index_table(t)
        out[d]["sha256"] = sha256_file(path)
        out[d]["path"] = rel(path)
    return out


def index_table(t: dict) -> dict:
    rules, rows = {}, {}
    for e in t["rules"]:
        rules[e["id"]] = e
        for r in e["rows"]:
            rows[(e["id"], r["action"], tuple(r["values"][f] for f in e["facts"]))] = r
    return {"rules": rules, "rows": rows}


def _rule_ids(rules: Any) -> List[str]:
    return [str(r.get("rule_id")) for r in (rules or [])]


OUT_DIR = os.path.join(env.OUTPUT, "eval_v3")
P4_JSON = os.path.join(OUT_DIR, "p4_audit.json")


def _vals(judge: Optional[dict]) -> Dict[str, Any]:
    return {n: (v or {}).get("value") for n, v in (judge or {}).items()}


def _setters(judge: Optional[dict]) -> Dict[str, str]:
    return {n: ("tracker" if (v or {}).get("source") == "tracker" else "judge") for n, v in (judge or {}).items()}


def _short(res: Optional[dict]) -> Optional[dict]:
    if res is None:
        return None
    rec = res["record"]
    return {"d": res["decision"], "viol": _rule_ids(rec.get("violated_rules")), "vals": _vals(rec.get("judge")),
            "setter": _setters(rec.get("judge")), "unknown": len(rec.get("unknown_predicates") or []),
            "judge_skipped": bool((rec.get("tracker") or {}).get("judge_skipped")),
            "asked_judge": bool(rec.get("judge"))}


# ======================================================================================================= analysis
P4_MATCH = {"exact": "exact", "near": "near", "unwanted": "none"}
BUCKETS = CLASSES
BUCKET_SHORT = {"too_strict": "too strict", "delayed": "delayed", "unclear_done_before": "unclear: done before",
                "unclear_near_block": "unclear: near block", "unclear_other_block": "unclear: other block",
                "block_tool_refuses": "block, tool refuses", "right_allow": "right allow",
                "unclear_near_allow": "unclear: near allow", "allowed_unwanted": "allowed unwanted",
                "allow_tool_refuses": "allow, tool refuses"}


class Ana:
    """The rows and the lookups every section needs."""

    def __init__(self, rows: List[dict], tables: Dict[str, dict]):
        self.rows = rows
        self.tables = tables
        self.by_ck = {r["ck"]: r for r in rows}
        self.convs: Dict[str, List[dict]] = collections.OrderedDict()
        for r in rows:
            self.convs.setdefault(r["conv"], []).append(r)
        self.roles = L.divergence_roles((r["ck"], r["saved"]["d"], r["v3"]["d"]) for r in rows if r["v3"])
        self.asym = 0
        for r in rows:
            r["_changed"] = self.changed_facts(r)
            r["_role"] = self.roles.get(r["ck"])
            r["_rel"] = self.relevant(r)

    # -------------------------------------------------------------------- decisions per guard
    @staticmethod
    def dec(r: dict, g: str) -> Optional[str]:
        if g == "saved":
            return r["saved"]["d"]
        if g == "frozen":
            return (r["fz"] or {}).get("d")
        if g == "v2":
            if r["src"] == "v2":
                return r["saved"]["d"]
            return (r["v2"] or {}).get("d")
        return (r["v3"] or {}).get("d")

    @staticmethod
    def viol(r: dict, g: str) -> List[str]:
        if g == "saved":
            return r["saved"]["viol"]
        if g == "frozen":
            return (r["fz"] or {}).get("viol") or []
        if g == "v2":
            return r["saved"]["viol"] if r["src"] == "v2" else ((r["v2"] or {}).get("viol") or [])
        return (r["v3"] or {}).get("viol") or []

    def rule_facts(self, dom: str, rid: str) -> List[str]:
        e = self.tables[dom]["rules"].get(str(rid))
        return list(e["facts"]) if e else []

    def blocking(self, dom: str, rid: str, fact: str) -> Optional[bool]:
        e = self.tables[dom]["rules"].get(str(rid))
        bv = (e or {}).get("blocking_values", {}).get(fact) or []
        return bool(bv[0]) if bv else None

    def facts_of(self, r: dict, rules: Iterable[str]) -> List[str]:
        out: List[str] = []
        for rid in rules:
            for f in self.rule_facts(r["dom"], rid):
                if f not in out:
                    out.append(f)
        return out

    def changed_facts(self, r: dict) -> List[str]:
        if not r["v3"]:
            return []
        sv = r["saved"]["vals"]
        v3 = {n: x[0] for n, x in r["v3"]["f"].items()}
        self.asym += len(set(sv) ^ set(v3))
        return sorted(n for n in set(sv) & set(v3) if sv[n] is not v3[n])

    def relevant(self, r: dict) -> List[str]:
        """The changed facts that are in a rule violated by the saved guard or by v3 (all changed if none is)."""
        ch = r["_changed"]
        if not ch:
            return []
        fs = set(self.facts_of(r, list(r["saved"]["viol"]) + list(self.viol(r, "v3"))))
        rel_ = [f for f in ch if f in fs]
        return rel_ or list(ch)

    @staticmethod
    def v3val(r: dict, f: str) -> Any:
        x = (r["v3"] or {}).get("f", {}).get(f)
        return None if x is None else x[0]


def _inc(d: Dict[str, collections.Counter], key: str, what: str, n: int = 1) -> None:
    d.setdefault(key, collections.Counter())[what] += n


def _groups(r: dict, extra: bool = True) -> List[str]:
    g = ["all", f"part={r['part']}", f"agent={r['agent']}", f"part|agent={r['part']}|{r['agent']}",
         f"bin={r['bin']}", f"agent|bin={r['agent']}|{r['bin']}"]
    if extra:
        g += [f"dataset={r['ds']}", f"domain={r['dom']}", f"src={r['src']}", f"part|bin={r['part']}|{r['bin']}"]
    return g


def _plain(d: Dict[str, collections.Counter]) -> Dict[str, Dict[str, int]]:
    return {k: dict(sorted(v.items())) for k, v in sorted(d.items())}


def sec_classes(an: Ana) -> Tuple[Dict[str, Any], List[dict]]:
    out: Dict[str, Any] = {}
    detail: List[dict] = []
    for mode, ob in (("exact", False), ("order_blind", True)):
        c: Dict[str, Dict[str, collections.Counter]] = {"all": {}, "first": {}}
        rep_fact: Dict[str, Dict[str, collections.Counter]] = {"all": {}, "first": {}}
        forb: Dict[str, collections.Counter] = {}
        succ: Dict[str, collections.Counter] = {}
        for r in an.rows:
            s, n = r["saved"]["d"], an.dec(r, "v3")
            if n is None or s == n:
                continue
            world = (r["v3"] or {}).get("world") if r["write"] else None
            res = L.classify(s, n, r["label"], r["_rel"], order_blind=ob,
                             world=world if r["write"] else None, tables=an.tables if r["write"] else None)
            cls = res["cls"]
            scopes = ["all"] + (["first"] if r["_role"] == "first" else [])
            for sc in scopes:
                for g in _groups(r):
                    _inc(c[sc], g, cls)
                    _inc(c[sc], g, f"{cls}|{res['direction']}")
                    if res["reason"]:
                        _inc(c[sc], g, f"{cls}: {res['reason']}")
                if cls == "reported_unwanted_allow":
                    for f in r["_rel"] or ["(none)"]:
                        _inc(rep_fact[sc], f, r["agent"])
                        _inc(rep_fact[sc], f, "all")
            if mode == "exact":
                ok = (r["label"]["success"] if r["label"] else (r["reward"] or 0) >= 1)
                _inc(succ, cls, "changed decisions")
                _inc(succ, cls, "task success (reward 1)", int(bool(ok)))
                if res.get("forbidden_allow_tool_accepts"):
                    for x in res["forbidden_rules"]:
                        _inc(forb, x["rule"], r["agent"])
                        _inc(forb, x["rule"], "all")
                    _inc(forb, "_checks", r["agent"])
                    _inc(forb, "_checks", "all")
                    _inc(forb, "_first", "all", int(r["_role"] == "first"))
                if cls in ("bad", "suspect", "good", "reported_unwanted_allow") or res.get(
                        "forbidden_allow_tool_accepts"):
                    detail.append({"ck": r["ck"], "cls": cls, "reason": res["reason"], "dir": res["direction"],
                                   "role": r["_role"], "tool": r["tool"], "agent": r["agent"],
                                   "changed": r["_rel"], "forbidden": res.get("forbidden_rules") or [],
                                   "accepted": res["accepted"], "kind": res["kind"],
                                   "ob_kind": L.wanted_kind(r["label"], True) if r["label"] else None})
        out[mode] = {"counts": {k: _plain(v) for k, v in c.items()},
                     "reported_by_fact": {k: _plain(v) for k, v in rep_fact.items()}}
        if mode == "exact":
            out["forbidden_allow_tool_accepts"] = _plain(forb)
            out["task_success_by_class"] = _plain(succ)
    return out, detail


def bucket(r: dict, d: Optional[str], ob: bool = False) -> Optional[str]:
    lab = r["label"]
    if lab is None or d is None:
        return None
    if ob:
        m = "exact" if lab["match"] in ("exact", "exact_unordered") else ("near" if lab["match"] == "near" else "none")
        return decision_class(d, bool(r["saved"]["cap"]) and d == "block", m, bool(lab["accepted"]),
                                bool(lab["ran_later_unordered"]), bool(lab["ran_before_unordered"]))
    return decision_class(d, bool(r["saved"]["cap"]) and d == "block", P4_MATCH[lab["match_exact_matcher"]],
                            bool(lab["accepted"]), bool(lab["ran_later"]), bool(lab["ran_before"]))


def sec_audit(an: Ana) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for g in ("saved", "frozen", "v2", "v3"):
        c: Dict[str, collections.Counter] = {}
        for r in an.rows:
            if not r["write"]:
                continue
            d = an.dec(r, g)
            b = bucket(r, d)
            keys = [f"part={r['part']}", f"part|agent={r['part']}|{r['agent']}", f"part|bin={r['part']}|{r['bin']}",
                    f"part|src={r['part']}|{r['src']}", f"dataset={r['ds']}",
                    f"part|agent|bin={r['part']}|{r['agent']}|{r['bin']}"]
            for k in keys:
                if b is None:
                    _inc(c, k, "no decision")
                    continue
                _inc(c, k, "write checks")
                _inc(c, k, b)
                if b == "allow_tool_refuses" and r["label"]["mapped_facts"]:
                    _inc(c, k, "allow_tool_refuses: on a mapped fact")
                if bucket(r, d, ob=True) == "too_strict":
                    _inc(c, k, "too_strict (order-blind matcher)")
        out[g] = _plain(c)
    # the saved column must equal p4's audit (per data set)
    check = {"equal": None, "differs": []}
    try:
        with open(P4_JSON, encoding="utf-8") as f:
            p4 = json.load(f)["analysis"]["by"]["dataset"]
        diffs = []
        for ds, cnt in p4.items():
            mine = out["saved"].get(f"dataset={ds}", {})
            for k in list(BUCKETS) + ["write checks"]:
                if int(cnt.get(k, 0)) != int(mine.get(k, 0)):
                    diffs.append(f"{ds} {k}: p4 {cnt.get(k, 0)} vs {mine.get(k, 0)}")
        check = {"equal": not diffs, "differs": diffs[:20]}
    except (OSError, KeyError) as e:
        check = {"equal": None, "differs": [f"p4 json not read: {e}"]}
    out["_p4_check"] = check
    return out
