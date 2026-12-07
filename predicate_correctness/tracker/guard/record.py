"""The guard record parts the tracker (tracker/guard/tracker.py) adds to TGR's record. Layout (keys are stored in rows
files and read by scoring; keep them as they are):

  rec["tracker"]  {version: "v4", applied, code_predicates, judge_skipped, judge_values, tracker_values, replaced,
                   changed, lookup_errors, state, seconds}; on a check with no fact: {version, applied: False,
                   code_predicates: [], judge_skipped: False}
  rec["v3"]       {version, switches, lazy, facts: {name: fact_pass.fact_summary(...) [+ first_question]}, unknown,
                   state_errors, fact_errors, questions: {asked, asked_facts, skipped_facts, skipped_first_question,
                   pending_facts}, standin, message, seconds, changed_vs_saved_judge}
  rec["v4"]       {version, write_key, tiny_block, escape, reasks: [{qid, fact, part, key1, key2, status1, status2}],
                   unclear_allowed: [{fact, qid}], missing: {fact: [missing records]}, fast_path: [fact],
                   ask_keys: {fact: [key16]}, blocking_facts, memory_index, memory, state_errors, fact_errors}
  rec["blocking_facts"]  the same list as rec["v4"]["blocking_facts"]

Where the v4 fields come from (conventions for the helpers):
  reasks          the question helpers' notes {"v4": "reask", qid, fact, part, key1, key2, status1, status2}; plus, for
                  a re-ask no note covers, the counting hook's ask log: an ask with wording 2 paired with the earlier
                  wording-1 ask of the same question, fact and part.
  unclear_allowed the helpers' notes {"v4": "unclear_allowed", fact, qid}; plus a logged re-ask whose second status
                  is not yes / no while the fact did not take its blocking value.
  missing         helper notes that are missing records ({"line", "expected", ...}) or {"missing": [records]}.
  fast_path       a helper note {"fast_path": True, ...} on the fact.
  ask_keys        every ask's key (16 chars) per fact.

Text facts: facts with a question part, or with a part whose expression calls a listing_*_v4 or go_ahead_*_v4 helper.

Our code. No LLM call, no network call, no gold import.
"""
from __future__ import annotations

import collections
import re
from typing import Any, Dict, FrozenSet, Iterable, List, Optional

from tracker.guard.fact_pass import fact_summary

TEXT_HELPER_RE = re.compile(r"\b(?:listing_\w*_v4|go_ahead_\w*_v4)\s*\(")
ANSWER_WORDS = ("yes", "no")


def text_facts_of(doc: Optional[dict]) -> FrozenSet[str]:
    """The text facts of a fact file: a part with source / question "question", or an expression that calls a
    listing_*_v4 or go_ahead_*_v4 helper."""
    out = set()
    for name, e in ((doc or {}).get("facts") or {}).items():
        for p in (e.get("parts") or {}).values():
            if not isinstance(p, dict):
                continue
            if p.get("source") == "question" or p.get("question") or TEXT_HELPER_RE.search(str(p.get("expr") or "")):
                out.add(name)
                break
    return frozenset(out)


def _missing_records(fact: str, notes: Iterable[dict]) -> List[dict]:
    out = []
    for n in notes or []:
        x = n.get("note") if isinstance(n, dict) else None
        if not isinstance(x, dict):
            continue
        recs = x.get("missing") if isinstance(x.get("missing"), list) else ([x] if "line" in x and "expected" in x
                                                                            else [])
        for r in recs:
            if isinstance(r, dict):
                out.append(dict(r, fact=r.get("fact", fact), part=r.get("part", n.get("part"))))
    return out


def _note_flags(notes: Iterable[dict], key: str) -> List[dict]:
    return [n["note"] for n in notes or [] if isinstance(n, dict) and isinstance(n.get("note"), dict)
            and n["note"].get(key)]


def _notes_of(res: dict) -> List[dict]:
    ev = res.get("evidence") if isinstance(res, dict) else None
    return list((ev or {}).get("notes") or []) if isinstance(ev, dict) else []


def v4_fields(asks: List[dict], results: Dict[str, dict], entries: Dict[str, dict]) -> Dict[str, Any]:
    """reasks, unclear_allowed, missing, fast_path, ask_keys of one check (see the module text). The question
    helpers' own notes come first; the counting hook's ask log adds what no note covers."""
    reasks: List[dict] = []
    unclear: List[dict] = []
    missing: Dict[str, List[dict]] = {}
    fast: List[str] = []
    seen_r, seen_u = set(), set()
    for f, res in results.items():
        notes = _notes_of(res)
        for n in notes:
            x = n.get("note") if isinstance(n, dict) else None
            if not isinstance(x, dict):
                continue
            if x.get("v4") == "reask":
                r = {k: x.get(k) for k in ("qid", "fact", "part", "key1", "key2", "status1", "status2")}
                r["fact"] = r["fact"] or f
                reasks.append(r)
                seen_r.add((r["qid"], r["fact"], r["part"], (r["key2"] or "")[:16]))
            elif x.get("v4") == "unclear_allowed" or x.get("unclear_allowed") is True:
                q = x.get("qid") or x.get("question")
                if (f, q) not in seen_u:
                    seen_u.add((f, q))
                    unclear.append({"fact": f, "qid": q})
        m = _missing_records(f, notes)
        if m:
            missing[f] = m
        if _note_flags(notes, "fast_path"):
            fast.append(f)
    ask_keys: Dict[Any, List[str]] = collections.OrderedDict()
    for i, a in enumerate(asks):
        if a.get("key16"):
            ask_keys.setdefault(a.get("fact"), []).append(a["key16"])
        if a.get("wording", 1) < 2 or (a.get("qid"), a.get("fact"), a.get("part"), a.get("key16") or "") in seen_r:
            continue
        first = next((b for b in reversed(asks[:i]) if b.get("wording", 1) == 1 and b.get("qid") == a.get("qid")
                      and b.get("fact") == a.get("fact") and b.get("part") == a.get("part")), None)
        reasks.append({"qid": a.get("qid"), "fact": a.get("fact"), "part": a.get("part"),
                       "key1": first.get("key") if first else None, "key2": a.get("key"),
                       "status1": first.get("status") if first else None, "status2": a.get("status")})
        f = a.get("fact")
        res = results.get(f) or {}
        bv = (entries.get(f) or {}).get("blocking_value")
        if a.get("status") not in ANSWER_WORDS and isinstance(res.get("value"), bool) and res["value"] != bv \
                and (f, a.get("qid")) not in seen_u:
            seen_u.add((f, a.get("qid")))
            unclear.append({"fact": f, "qid": a.get("qid")})
    return {"reasks": reasks, "unclear_allowed": unclear, "missing": missing, "fast_path": sorted(fast),
            "ask_keys": dict(ask_keys)}


def new_data(tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
    """The per-check data the fact pass fills (kept on the thread for the message and the record)."""
    return {"tool": tool, "args": args, "state": None, "view": None, "state_info": None, "results": {},
            "kinds": {}, "state_errors": [], "fact_errors": [], "first_question": {},
            "questions": {"asked": collections.Counter(), "asked_facts": [], "skipped_facts": [],
                          "skipped_first_question": collections.Counter(), "pending_facts": 0},
            "standin": {}, "changed_vs_saved_judge": []}


def v3_part(version: str, switches: Dict[str, Any], lazy: bool, d: Optional[Dict[str, Any]],
            message: Optional[dict], seconds: float) -> Dict[str, Any]:
    """rec["v3"] of one check (d = the check's data, None when no fact ran)."""
    out: Dict[str, Any] = {"version": version, "switches": dict(switches), "lazy": lazy,
                           "facts": None, "unknown": [], "state_errors": [], "fact_errors": [],
                           "questions": None, "standin": {}, "message": message, "seconds": seconds}
    if d is None:
        return out
    res, kinds = d["results"], d["kinds"]
    qs = d["questions"]
    out.update(
        facts={n: dict(fact_summary(kinds[n], r), **({"first_question": d["first_question"][n]}
                                                      if n in d["first_question"] else {}))
               for n, r in res.items()},
        unknown=sorted(n for n, r in res.items() if r.get("value") is None),
        state_errors=list(d["state_errors"]), fact_errors=list(d["fact_errors"]),
        questions={"asked": dict(sorted(qs["asked"].items())), "asked_facts": list(qs["asked_facts"]),
                   "skipped_facts": list(qs["skipped_facts"]),
                   "skipped_first_question": dict(sorted(qs["skipped_first_question"].items())),
                   "pending_facts": qs["pending_facts"]},
        standin=dict(d["standin"]), changed_vs_saved_judge=list(d["changed_vs_saved_judge"]))
    return out
