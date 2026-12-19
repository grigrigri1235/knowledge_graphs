"""Stage 2: cross-file consistency check (B54)."""
from __future__ import annotations

import re

from v5 import formula
from v5.stage2 import files as FI

RS_KEYS = {"flags", "domain", "rules", "rule_ids", "predicates", "action_names", "circuits", "sentences", "dispositions"}
RULE_KEYS = {"id", "rule_id", "model_id", "chunk", "description", "action", "condition", "logic", "sentences", "actions", "folded"}
FACT_KEYS = {"item", "kind", "sources", "parts", "combine", "blocking_value", "rules", "policy", "missing", "stub"}
PART_KEYS = {"source", "expr", "question", "if_nonexistent", "about", "log_event"}
Q_KEYS = {"id", "item", "facts", "question", "second", "quote_from", "key_args", "on_unclear", "skip", "skip_value", "allow", "text_sha256"}
ROW_KEYS = {"id", "rule_id", "action", "facts", "polarity", "blocking_values", "cited_sentences"}
SOURCES = {"database", "event", "arguments", "structure", "question"}


def _keys(p, label, d, want):
    if not isinstance(d, dict):
        p.append(f"{label}: not an object")
        return False
    if set(d) != want:
        p.append(f"{label}: keys differ (missing {sorted(want - set(d))}, extra {sorted(set(d) - want)})")
        return False
    return True


def run_check(c) -> list[str]:
    p: list[str] = []
    rs, fa, qs, rt = c.rule_set, c.facts, c.questions, c.rule_table
    _keys(p, "rule_set", rs, RS_KEYS)
    _keys(p, "facts.json", fa, {"schema_version", "domain", "facts"})
    _keys(p, "questions.json", qs, {"schema_version", "domain", "questions"})
    _keys(p, "rule_table", rt, {"version", "domain", "rules", "facts", "counts"})
    need_rs = {"rules", "rule_ids", "predicates", "action_names", "circuits", "sentences", "dispositions"}
    if (not isinstance(rs, dict) or not need_rs <= set(rs) or not isinstance(fa, dict) or "facts" not in fa
            or not isinstance(qs, dict) or "questions" not in qs or not isinstance(rt, dict)
            or not {"rules", "facts"} <= set(rt)):
        return p
    facts, qd, preds = fa["facts"], qs["questions"], rs["predicates"]
    actions = rs["action_names"]
    sent_ids = {s["id"] for s in rs["sentences"]}
    rules = rs["rules"]
    for r in rules:
        _keys(p, f"rule {r.get('id')}", r, RULE_KEYS)
    # (d)
    ids = [r.get("id") for r in rules]
    if ids != [str(i + 1) for i in range(len(rules))]:
        p.append(f"rule ids are not 1..{len(rules)}: {ids}")
    if rs["rule_ids"] != {r.get("id"): r.get("rule_id") for r in rules}:
        p.append("rule_ids does not match rules")
    circ: dict = {}
    for r in rules:
        circ.setdefault(r.get("action"), []).append(r.get("id"))
    if rs["circuits"] != circ:
        p.append("circuits does not match rules")
    # (c), (b)
    logic_atoms: dict[str, set] = {}
    for r in rules:
        m = re.fullmatch(r"(\S+) IMPLIES \((.*)\)", r.get("logic", ""), re.S)
        if not m or m.group(1) != r.get("action") or m.group(1) not in actions:
            p.append(f"rule {r.get('id')}: logic is not '<action> IMPLIES (<cond>)' with a known action")
            continue
        try:
            at = formula.atoms(formula.parse_condition(m.group(2)))
        except Exception as e:
            p.append(f"rule {r.get('id')}: condition does not parse: {e}")
            continue
        logic_atoms[r["id"]] = set(at)
        for a in at:
            if a not in facts or a not in preds:
                p.append(f"rule {r['id']}: atom {a} is not in facts and predicates")
    if set(preds) != set(facts):
        p.append("predicates keys differ from facts keys")
    # table rows
    rows = {row.get("id"): row for row in rt["rules"] if isinstance(row, dict)}
    for row in rt["rules"]:
        _keys(p, f"table row {row.get('id') if isinstance(row, dict) else '?'}", row, ROW_KEYS)
    if set(rows) != set(ids):
        p.append("rule table rows differ from rules")
    need: dict[str, set] = {}
    for rid_, row in rows.items():
        if set(row) != ROW_KEYS:
            continue
        if set(row["facts"]) != logic_atoms.get(rid_, set()):
            p.append(f"table row {rid_}: facts differ from logic atoms")
        for a, bvs in row["blocking_values"].items():
            if bvs not in ([True], [False]):
                p.append(f"table row {rid_}: blocking_values of {a} is {bvs}")
            else:
                need.setdefault(a, set()).add(bvs[0])
        for a, pol in row["polarity"].items():
            if pol not in ("positive", "negative"):
                p.append(f"table row {rid_}: polarity of {a} is {pol}")
    for a, v in need.items():
        if len(v) > 1:
            p.append(f"fact {a} needs two blocking values")
    # facts
    for n, f in facts.items():
        if not _keys(p, f"fact {n}", f, FACT_KEYS):
            continue
        used = {r["id"] for r in rules if n in logic_atoms.get(r["id"], set())}
        if set(f["rules"]) != used or f["rules"] != sorted(f["rules"], key=int):
            p.append(f"fact {n}: rules differ from rules that use it")
        tf = rt["facts"].get(n)
        if tf is None or tf.get("blocking_value") != f["blocking_value"]:
            p.append(f"fact {n}: blocking_value differs from the rule table")
        if need.get(n) and need[n] != {f["blocking_value"]}:
            p.append(f"fact {n}: blocking_value differs from the values the rules need")
        if not f["policy"] or any(s not in sent_ids for s in f["policy"]):
            p.append(f"fact {n}: policy empty or has unknown sentence")
        if n in actions or n != n.lower():
            p.append(f"fact {n}: name equals an action name or is not lower case")
        if n.endswith("__bv_true") and (c.o.item(n) is not None or c.o.subtype(n) is not None):
            p.append(f"fact {n}: twin name collides with an O name")
        parts = f["parts"]
        if not parts:
            p.append(f"fact {n}: no parts")
        for pid, pt in parts.items():
            if _keys(p, f"fact {n} part {pid}", pt, PART_KEYS):
                if pt["source"] not in f["sources"]:
                    p.append(f"fact {n} part {pid}: source not in sources")
                if pt["question"] is not None and pt["question"] not in qd:
                    p.append(f"fact {n} part {pid}: question {pt['question']} missing")
        if set(f["sources"]) != {pt.get("source") for pt in parts.values()} or not set(f["sources"]) <= SOURCES:
            p.append(f"fact {n}: sources do not match parts")
        used_ids = set(re.findall(r"[a-z]+", re.sub(r"\b(AND|OR|NOT)\b", " ", f["combine"])))
        if used_ids != set(parts):
            p.append(f"fact {n}: combine uses {sorted(used_ids)} but parts are {sorted(parts)}")
        item = c.o.item(f["item"])
        if f["stub"] is None and item is not None and item.kind == "non_code" and item.extra.get("skip"):
            b = parts.get("b")
            if b is None or b["expr"] != item.extra["skip"]:
                p.append(f"fact {n}: skip part differs from the item skip")
    # (g)
    for r in rules:
        for s in r.get("sentences", []):
            if s not in sent_ids:
                p.append(f"rule {r['id']}: unknown sentence {s}")
    ds = [d["sentence"] for d in rs["dispositions"]]
    if sorted(ds, key=FI.snum) != [s["id"] for s in rs["sentences"]] or len(set(ds)) != len(ds):
        p.append("dispositions: not exactly one per sentence")
    # (i), (k), (l)
    for k, e in qd.items():
        if not _keys(p, f"question {k}", e, Q_KEYS):
            continue
        if e["id"] != k:
            p.append(f"question {k}: id differs from key")
        for n in e["facts"]:
            if n not in facts:
                p.append(f"question {k}: fact {n} missing")
        if not set(e["allow"]) <= set(e["facts"]):
            p.append(f"question {k}: allow keys not among facts")
        if e["text_sha256"] != FI.sha256_entry(e):
            p.append(f"question {k}: text_sha256 does not match")
        for n in e["facts"]:
            b = facts.get(n, {}).get("parts", {}).get("b")
            if e["skip"] is not None and b is not None and b.get("expr") != e["skip"]:
                p.append(f"question {k}: skip differs from fact {n} skip part")
    return p
