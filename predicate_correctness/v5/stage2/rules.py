"""Stage 2: sentence-id check, exception checks, fold (B8-B12)."""
from __future__ import annotations

from dataclasses import dataclass, field

from v5.stage2.files import sort_sentences


@dataclass
class Ent:
    rule: object
    cond: str
    own: list[str]
    sentences: list[str]
    folded: list[str] = field(default_factory=list)
    folded_sentences: list[str] = field(default_factory=list)


def _record_free(o, action) -> bool:
    """B9: a tool of O with no argument that has `refers_to`."""
    t = next((t for t in o.tools if t.name == action), None)
    return t is not None and not any(getattr(a, "refers_to", None) for a in t.args)


def prepare(o, rules, chunks):
    """Returns (ents of plain kept rules, drops [(rule, reason)], exc_parent {exc id: parent id})."""
    sent_ids = {s.id for c in chunks for s in c.sentences}
    tools = {t.name for t in o.tools}
    subtypes = {s.name for s in o.subtypes}
    order = {r.id: i for i, r in enumerate(rules)}
    by_id = {r.id: r for r in rules}
    dropped: dict[str, str] = {}
    drops: list = []

    def drop(r, reason):
        dropped[r.id] = reason
        drops.append((r, reason))

    for r in rules:
        if any(s not in sent_ids for s in r.sentences):
            drop(r, "unknown sentence id")
        elif r.action not in tools:
            drop(r, "unknown action")
    valid_exc: dict[str, list] = {}
    exc_parent: dict[str, str] = {}
    for r in rules:
        if r.exception_of is None or r.id in dropped:
            continue
        p = by_id.get(r.exception_of)
        ok = (p is not None and p.id not in dropped and order[p.id] < order[r.id]
              and p.exception_of is None and p.action == r.action
              and (r.exception_subtype in subtypes
                   if r.exception_subtype is not None else _record_free(o, r.action)))
        if not ok:
            drop(r, "broken exception")
        else:
            valid_exc.setdefault(p.id, []).append(r)
            exc_parent[r.id] = p.id
    ents = []
    for r in rules:
        if r.exception_of is not None or r.id in dropped:
            continue
        e = Ent(r, r.condition, sort_sentences(r.sentences), sort_sentences(r.sentences))
        for x in valid_exc.get(r.id, []):
            if x.exception_subtype is None:
                e.cond = f"({e.cond}) OR ({x.condition})"
            else:
                e.cond = f"({e.cond}) OR ({x.exception_subtype} AND ({x.condition}))"
            e.folded.append(x.id)
            e.folded_sentences += list(x.sentences)
            e.sentences = sort_sentences(e.sentences + list(x.sentences))
        ents.append(e)
    return ents, drops, exc_parent
