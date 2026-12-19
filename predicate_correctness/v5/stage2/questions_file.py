"""Stage 2: questions.json (B44-B47)."""
from __future__ import annotations

from v5.stage2.facts import kv
from v5.stage2.files import sha256_entry


def build_questions(o, items_in_order: list[str], kmap: dict, facts: dict, no_allow: set[str]) -> dict:
    """items_in_order: non_code names that get a K id, in O item order."""
    by_name = {i.name: i for i in o.items}
    out = {}
    for name in items_in_order:
        it = by_name[name]
        skip = kv(it, "skip")
        names = sorted(n for n, f in facts.items() if f["item"] == name and f["stub"] is None)
        allow = {n: (not facts[n]["blocking_value"]) for n in names if n not in no_allow}
        e = {"id": kmap[name], "item": name, "facts": names, "question": kv(it, "question"),
             "second": kv(it, "second"), "quote_from": kv(it, "quote_from"),
             "key_args": list(kv(it, "key_args") or []), "on_unclear": kv(it, "on_unclear") or "block",
             "skip": skip, "skip_value": kv(it, "skip_value") if skip else None, "allow": allow}
        e["text_sha256"] = sha256_entry(e)
        out[kmap[name]] = e
    return out
