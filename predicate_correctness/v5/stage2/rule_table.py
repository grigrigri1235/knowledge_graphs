"""Stage 2: rule_table_<domain>.json (B48)."""
from __future__ import annotations

POL = {"pos": "positive", "neg": "negative"}


def build_table(domain: str, rules: list[dict], row_info: dict, facts: dict) -> dict:
    """row_info: rule id -> {"facts", "polarity", "blocking"} computed on the logic condition."""
    rows = []
    for r in rules:
        i = row_info[r["id"]]
        rows.append({"id": r["id"], "rule_id": r["rule_id"], "action": r["action"],
                     "facts": sorted(i["polarity"]),
                     "polarity": {a: POL[p] for a, p in i["polarity"].items()},
                     "blocking_values": {a: [i["blocking"][a]] for a in i["polarity"]},
                     "cited_sentences": list(r["sentences"])})
    tf = {n: {"blocking_value": f["blocking_value"], "rules": list(f["rules"]), "sentences": list(f["policy"])}
          for n, f in facts.items()}
    twins = sum(1 for n in facts if n.endswith("__bv_true"))
    stubs = sum(1 for f in facts.values() if f["stub"] is not None)
    return {"version": 1, "domain": domain, "rules": rows, "facts": tf,
            "counts": {"rules": len(rows), "facts": len(facts), "twins": twins, "stubs": stubs}}
