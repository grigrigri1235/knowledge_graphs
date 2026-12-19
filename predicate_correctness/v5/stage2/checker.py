"""Stage 2: cross-file consistency check (B54)."""
from __future__ import annotations

import re

from v5 import formula
from v5.stage2 import files as FI
from v5.stage2.facts import kv

RS_KEYS = {"flags", "domain", "rules", "rule_ids", "predicates", "action_names", "circuits", "sentences", "dispositions"}
RULE_KEYS = {"id", "rule_id", "model_id", "chunk", "description", "action", "condition", "logic", "sentences", "actions", "folded"}
FACT_KEYS = {"item", "kind", "sources", "parts", "combine", "blocking_value", "rules", "policy", "missing", "stub"}
PART_KEYS = {"source", "expr", "question", "if_nonexistent", "about", "log_event"}
Q_KEYS = {"id", "item", "facts", "question", "second", "quote_from", "key_args", "on_unclear", "skip", "skip_value", "allow", "text_sha256"}
ROW_KEYS = {"id", "rule_id", "action", "facts", "polarity", "blocking_values", "cited_sentences"}
PRED_KEYS = {"name", "description", "source"}
SENT_KEYS = {"id", "text"}
DISP_KEYS = {"sentence", "disposition", "rule_ids", "reason", "model_rule_ids"}
TF_KEYS = {"blocking_value", "rules", "sentences"}
COUNT_KEYS = {"rules", "facts", "twins", "stubs"}
STUB_KEYS = {"reason", "by"}
LOGEV_KEYS = {"tool", "arg", "ok"}
FLAG_KEYS = {"a", "b", "label"}
FACT_KINDS = {"code", "db_field", "call_arg", "target_id", "log_event", "non_code", "subtype"}
K_RE = re.compile(r"K[0-9]+")
SOURCES = {"database", "event", "arguments", "structure", "question"}


def _keys(p, label, d, want):
    if not isinstance(d, dict):
        p.append(f"{label}: not an object")
        return False
    if set(d) != want:
        p.append(f"{label}: keys differ (missing {sorted(want - set(d))}, extra {sorted(set(d) - want)})")
        return False
    return True


def _is_bool(v):
    return isinstance(v, bool)


def _is_one(v):
    return isinstance(v, int) and not isinstance(v, bool) and v == 1


def _types(p, rs, fa, qs, rt):
    """B54(a): value types, enums and nested key sets."""
    for label, d, key in (("rule_set", rs, "domain"), ("facts.json", fa, "domain"),
                          ("questions.json", qs, "domain"), ("rule_table", rt, "domain")):
        if isinstance(d, dict) and key in d and not isinstance(d[key], str):
            p.append(f"{label}: domain is not text")
    for label, d, key in (("facts.json", fa, "schema_version"), ("questions.json", qs, "schema_version"),
                          ("rule_table", rt, "version")):
        if isinstance(d, dict) and key in d and not _is_one(d[key]):
            p.append(f"{label}: {key} is not the int 1")
    fl = rs.get("flags") if isinstance(rs, dict) else None
    if fl is not None and _keys(p, "flags", fl, FLAG_KEYS):
        if not _is_bool(fl["a"]) or not _is_bool(fl["b"]) or not isinstance(fl["label"], str):
            p.append("flags: wrong value types")
    if isinstance(rs, dict):
        for k, e in (rs.get("predicates") or {}).items():
            if _keys(p, f"predicate {k}", e, PRED_KEYS) and not isinstance(e["source"], list):
                p.append(f"predicate {k}: source is not a list")
        for e in rs.get("sentences") or []:
            _keys(p, f"sentence {e.get('id') if isinstance(e, dict) else '?'}", e, SENT_KEYS)
        for e in rs.get("dispositions") or []:
            if _keys(p, f"disposition {e.get('sentence') if isinstance(e, dict) else '?'}", e, DISP_KEYS) \
                    and e["disposition"] not in ("rule", "exception", "no_rule"):
                p.append(f"disposition {e['sentence']}: bad disposition {e['disposition']!r}")
    if isinstance(rt, dict):
        for k, e in (rt.get("facts") or {}).items():
            if _keys(p, f"table fact {k}", e, TF_KEYS) and not _is_bool(e["blocking_value"]):
                p.append(f"table fact {k}: blocking_value is not a bool")
        if isinstance(rt.get("counts"), dict) and _keys(p, "counts", rt["counts"], COUNT_KEYS):
            if not all(isinstance(v, int) and not isinstance(v, bool) for v in rt["counts"].values()):
                p.append("counts: values are not ints")
    if isinstance(fa, dict) and isinstance(fa.get("facts"), dict):
        for n, f in fa["facts"].items():
            if not isinstance(f, dict):
                continue
            if "blocking_value" in f and not _is_bool(f["blocking_value"]):
                p.append(f"fact {n}: blocking_value is not a bool")
            if f.get("kind") not in FACT_KINDS:
                p.append(f"fact {n}: bad kind {f.get('kind')!r}")
            st = f.get("stub")
            if st is not None and _keys(p, f"fact {n} stub", st, STUB_KEYS) and st["by"] not in ("stage1", "stage2"):
                p.append(f"fact {n}: stub.by is {st['by']!r}")
            for pid, pt in (f.get("parts") or {}).items():
                if not isinstance(pt, dict):
                    continue
                if "if_nonexistent" in pt and not _is_bool(pt["if_nonexistent"]):
                    p.append(f"fact {n} part {pid}: if_nonexistent is not a bool")
                q = pt.get("question")
                if q is not None and not (isinstance(q, str) and K_RE.fullmatch(q)):
                    p.append(f"fact {n} part {pid}: question {q!r} is not K<n>")
                le = pt.get("log_event")
                if le is not None:
                    _keys(p, f"fact {n} part {pid} log_event", le, LOGEV_KEYS)
                if (_is_bool(f.get("blocking_value")) and _is_bool(pt.get("if_nonexistent"))
                        and pt["if_nonexistent"] != (False if pid == "b" else f["blocking_value"])):
                    p.append(f"fact {n} part {pid}: if_nonexistent differs from the blocking value (B21)")
    if isinstance(qs, dict) and isinstance(qs.get("questions"), dict):
        for k, e in qs["questions"].items():
            if not isinstance(e, dict):
                continue
            if e.get("quote_from") not in ("user", "agent", "either"):
                p.append(f"question {k}: bad quote_from {e.get('quote_from')!r}")
            if e.get("on_unclear") not in ("block", "allow"):
                p.append(f"question {k}: bad on_unclear {e.get('on_unclear')!r}")
            if e.get("skip_value") is not None and not _is_bool(e["skip_value"]):
                p.append(f"question {k}: skip_value is not a bool")
            al = e.get("allow")
            if isinstance(al, dict):
                for n, v in al.items():
                    if not _is_bool(v):
                        p.append(f"question {k}: allow {n} is not a bool")
                    else:
                        bvf = (fa.get("facts", {}).get(n) or {}).get("blocking_value") if isinstance(fa, dict) else None
                        if _is_bool(bvf) and v != (not bvf):
                            p.append(f"question {k}: allow {n} differs from the blocking value (B31)")


def run_check(c) -> list[str]:
    p: list[str] = []
    rs, fa, qs, rt = c.rule_set, c.facts, c.questions, c.rule_table
    _keys(p, "rule_set", rs, RS_KEYS)
    _keys(p, "facts.json", fa, {"schema_version", "domain", "facts"})
    _keys(p, "questions.json", qs, {"schema_version", "domain", "questions"})
    _keys(p, "rule_table", rt, {"version", "domain", "rules", "facts", "counts"})
    _types(p, rs, fa, qs, rt)
    need_rs = {"rules", "rule_ids", "predicates", "action_names", "circuits", "sentences", "dispositions"}
    if (not isinstance(rs, dict) or not need_rs <= set(rs) or not isinstance(fa, dict) or "facts" not in fa
            or not isinstance(qs, dict) or "questions" not in qs or not isinstance(rt, dict)
            or not {"rules", "facts"} <= set(rt)):
        return p
    facts, qd, preds = fa["facts"], qs["questions"], rs["predicates"]
    actions = rs["action_names"]
    sent_ids = {s["id"] for s in rs["sentences"]}
    rules = rs["rules"]
    bad_rules: set = set()
    for r in rules:
        if _keys(p, f"rule {r.get('id')}", r, RULE_KEYS):
            for k in ("sentences", "folded", "actions"):
                if not (isinstance(r[k], list) and all(isinstance(x, str) for x in r[k])):
                    p.append(f"rule {r.get('id')}: {k} is not a list of text")
                    bad_rules.add(r.get("id"))
            if isinstance(r["actions"], list) and r["actions"] != [r["action"]]:
                p.append(f"rule {r.get('id')}: actions differ from action")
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
            elif row["blocking_values"].get(a) in ([True], [False]) and row["blocking_values"][a] != [pol == "negative"]:
                p.append(f"table row {rid_}: blocking_values of {a} contradicts its polarity")
        rule = next((r for r in rules if r.get("id") == rid_), None)
        if rule is not None and rid_ not in bad_rules:
            if row["rule_id"] != rule.get("rule_id") or row["action"] != rule.get("action"):
                p.append(f"table row {rid_}: rule_id or action differs from the rule")
            if row["cited_sentences"] != rule.get("sentences"):
                p.append(f"table row {rid_}: cited_sentences differ from the rule sentences")
            if row["facts"] != sorted(row["facts"]) or set(row["polarity"]) != set(row["facts"]) \
                    or set(row["blocking_values"]) != set(row["facts"]):
                p.append(f"table row {rid_}: facts, polarity and blocking_values keys differ")
    for a, v in need.items():
        if len(v) > 1:
            p.append(f"fact {a} needs two blocking values")
    if set(rt["facts"]) != set(facts):
        p.append("rule table facts keys differ from facts keys")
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
        elif tf.get("rules") != f["rules"] or tf.get("sentences") != f["policy"]:
            p.append(f"fact {n}: rules or sentences differ from the rule table")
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
        if len(set(f["sources"])) != len(f["sources"]):
            p.append(f"fact {n}: sources has repeats")
        qparts = [pid for pid, pt in parts.items() if isinstance(pt, dict) and pt.get("source") == "question"]
        for pid in qparts:
            if parts[pid].get("question") is None:
                p.append(f"fact {n} part {pid}: source is question but question is null")
        if len(qparts) > 1:
            p.append(f"fact {n}: several question parts")
        elif qparts and re.findall(r"[a-z]+", re.sub(r"\b(AND|OR|NOT)\b", " ", f["combine"]))[-1:] != qparts:
            p.append(f"fact {n}: question part is not the last atom of combine")
        used_ids = set(re.findall(r"[a-z]+", re.sub(r"\b(AND|OR|NOT)\b", " ", f["combine"])))
        if used_ids != set(parts):
            p.append(f"fact {n}: combine uses {sorted(used_ids)} but parts are {sorted(parts)}")
        item = c.o.item(f["item"])
        if f["stub"] is None and item is not None and item.kind == "non_code" and kv(item, "skip"):
            b = parts.get("b")
            if b is None or b["expr"] != kv(item, "skip"):
                p.append(f"fact {n}: skip part differs from the item skip")
            elif f["combine"] != ("b OR a" if kv(item, "skip_value") else "NOT b AND a"):
                p.append(f"fact {n}: combine differs from the skip value")
    # (g)
    for r in rules:
        if r.get("id") in bad_rules:
            continue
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
