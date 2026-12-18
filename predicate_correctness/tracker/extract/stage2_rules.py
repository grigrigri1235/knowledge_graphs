"""Stage 2, first half (P8a): compile the v5 rules into v4's rule files.

    compile_rules(o, rules, sentences, domain) -> rule_set dict   (the exact shape v4's guard loads)
    apply_exceptions(rules)  -> [(Rule, final condition)]         (exception rules folded into their parents)
    write_rule_files(rule_set, out_dir, domain) -> {paths}        (rule_set.json + rule_table_<domain>.json)

Choices for the keys v4 needs (see also decisions.md, "Build log P8a"):
  flags         {"a": True, "b": True, "label": "v5"}: the guard refuses a rule set without a and b.
  rules         one per non-exception rule. logic = "<action atom> IMPLIES (<final condition>)". The atom is the
                tool's original name when that is snake_case, else its safe name (tool_names / tool_originals map it).
                id = the global id (e.g. "C2.r1"). `actions` = [original tool name]. model_id = id.
  predicates    every O name used in a final condition (items AND subtypes, since an exception adds the subtype
                as an atom). {name, description, source}. `source` is v4's list of where the fact comes from.
  action_names  every tool of O by its ORIGINAL name (the guard sees real tool names), `respond` included.
  actions       {} as in v4 (to_aspm falls back to the action name).
  circuits      original tool name -> ids of the rules on it (only tools with a rule, as in v4).
  sentences     [{id, text}] from the splitter's list; policy_numbered is the same text with "[S<n>]" marks.
  dispositions  per sentence: "rule" (cited by a final rule), "exception" (cited only by a folded exception
                rule; rule_ids = its parent), else "no_rule" (nothing was compiled from it; not a claim that it
                needs no rule). Only "exception" is read by v4 (rule_table counts).
  background    [] (v4 prints these as facts to the judge; v5 has none).
  validation / usage / prompt_hashes   empty-valued bookkeeping, plus `source: "v5"`.
No LLM call, no network.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Sequence, Set, Tuple

from tracker import env
from tracker.extract import draft as D
from tracker.extract import ontology as O

env.setup_imports("tgr")
from repro_core import ltlf                                        # noqa: E402

_ATOM = __import__("re").compile(r"[a-z][a-z0-9_]*\Z")
FLAGS = {"a": True, "b": True, "label": "v5"}


class CompileError(ValueError):
    pass


def _sent(s: Any) -> Tuple[str, str]:
    if isinstance(s, dict):
        return s["id"], s["text"]
    return s.id, s.text


def apply_exceptions(rules: Sequence[D.Rule]) -> List[Tuple[D.Rule, str]]:
    """(rule, final condition) for every rule that is not an exception, in input order. Each exception is
    folded into its parent with `(parent) OR (subtype AND (exc))`; several exceptions nest in input order."""
    by_id = {r.id: r for r in rules}
    if len(by_id) != len(rules):
        raise CompileError("duplicate rule ids")
    cond = {r.id: r.condition for r in rules if not r.exception_of}
    for r in rules:
        if not r.exception_of:
            continue
        p = by_id.get(r.exception_of)
        if p is None:
            raise CompileError(f"{r.id}: parent {r.exception_of!r} is not in the rule list")
        if p.exception_of:
            raise CompileError(f"{r.id}: parent {p.id} is itself an exception (no chains)")
        if p.action != r.action:
            raise CompileError(f"{r.id}: action {r.action!r} differs from parent {p.id} action {p.action!r}")
        if not r.exception_subtype:
            raise CompileError(f"{r.id}: exception without exception_subtype")
        cond[p.id] = D.exception_rewrite(cond[p.id], r.exception_subtype, r.condition)
    return [(r, cond[r.id]) for r in rules if not r.exception_of]


def _sources(o: O.Ontology, name: str, seen: Set[str]) -> Set[str]:
    """Where a fact's value comes from, in v4's words, following derived_from and subtype tests."""
    if name in seen:
        return set()
    seen.add(name)
    st = o.subtype(name)
    if st is not None:
        out: Set[str] = set()
        refs = [st.test.item] if st.test.item else (O.expr_names(st.test.expr, o)["names"]
                                                    if st.test.expr else [])
        for n in refs:
            out |= _sources(o, n, seen)
        return out | _sources(o, st.parent, seen)
    i = o.item(name)
    if i is None:
        return set()
    if i.kind == "db_field":
        return {"tool_outputs"}
    if i.kind in ("call_arg", "target_id"):
        return {"call_arguments"}
    if i.kind == "log_event":
        return {"call_arguments", "tool_outputs"}
    if i.kind == "non_code":
        who = {"user": {"user_messages"}, "agent": {"agent_messages"}}.get(i.quote_from or "either",
                                                                        {"user_messages", "agent_messages"})
        out = set(who)
    else:
        out = set()
    for d in list(i.derived_from) + list(i.key_args or []):
        out |= _sources(o, d, seen)
    return out


_ORDER = ("call_arguments", "agent_messages", "user_messages", "tool_outputs")


def _predicate(o: O.Ontology, name: str) -> dict:
    i, st = o.item(name), o.subtype(name)
    if i is None and st is None:
        raise CompileError(f"condition atom {name!r} is not an O item or subtype")
    if st is not None:
        desc = st.about or f"The {st.parent} is a {name}."
    elif i.kind == "non_code":
        desc = i.question or i.about or name
    else:
        desc = i.about or i.expr or name
    src = _sources(o, name, set())
    return {"name": name, "description": desc, "source": [s for s in _ORDER if s in src]}


def compile_rules(o: O.Ontology, rules: Sequence[D.Rule], sentences: Sequence[Any], domain: str) -> dict:
    sent = [_sent(s) for s in sentences]
    sids = {i for i, _ in sent}
    final = apply_exceptions(rules)
    # the action atom of a tool: its original name when that is a valid logic atom (the guard sees real names),
    # else its safe name (a camelCase or dashed original cannot be an atom). `tool_names` maps atom -> safe name
    # so the guard (and stage2_facts.finalize) can find the tool from the real call name.
    orig = {t.name: (t.original if t.original and _ATOM.match(t.original) else t.name) for t in o.tools}
    if len(set(orig.values())) != len(orig):
        raise CompileError("two tools share an original name")
    real_of = {t.name: (t.original or t.name) for t in o.tools}
    out_rules, preds, circuits = [], {}, {}
    for r, cond in final:
        if r.action not in orig:
            raise CompileError(f"{r.id}: action {r.action!r} is not a tool of O")
        bad = [s for s in r.sentences if s not in sids]
        if bad:
            raise CompileError(f"{r.id}: sentences {bad} are not in the sentence list")
        act = orig[r.action]
        logic = f"{act} IMPLIES ({cond})"
        errs = ltlf.syntax_errors(logic)
        if errs:
            raise CompileError(f"{r.id}: logic {logic!r}: {errs}")
        for a in D.condition_atoms(cond):
            if a in orig.values():
                raise CompileError(f"{r.id}: atom {a!r} is also a tool name")
            if a not in preds:
                preds[a] = _predicate(o, a)
        out_rules.append({"id": r.id, "action": act, "condition": cond, "description": r.description or "",
                          "sentences": list(r.sentences), "logic": logic, "actions": [act], "model_id": r.id})
        circuits.setdefault(act, []).append(r.id)
    # dispositions
    final_ids = {r.id for r, _ in final}
    exc_parent = {r.id: r.exception_of for r in rules if r.exception_of}
    by_s_rule: Dict[str, List[str]] = {}
    by_s_exc: Dict[str, List[str]] = {}
    for r in rules:
        for s in r.sentences:
            if r.id in final_ids:
                by_s_rule.setdefault(s, []).append(r.id)
            else:
                by_s_exc.setdefault(s, []).append(exc_parent[r.id])
    disp = []
    for sid, _ in sent:
        if sid in by_s_rule:
            d, ids = "rule", by_s_rule[sid]
        elif sid in by_s_exc:
            d, ids = "exception", by_s_exc[sid]
        else:
            d, ids = "no_rule", []
        disp.append({"sentence": sid, "disposition": d, "rule_ids": sorted(set(ids)),
                     "reason": "compiled by the v5 pipeline" if ids else "no rule was compiled from this sentence",
                     "model_rule_ids": []})
    numbered = "\n\n".join(f"[{i}] {t}" for i, t in sent)
    return {
        "flags": dict(FLAGS),
        "source": "v5",
        "domain": domain,
        "sentences": [{"id": i, "text": t} for i, t in sent],
        "policy_numbered": numbered,
        "rules": out_rules,
        "predicates": dict(sorted(preds.items())),
        "actions": {},
        "action_names": sorted(orig.values()),
        "tool_names": {a: n for n, a in sorted(orig.items())},                  # atom -> safe name
        "tool_originals": {a: real_of[n] for n, a in sorted(orig.items()) if real_of[n] != a},   # atom -> real name
        "circuits": dict(sorted(circuits.items())),
        "dispositions": disp,
        "background": [],
        "validation": {"remaining_errors": [], "invalid_rules_dropped": {}, "duplicates_dropped": [],
                       "repair_rounds": [], "unused_predicates": []},
        "usage": {},
        "prompt_hashes": {},
    }


def rename_atoms(rule_set: dict, fn) -> dict:
    """Copy of rule_set where atom `a` of rule `r` is renamed to fn(r, a) (None: keep). Rewrites condition and
    logic of the rule and adds the renamed predicate (a copy of the old one); a predicate no rule uses is dropped."""
    import copy
    import re
    rs = copy.deepcopy(rule_set)
    preds = rs["predicates"]
    for r in rs["rules"]:
        m = {a: fn(r, a) for a in D.condition_atoms(r["condition"])}
        m = {a: b for a, b in m.items() if b and b != a}
        if not m:
            continue
        pat = re.compile(r"\b(" + "|".join(sorted(map(re.escape, m), key=len, reverse=True)) + r")\b")
        r["condition"] = pat.sub(lambda x: m[x.group(1)], r["condition"])
        r["logic"] = f"{r['action']} IMPLIES ({r['condition']})"
        for a, b in m.items():
            preds.setdefault(b, dict(preds[a], name=b))
    used = {a for r in rs["rules"] for a in D.condition_atoms(r["condition"])}
    rs["predicates"] = {k: v for k, v in sorted(preds.items()) if k in used}
    return rs


def int_rule_ids(rule_set: dict) -> dict:
    """Copy of rule_set for the files: vendor TGR sorts rule ids with key=int and joins them as text, so every rule
    id becomes a digit string ("1".."n" in rule order; a JSON int would break the vendor str joins). The readable id ("C1.r2") moves to rule["rule_id"] (model_id keeps it too), and the top
    level gets `rule_ids` {"<int>": "<readable>"}. circuits and dispositions[].rule_ids use the digit ids.
    Already-digit ids are kept (idempotent). """
    import copy
    rs = copy.deepcopy(rule_set)
    if all(str(r["id"]).isdigit() for r in rs["rules"]):
        return rs
    num = {r["id"]: str(i) for i, r in enumerate(rs["rules"], 1)}
    rs["rule_ids"] = {i: rid for rid, i in num.items()}
    for r in rs["rules"]:
        r["rule_id"] = r["id"]
        r["id"] = num[r["id"]]
    rs["circuits"] = {a: [num[x] for x in ids] for a, ids in rs["circuits"].items()}
    for d in rs["dispositions"]:
        d["rule_ids"] = [num[x] for x in d["rule_ids"]]
    return rs


def write_rule_files(rule_set: dict, out_dir: str, domain: str) -> Dict[str, str]:
    """rule_set.json and the v4 rule table of it, in out_dir (data/v5/<domain>/). Rule ids in the files are
    digit strings (int_rule_ids); the in-memory rule_set keeps the readable ids."""
    rule_set = int_rule_ids(rule_set)
    from tracker.facts import rule_table as RT
    os.makedirs(out_dir, exist_ok=True)
    rs_path = os.path.join(out_dir, RT.RULE_SET_FILE)
    with open(rs_path, "w", encoding="utf-8") as f:
        json.dump(rule_set, f, indent=1, ensure_ascii=False, sort_keys=False)
        f.write("\n")
    rt_path = os.path.join(out_dir, RT.TABLE_FILE.format(domain))
    with open(rt_path, "w", encoding="utf-8") as f:
        f.write(RT.render(RT.build_for_path(rs_path)))
    return {"rule_set": rs_path, "rule_table": rt_path}
