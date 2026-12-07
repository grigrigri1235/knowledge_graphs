"""Fact files: load and validate them (the evaluator is tracker/facts/fact_eval.py).

    from tracker.facts import fact_file as FF
    doc = FF.load_facts("airline", path)                    # path None: data/facts/facts_v3_<domain>.json
    problems = FF.validate(doc, "airline")                  # [] when the file is fine (register the helpers first:
                                                            # fact_eval.register_all())
The schema is described in tracker/facts/fact_eval.py's module text.

CLI (run from predicate_correctness/; main() first checks the eval v2 data manifest):
    python -B -m tracker.facts.fact_file --check retail airline
    python -B -m tracker.facts.fact_file --check airline --file <path> [--partial]
Standard library only. No LLM call, no network. Never imports gold code or any scoring module.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys
from typing import Any, Dict, Iterable, List, Optional, Sequence

from tracker import env as tenv
from tracker.facts import expr as L
from tracker.facts.fact_eval import (COMBINE_WORDS, ITEM, SOURCES, _IDENT, CombineError,
                                     helper_use_problems, parse_combine, combine_ids, registered_names,
                                     validate_expr, UnknownName)

SCHEMA_VERSION = 1
WHO = ("agent", "ask", "user_only", "none")
READING_QS = ("Q4", "Q6", "Q7")
TOP_FIELDS = ("_about", "domain", "schema_version", "facts")
TOP_OPTIONAL = ("part",)                                # the airline file comes in two parts; accepted and ignored
FACT_FIELDS = ("sources", "parts", "combine", "start", "update", "who", "evidence", "policy", "rules",
               "blocking_value", "missing", "reading", "fixed", "reason", "v2")
FACT_OPTIONAL = ("for_each",)                           # schema addition (see the module text)
PART_FIELDS = ("source", "plain", "expr", "question", "about")
PART_OPTIONAL = ("if_nonexistent", "who")               # schema additions (see the module text)
READING_FIELDS = ("q", "default", "other")
FOR_EACH_FIELDS = ("arg", "if_empty")
TEXT_FIELDS = ("update", "evidence", "missing", "reason", "v2")
FACTS_DIR = tenv.data("facts")
RULE_TABLE_DIR = os.path.join(os.path.dirname(tenv.data("rules")), "rule_tables")   # data/rule_tables/
_K_ID = re.compile(r"^K[1-9][0-9]*$")
_S_ID = re.compile(r"^S[1-9][0-9]*$")
_ARG_PATH = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*$")


def facts_path(domain: str) -> str:
    return os.path.join(FACTS_DIR, f"facts_v3_{domain}.json")


def rule_table_path(domain: str) -> str:
    return os.path.join(RULE_TABLE_DIR, f"rule_table_{domain}.json")


def _load_json(path: str) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_facts(domain: str, path: Optional[str] = None) -> dict:
    return _load_json(path or facts_path(domain))


def _rule_key(rid: Any) -> tuple:
    s = str(rid)
    return (0, int(s), "") if s.isdigit() else (1, 0, s)


def fact_rules(rule_table: dict) -> Dict[str, dict]:
    """fact -> {"rules": rule ids (sorted), "blocking": the blocking values over those rules (sorted)}."""
    out: Dict[str, dict] = {}
    for r in rule_table["rules"]:
        for f in r["facts"]:
            e = out.setdefault(f, {"rules": [], "blocking": set()})
            e["rules"].append(str(r["id"]))
            e["blocking"].update(r["blocking_values"][f])
    return {f: {"rules": sorted(e["rules"], key=_rule_key), "blocking": sorted(e["blocking"])}
            for f, e in out.items()}


def _text(x: Any) -> bool:
    return isinstance(x, str) and bool(x.strip())


def validate_part(fact: str, pid: str, part: Any, fact_sources: Sequence[str],
                  kinds: Optional[Iterable[str]] = None, values: Iterable[str] = ()) -> List[str]:
    """Problems with one part (empty list: fine). values: extra value names the expression may read (ITEM in a
    for_each fact)."""
    pre = f"{fact}: part {pid!r}"
    if not isinstance(part, dict):
        return [f"{pre}: not an object"]
    p = [f"{pre}: missing field {f!r}" for f in PART_FIELDS if f not in part]
    p += [f"{pre}: unknown field {f!r}" for f in part if f not in PART_FIELDS + PART_OPTIONAL]
    src = part.get("source")
    if "source" in part:
        if src not in SOURCES:
            p.append(f"{pre}: source must be one of {SOURCES}, not {src!r}")
        elif isinstance(fact_sources, list) and src not in fact_sources:
            p.append(f"{pre}: source {src!r} is not in the fact's sources {fact_sources}")
    if "plain" in part and not _text(part["plain"]):
        p.append(f"{pre}: plain must be a non-empty text")
    expr = part.get("expr")
    if "expr" in part and expr is not None:
        if not _text(expr):
            p.append(f"{pre}: expr must be null or a non-empty text")
        else:
            try:
                info = validate_expr(expr, kinds, values)
            except UnknownName as e:
                hint = " (item: only in a fact with for_each)" if e.name == ITEM else ""
                p.append(f"{pre}: expr: unknown name {e.name!r} (not in the lookup format and not registered){hint}")
            except L.LookupFormatError as e:
                p.append(f"{pre}: expr: {e}")
            else:
                if src in SOURCES:
                    p += [f"{pre}: expr: {x}" for x in helper_use_problems(src, info["helpers"])]
    q = part.get("question")
    if "question" in part:
        if q is not None and not (isinstance(q, str) and _K_ID.match(q)):
            p.append(f"{pre}: question must be null or a question id K<n>, not {q!r}")
        if src == "question" and q is None:
            p.append(f"{pre}: a question part must name its question (K<n>)")
        if src != "question" and q is not None:
            p.append(f"{pre}: only a question part names a question (source is {src!r})")
    if "about" in part and part["about"] is not None and not _text(part["about"]):
        p.append(f"{pre}: about must be null or a non-empty text")
    if "if_nonexistent" in part and part["if_nonexistent"] is not None and not isinstance(part["if_nonexistent"], bool):
        p.append(f"{pre}: if_nonexistent must be null, true or false")
    if "who" in part and part["who"] is not None and part["who"] not in WHO:
        p.append(f"{pre}: who must be null or one of {WHO}, not {part['who']!r}")
    return p


def _reads_item(part: Any, kinds: Optional[Iterable[str]]) -> bool:
    """A part whose expression reads ITEM. A part with expr null counts (its expression is not written yet)."""
    if not isinstance(part, dict) or part.get("expr") is None:
        return True
    try:
        return ITEM in validate_expr(part["expr"], kinds, (ITEM,))["values"]
    except L.LookupFormatError:
        return True                                      # reported by validate_part


def validate_entry(fact: str, e: Any, sentences: Iterable[str], rule_info: Optional[dict],
                   kinds: Optional[Iterable[str]] = None) -> List[str]:
    """Problems with one fact entry (empty list: fine). rule_info: fact_rules(rule table)[fact] (None: the fact is in
    no rule)."""
    if not isinstance(e, dict):
        return [f"{fact}: the entry is not an object"]
    p: List[str] = []

    def bad(msg: str) -> None:
        p.append(f"{fact}: {msg}")

    for f in FACT_FIELDS:
        if f not in e:
            bad(f"missing field {f!r}")
    for f in e:
        if f not in FACT_FIELDS + FACT_OPTIONAL:
            bad(f"unknown field {f!r}")
    fe = e.get("for_each")
    values = (ITEM,) if fe else ()
    if fe is not None:
        if not isinstance(fe, dict):
            bad('for_each must be null or {"arg": "<argument path>", "if_empty": true | false}')
        else:
            for f in FOR_EACH_FIELDS:
                if f not in fe:
                    bad(f"for_each: missing field {f!r}")
            for f in fe:
                if f not in FOR_EACH_FIELDS:
                    bad(f"for_each: unknown field {f!r}")
            if "arg" in fe and not (isinstance(fe["arg"], str) and _ARG_PATH.match(fe["arg"])):
                bad(f"for_each: arg must be an argument path (names joined by '.'), not {fe['arg']!r}")
            if "if_empty" in fe and not isinstance(fe["if_empty"], bool):
                bad("for_each: if_empty must be true or false")
    sources = e.get("sources")
    if "sources" in e:
        if not isinstance(sources, list) or not sources:
            bad("sources must be a non-empty list")
            sources = None
        else:
            for s in sources:
                if s not in SOURCES:
                    bad(f"sources: {s!r} is not one of {SOURCES}")
            if len(set(map(str, sources))) != len(sources):
                bad("sources: a source is listed twice")
    parts = e.get("parts")
    if "parts" in e:
        if not isinstance(parts, dict) or not parts:
            bad("parts must be a non-empty object")
            parts = None
        else:
            for pid, part in parts.items():
                if not _IDENT.match(pid) or pid.upper() in COMBINE_WORDS:
                    bad(f"part id {pid!r}: must be a plain name (letters, digits, '_'), not AND / OR / NOT")
                p += validate_part(fact, pid, part, sources if isinstance(sources, list) else None, kinds, values)
            if fe and not any(_reads_item(part, kinds) for part in parts.values()):
                bad("for_each is set, but no part expression reads item")
            used = {part.get("source") for part in parts.values() if isinstance(part, dict)}
            for s in sources or []:
                if s in SOURCES and s not in used:
                    bad(f"source {s!r} is in sources, but no part has it")
    if "combine" in e:
        try:
            ids = combine_ids(parse_combine(e["combine"]))
        except CombineError as x:
            bad(f"combine: {x}")
        else:
            if isinstance(parts, dict):
                for i in ids:
                    if i not in parts:
                        bad(f"combine uses {i!r}, which is not a declared part")
                for i in parts:
                    if i not in ids:
                        bad(f"part {i!r} is declared but combine does not use it")
    if "start" in e and e["start"] is not False:
        bad(f"start must be false, not {e['start']!r}")
    for f in TEXT_FIELDS:
        if f in e and not _text(e[f]):
            bad(f"{f} must be a non-empty text")
    if "who" in e and e["who"] not in WHO:
        bad(f"who must be one of {WHO}, not {e['who']!r}")
    sent = set(sentences)
    if "policy" in e:
        pol = e["policy"]
        if not isinstance(pol, list) or not pol:
            bad("policy must be a non-empty list of sentence ids (S<n>)")
        else:
            for s in pol:
                if not (isinstance(s, str) and _S_ID.match(s)):
                    bad(f"policy: {s!r} is not a sentence id S<n>")
                elif s not in sent:
                    bad(f"policy: {s} is not a sentence of the rule set")
            if len(set(map(str, pol))) != len(pol):
                bad("policy: a sentence id is listed twice")
    want_rules = (rule_info or {}).get("rules", [])
    if rule_info is None:
        bad("the fact is in no rule of the rule table")
    if "rules" in e:
        rl = e["rules"]
        if not isinstance(rl, list) or not all(isinstance(r, str) for r in rl):
            bad("rules must be a list of rule ids (texts)")
        else:
            if len(set(rl)) != len(rl):
                bad("rules: a rule id is listed twice")
            miss = sorted(set(want_rules) - set(rl), key=_rule_key)
            extra = sorted(set(rl) - set(want_rules), key=_rule_key)
            if miss:
                bad(f"rules: missing {miss} (rule table: {want_rules})")
            if extra:
                bad(f"rules: not in the rule table for this fact: {extra} (rule table: {want_rules})")
    if "blocking_value" in e:
        bv = e["blocking_value"]
        if not isinstance(bv, bool):
            bad("blocking_value must be true or false")
        elif rule_info is not None:
            table = rule_info["blocking"]
            if len(table) != 1:
                bad(f"the rule table gives blocking values {table} for this fact, not one value")
            elif bv != table[0]:
                bad(f"blocking_value is {str(bv).lower()}, the rule table says {str(table[0]).lower()}")
    if "reading" in e and e["reading"] is not None:
        r = e["reading"]
        if not isinstance(r, dict):
            bad("reading must be null or {q, default, other}")
        else:
            for f in READING_FIELDS:
                if f not in r:
                    bad(f"reading: missing field {f!r}")
            for f in r:
                if f not in READING_FIELDS:
                    bad(f"reading: unknown field {f!r}")
            if "q" in r and r["q"] not in READING_QS:
                bad(f"reading: q must be one of {READING_QS}, not {r['q']!r}")
            for f in ("default", "other"):
                if f in r and not _text(r[f]):
                    bad(f"reading: {f} must be a non-empty text")
    if "fixed" in e:
        fx = e["fixed"]
        if not isinstance(fx, list) or not all(_text(x) for x in fx):
            bad("fixed must be a list of non-empty texts")
    return p


def validate(doc: Any, domain: str, *, rule_set: Optional[dict] = None, rule_table: Optional[dict] = None,
             kinds: Optional[Iterable[str]] = None, partial: bool = False) -> List[str]:
    """Problems with a fact file (empty list: fine). Defaults: the frozen rule set of the domain, its rule table
    (output/eval_v3/rule_table_<domain>.json) and the domain's kinds (tool_table.json). partial=True: a part of a split
    file, so not every fact must be there (an unknown fact is still a problem)."""
    if not isinstance(doc, dict):
        return ["the file is not a JSON object"]
    rule_set = _load_json(tenv.rule_set_path(domain)) if rule_set is None else rule_set
    rule_table = _load_json(rule_table_path(domain)) if rule_table is None else rule_table
    kinds = L.domain_kinds(domain) if kinds is None else list(kinds)
    p: List[str] = []
    for f in TOP_FIELDS:
        if f not in doc:
            p.append(f"missing top field {f!r}")
    for f in doc:
        if f not in TOP_FIELDS + TOP_OPTIONAL:
            p.append(f"unknown top field {f!r}")
    if "_about" in doc and not _text(doc["_about"]):
        p.append("_about must be a non-empty text")
    if "domain" in doc and doc["domain"] != domain:
        p.append(f"domain is {doc['domain']!r}, expected {domain!r}")
    if "schema_version" in doc and (type(doc["schema_version"]) is not int or doc["schema_version"] != SCHEMA_VERSION):
        p.append(f"schema_version must be {SCHEMA_VERSION}, not {doc['schema_version']!r}")
    facts = doc.get("facts")
    if "facts" in doc and not isinstance(facts, dict):
        p.append("facts must be an object")
        facts = None
    facts = facts or {}
    names = list(rule_set["predicates"])
    info = fact_rules(rule_table)
    sentences = [s["id"] for s in rule_set.get("sentences", [])]
    if not partial:
        p += [f"missing fact {n!r} (in the rule set)" for n in names if n not in facts]
    p += [f"unknown fact {n!r} (not in the rule set)" for n in facts if n not in names]
    for n, e in facts.items():
        if n in names:
            p += validate_entry(n, e, sentences, info.get(n), kinds)
    return p


def summary(doc: dict) -> dict:
    """Counts for a report: facts, parts per source, expressions written / still null, question ids, helpers used."""
    facts = doc.get("facts") or {}
    by_source: collections.Counter = collections.Counter()
    written: collections.Counter = collections.Counter()
    questions: collections.Counter = collections.Counter()
    part_who = 0
    for e in facts.values():
        for part in ((e or {}).get("parts") or {}).values():
            if not isinstance(part, dict):
                continue
            s = part.get("source")
            by_source[s] += 1
            part_who += part.get("who") is not None
            if part.get("expr") is not None:
                written[s] += 1
            if part.get("question"):
                questions[part["question"]] += 1
    return {"facts": len(facts), "parts": sum(by_source.values()), "parts_by_source": dict(by_source),
            "expr_written_by_source": dict(written), "expr_written": sum(written.values()),
            "questions": dict(sorted(questions.items(), key=lambda kv: int(kv[0][1:]) if kv[0][1:].isdigit() else 0)),
            "parts_with_own_who": part_who,
            "for_each_facts": sorted(n for n, e in facts.items() if isinstance(e, dict) and e.get("for_each")),
            "registered_helpers": sorted(registered_names())}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -B -m tracker.facts.fact_file",
                                 description="Check the v3 fact files (v3/state_tracker/facts_v3_<domain>.json).")
    ap.add_argument("--check", nargs="+", required=True, choices=tenv.DOMAINS, metavar="DOMAIN")
    ap.add_argument("--file", help="check this file instead of the domain's fact file (one domain only)")
    ap.add_argument("--partial", action="store_true", help="not every fact must be there (a part of a split file)")
    a = ap.parse_args(argv)
    from tracker.guard.data_manifest import check_manifest
    check_manifest()
    if a.file and len(a.check) != 1:
        ap.error("--file needs exactly one domain")
    n_problems = 0
    for d in a.check:
        path = a.file or facts_path(d)
        if not os.path.isfile(path):
            print(f"{d}: no fact file: {path}")
            n_problems += 1
            continue
        try:
            doc = _load_json(path)
        except ValueError as e:
            print(f"{d}: {path} is not JSON: {e}")
            n_problems += 1
            continue
        problems = validate(doc, d, partial=a.partial)
        s = summary(doc) if isinstance(doc, dict) else {}
        print(f"{d}: {os.path.relpath(path, tenv.ROOT)}: {len(problems)} problems; "
              + json.dumps(s, sort_keys=True))
        for x in problems:
            print("  PROBLEM:", x)
        n_problems += len(problems)
    return 1 if n_problems else 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main())
