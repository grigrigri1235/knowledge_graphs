"""Stage 2: compile rules, facts, questions and the rule table (no model calls)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from v5.draft import Rule
    from v5.ontology import O
    from v5.splitter import Chunk


@dataclass(frozen=True)
class Drop:
    rule_id: str  # readable id, e.g. "C3.r5"
    chunk: str
    reason: str  # one of REASONS


@dataclass(frozen=True)
class Stub:
    name: str
    reason: str
    counts_in_rate: bool


@dataclass
class Compiled:
    o: "O"
    policy_text: str
    rule_set: dict
    facts: dict
    questions: dict
    rule_table: dict
    drops: list[Drop]
    stubs: list[Stub]
    warnings: list[dict]


@dataclass(frozen=True)
class Bind:
    via: str  # "arg" | "fk"
    arg: str
    field: str | None


REASONS = ("unknown sentence id", "broken exception", "unknown action",
           "respond rule names a Stage 2 stub", "respond rule names a stub")


class Stage2Error(Exception):
    """Fixpoint cap hit, or input broken beyond a drop."""


class CompiledFormatError(Exception):
    """Missing file, bad JSON, wrong top shape."""

    problems: list[str]


TWIN = "__bv_true"


def _analyze(cx, ents):
    """One round of B26-B27, B35, B33, B38 over the kept rules."""
    from v5 import formula
    from v5.stage2.facts import kv
    needs: dict[str, set] = {}
    both: set[str] = set()
    trees = {}
    for e in ents:
        tree = formula.parse_condition(e.cond)
        trees[e.rule.id] = tree
        for a, p in formula.polarity(tree).items():
            needs.setdefault(a, set()).update({False, True} if p == "both" else {p == "neg"})
            if p == "both":
                both.add(a)
    bv = {a: (n == {True}) for a, n in needs.items()}
    twins = {a for a, n in needs.items() if n == {False, True}}
    s2: dict[str, str] = {}
    skipq = {n for n, it in cx.items.items()
             if it.kind == "non_code" and not cx.is_broken(n)
             and any(cx.kind(m) == "non_code" for m in cx.closure_of(cx.expr_names(kv(it, "skip"))))}
    for a in needs:
        if cx.kind(a) is None:
            s2[a] = "unknown name"
        elif cx.is_broken(a):
            continue
        else:
            br = sorted(n for n in cx.closure(a) if n != a and cx.is_broken(n))
            sq = sorted(n for n in cx.closure(a) if n != a and n in skipq)
            if br:
                s2[a] = f"reaches broken {br[0]}"
            elif a in skipq:
                s2[a] = "skip reads a question"
            elif sq:
                s2[a] = f"reaches stub {sq[0]}"
            elif cx.several_questions(a):
                s2[a] = "reaches several questions"
            elif any(a in formula.atoms(trees[e.rule.id]) and cx.unbound(a, e.rule.action) for e in ents):
                s2[a] = "unbound name"
            for n in sq:
                s2.setdefault(n, "skip reads a question")
    for a, it in cx.items.items():
        if it.kind == "non_code" and a not in s2 and not cx.is_broken(a) and kv(it, "skip") is None \
                and kv(it, "skip_value") is not None and a in needs:
            vals = {bv[a]} | ({True} if a in twins else set())
            if kv(it, "skip_value") in vals:
                s2[a] = "kept skip value is blocking"
    changed = True
    while changed:  # a stub spreads to every atom that reaches it (B33)
        changed = False
        for a in needs:
            if a in s2 or cx.kind(a) is None or cx.is_broken(a):
                continue
            hit = sorted(n for n in cx.closure(a) if n != a and n in s2)
            if hit:
                s2[a] = f"reaches stub {hit[0]}"
                changed = True
    return trees, needs, bv, twins, both, s2


def compile(o: "O", rules: "list[Rule]", chunks: "list[Chunk]", *,
            warnings: list[dict] | None = None) -> Compiled:
    """Fold, drop, compile, fill bookkeeping. Never evaluates, never calls a model. Raises Stage2Error on an internal fault."""
    try:
        return _compile(o, rules, chunks, warnings)
    except Stage2Error:
        raise
    except Exception as e:
        raise Stage2Error(f"internal fault: {type(e).__name__}: {e}") from e


def _compile(o, rules, chunks, warnings):
    from v5 import formula, ontology, splitter
    from v5.stage2.facts import kv
    from v5.stage2 import facts as F, files as FI, questions_file as Q, rule_table as RT, rules as R
    if not isinstance(rules, list) or not all(hasattr(r, "exception_of") for r in rules):
        raise Stage2Error("rules is not a list of Rule")
    warns: list[dict] = []
    cx = F.Ctx(o)
    ents, raw_drops, exc_parent = R.prepare(o, rules, chunks)
    drops = [Drop(r.id, r.chunk, why) for r, why in raw_drops]
    reason_of = {r.id: why for r, why in raw_drops}
    cap = len(o.items) + len(rules) + 1
    s2_all: dict[str, str] = {}
    for _ in range(cap):
        trees, needs, bv, twins, both, s2 = _analyze(cx, ents)
        for k, v in s2.items():
            s2_all.setdefault(k, v)
        drop_now = []
        for e in ents:
            tool = cx.tools.get(e.rule.action)
            if tool is None or tool.kind != "respond":
                continue
            names = set()
            for a in formula.atoms(trees[e.rule.id]):
                names |= cx.closure(a) | {a}
            if names & set(s2_all):
                drop_now.append((e, "respond rule names a Stage 2 stub"))
            elif any(cx.kind(n) and cx.is_broken(n) for n in names):
                drop_now.append((e, "respond rule names a stub"))
        if not drop_now:
            break
        gone = {e.rule.id for e, _ in drop_now}
        for e, why in drop_now:
            drops.append(Drop(e.rule.id, e.rule.chunk, why))
            reason_of[e.rule.id] = why
            for x in e.folded:
                reason_of[x] = why
        ents = [e for e in ents if e.rule.id not in gone]
    else:
        raise Stage2Error("fixpoint cap hit")
    rid = {e.rule.id: str(i + 1) for i, e in enumerate(ents)}
    reach_names: set[str] = set()
    for a in needs:
        if a in s2_all or (cx.kind(a) and cx.is_broken(a)):
            continue
        reach_names |= cx.closure(a) | {a}
    stubbed = set(s2_all) | {n for n in reach_names if cx.kind(n) and cx.is_broken(n)}
    q_items = [i.name for i in o.items if i.kind == "non_code" and i.name in reach_names and i.name not in stubbed]
    kmap = {n: f"K{i + 1}" for i, n in enumerate(q_items)}
    rule_entries, row_info = [], {}
    atoms_of: dict[str, list[str]] = {}
    for e in ents:
        r = e.rule
        cond_logic = e.cond
        pol0 = formula.polarity(trees[r.id])
        for a in formula.atoms(trees[r.id]):
            if a in twins:
                cond_logic = formula.rename_negated(cond_logic, a, a + TWIN)
            if pol0.get(a) == "both":
                warns.append({"stage": "stage2", "chunk": r.chunk, "part": r.id, "kind": "both_polarity",
                              "detail": f"atom {a} is used both plain and under NOT in rule {r.id}"})
        pol = formula.polarity(formula.parse_condition(cond_logic))
        row_info[rid[r.id]] = {"polarity": pol, "blocking": {a: formula.blocking_direction(p) for a, p in pol.items()}}
        atoms_of[rid[r.id]] = list(pol)
        rule_entries.append({"id": rid[r.id], "rule_id": r.id, "model_id": r.id, "chunk": r.chunk,
                             "description": r.description or "", "action": r.action, "condition": e.cond,
                             "logic": f"{r.action} IMPLIES ({cond_logic})", "sentences": list(e.sentences),
                             "actions": [r.action], "folded": list(e.folded)})
    rules_of: dict[str, list[str]] = {}
    sents_of: dict[str, list[str]] = {}
    for e in ents:
        n = rid[e.rule.id]
        for a in atoms_of[n]:
            rules_of.setdefault(a, []).append(n)
            base = a[:-len(TWIN)] if a.endswith(TWIN) and a[:-len(TWIN)] in twins else a
            sents_of.setdefault(base, []).extend(e.sentences)
    facts: dict[str, dict] = {}
    stubs: list[Stub] = []
    for a in sorted(s2_all):
        if a not in needs:
            rc = cx.rec(a)
            stubs.append(Stub(a, s2_all[a], bool(rc is not None and getattr(rc, "provenance", "") == "added")))
    for a in sorted(needs):
        rec = cx.rec(a)
        own = list(getattr(rec, "sentences", []) or []) if rec is not None and getattr(rec, "provenance", "") != "layer0" else []
        policy = FI.sort_sentences(own) or FI.sort_sentences(sents_of.get(a, []))
        stub = None
        if a in s2_all:
            stub = (s2_all[a], "stage2")
            stubs.append(Stub(a, s2_all[a], bool(rec is not None and rec.provenance == "added")))
        elif cx.kind(a) is not None and cx.is_broken(a):
            stub = (cx.broken_reason(a), "stage1")
        for name, b in ((a, bv[a]), (a + TWIN, True)):
            if name != a and a not in twins:
                continue
            if cx.kind(a) is not None:
                f = F.build_fact(cx, a, b, None if name == a else a, kmap, stub, policy)
            else:
                f = {"item": a, "kind": "code", "sources": ["structure"],
                     "parts": {"a": F.stub_part(a, stub[0], b)}, "combine": "a", "blocking_value": b,
                     "rules": [], "policy": policy, "missing": F.missing_text(b),
                     "stub": {"reason": stub[0], "by": "stage2"}}
            f["rules"] = sorted(rules_of.get(name, []), key=int)
            facts[name] = f
    no_allow = set(both) | {a + TWIN for a in both if a in twins}
    questions = Q.build_questions(o, q_items, kmap, facts, no_allow)
    circuits: dict[str, list[str]] = {}
    for re_ in rule_entries:
        circuits.setdefault(re_["action"], []).append(re_["id"])
    sentences = [{"id": s.id, "text": s.text} for c in chunks for s in c.sentences]
    disp = []
    for s in sentences:
        sid = s["id"]
        citing = [r for r in rules if sid in r.sentences]
        kept_own = [e for e in ents if sid in e.own]
        kept_any = [e for e in ents if sid in e.sentences]
        d = "rule" if kept_own else ("exception" if kept_any else "no_rule")
        reason = ""
        if citing and not kept_any and all(r.id in reason_of for r in citing):
            reason = f"rule dropped: {reason_of[citing[0].id]}"
        disp.append({"sentence": sid, "disposition": d, "rule_ids": [rid[e.rule.id] for e in kept_any],
                     "reason": reason, "model_rule_ids": [r.id for r in citing]})
    rule_set = {"flags": {"a": True, "b": True, "label": "v5"}, "domain": o.domain, "rules": rule_entries,
                "rule_ids": {r["id"]: r["rule_id"] for r in rule_entries},
                "predicates": {n: {"name": n, "description": (getattr(cx.rec(f["item"]), "about", None) or ""),
                                   "source": list(f["sources"])} for n, f in facts.items()},
                "action_names": [t.name for t in o.tools], "circuits": circuits,
                "sentences": sentences, "dispositions": disp}
    table = RT.build_table(o.domain, rule_entries, row_info, facts)
    for w in ontology.wording_warnings(o):
        warns.append({"stage": "stage2", "chunk": "", "part": "", "kind": "wording", "detail": f"{w.record}: {w.text}"})
    if warnings is not None:
        warnings.extend(warns)
    return Compiled(o=o, policy_text=splitter.numbered(chunks), rule_set=rule_set,
                    facts={"schema_version": 1, "domain": o.domain, "facts": facts},
                    questions={"schema_version": 1, "domain": o.domain, "questions": questions},
                    rule_table=table, drops=drops, stubs=stubs, warnings=warns)


def check(c: Compiled) -> list[str]:
    """Cross-file consistency problems; [] when fine. Never raises."""
    from v5.stage2.checker import run_check
    try:
        return run_check(c)
    except Exception as e:
        return [f"check crashed: {type(e).__name__}: {e}"]


def write(c: Compiled, out_dir: Path) -> list[Path]:
    """Write the six files (also when check() has problems). Does not delete other files."""
    from v5 import ontology
    from v5.stage2 import files as FI
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = [out / FI.RULE_SET, out / FI.FACTS, out / FI.QUESTIONS, out / FI.table_name(c.o.domain),
             out / FI.O_FILE, out / FI.POLICY]
    FI.write_json(paths[0], c.rule_set)
    FI.write_json(paths[1], c.facts)
    FI.write_json(paths[2], c.questions)
    FI.write_json(paths[3], c.rule_table)
    ontology.save(c.o, paths[4])
    paths[5].write_bytes((c.policy_text + "\n").encode("utf-8"))
    return paths


def load(out_dir: Path) -> Compiled:
    """Read the six files into a Compiled (drops/stubs/warnings empty). Raises CompiledFormatError."""
    import json
    from v5 import ontology
    from v5.stage2 import files as FI
    out = Path(out_dir)

    def fail(msg):
        e = CompiledFormatError(msg)
        e.problems = [msg]
        return e

    try:
        o = ontology.load(out / FI.O_FILE)
    except FileNotFoundError:
        raise fail(f"missing file {FI.O_FILE}")
    except (OSError, ValueError, ontology.OntologyFormatError) as e:
        raise fail(f"bad {FI.O_FILE}: {e}")

    def rd(name, shape):
        p = out / name
        if not p.is_file() and not p.exists():
            raise fail(f"missing file {name}")
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except OSError as e:
            raise fail(f"cannot read {name}: {e}")
        except ValueError as e:
            raise fail(f"bad JSON in {name}: {e}")
        if not isinstance(d, dict) or not all(isinstance(d.get(k), t) for k, t in shape.items()):
            raise fail(f"wrong top-level shape in {name}")
        return d

    rs = rd(FI.RULE_SET, {"rules": list, "rule_ids": dict, "predicates": dict, "action_names": list,
                          "circuits": dict, "sentences": list, "dispositions": list})
    fa = rd(FI.FACTS, {"facts": dict})
    qs = rd(FI.QUESTIONS, {"questions": dict})
    rt = rd(FI.table_name(o.domain), {"rules": list, "facts": dict, "counts": dict})
    pp = out / FI.POLICY
    if not pp.is_file():
        raise fail(f"missing file {FI.POLICY}")
    try:
        text = pp.read_bytes().decode("utf-8")
    except (OSError, ValueError) as e:
        raise fail(f"bad {FI.POLICY}: {e}")
    return Compiled(o=o, policy_text=text[:-1] if text.endswith("\n") else text, rule_set=rs, facts=fa,
                    questions=qs, rule_table=rt, drops=[], stubs=[], warnings=[])


def bind_sources(o: "O", action: str, type_name: str) -> list[Bind]:
    """The rows a bare db_field/subtype of type_name can bind to at action: [] none, 1 ok, 2+ ambiguous."""
    from v5.stage2.facts import bind_rows
    return [Bind(v, a, f) for v, a, f in bind_rows(o, action, type_name)]


__all__ = ["Drop", "Stub", "Compiled", "Bind", "REASONS", "Stage2Error",
           "CompiledFormatError", "compile", "check", "write", "load", "bind_sources"]
