"""v5 smoke test: stage0 -> stage1 (fake backend, canned drafts) -> stage2 rules -> stage2 facts -> v4 validators.

    python scripts/v5_smoke.py [--domain airline|retail|both] [--out DIR]

Drafts: tests/fixtures/v5_smoke/<domain>/<chunk_id>.json (a chunk without a file gets a "no rule here" draft).
Writes into DIR (default: a new temp folder), never into data/v5. No LLM call, no guard, no network.
Prints per domain: rules, facts, questions, helpers, drops. Exit 1 on any problem or unexpected drop.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

PC = Path(__file__).resolve().parents[1]
if str(PC) not in sys.path:
    sys.path.insert(0, str(PC))

from tracker import env as _env                             # noqa: E402
_env.setup_imports("tau")   # makes tau_bench importable even under a Python that is not the tau-bench venv
from tracker.extract import draft as D                      # noqa: E402
from tracker.extract import ontology as O                   # noqa: E402
from tracker.extract import stage0, stage1, stage2_facts as SF, stage2_rules as SR, tagger as TG   # noqa: E402
from tracker.extract.splitter import split_policy           # noqa: E402
from tracker.facts import fact_file as FF, rule_table as RT                  # noqa: E402

FIXTURES = PC / "tests" / "fixtures" / "v5_smoke"
DOMAINS = ("airline", "retail")


class TagsBackend:
    """Small fake backend for the tagger: returns tests/fixtures/v5_smoke/<domain>/tags.json for key tag_<domain>.
    tags.json is written by reading each tool's name and description (what an LLM answers); no data file of v4."""
    name = "fake_tags"

    def __init__(self, directory: Path):
        self.dir = Path(directory)
        self.keys: list = []

    def complete(self, key: str, messages: dict, schema: dict | None = None) -> str:
        self.keys.append(key)
        return (self.dir / "tags.json").read_text(encoding="utf-8")


def run_domain(domain: str, out_dir: Path) -> dict:
    """Run the pipeline for one domain into out_dir. Returns counts, drops and problems (a list; empty is fine)."""
    out_dir = Path(out_dir)
    problems = []
    canned = FIXTURES / domain
    tb = TagsBackend(canned)
    o0, _log = stage0.build_domain(domain, tagger=TG.make_tagger(tb))
    O.save(o0, str(out_dir / "O0.json"))
    s1 = stage1.run(domain, stage1.FakeBackend(str(canned)), o0=o0, out_dir=out_dir / "stage1", log=lambda *_: None)
    status = s1.get("status")
    if status != "complete":                                 # a paused or aborted run has partial files only
        raise RuntimeError(f"stage1 run is not complete (status {status!r}): refusing to compile it")
    drops = [json.loads(x) for x in (out_dir / "stage1" / "drops.jsonl").read_text().splitlines() if x.strip()]
    # the fake backend answers "no rule here" for a chunk with no file; that is no drop. Everything else is.
    unexpected = [d for d in drops if d.get("kind") != "no_rule_reason"]
    o = O.load(str(out_dir / "stage1" / "O.json"))
    O.save(o, str(out_dir / "O.json"))                       # the guard arm reads <domain folder>/O.json (with the helpers)
    rules = [D.rule_from_dict(r) for r in json.loads((out_dir / "stage1" / "rules.json").read_text())]
    with open(PC / "data" / "policies" / f"{domain}_wiki.txt", encoding="utf-8") as f:
        policy_text = f.read()
    (out_dir / "policy.txt").write_text(policy_text, encoding="utf-8")   # the arm reads <folder>/policy.txt (today)
    _chunks, sentences = split_policy(policy_text)
    rule_set = SR.compile_rules(o, rules, sentences, domain)
    used = {n: [] for n in rule_set["predicates"]}          # name -> the tools whose rules use it
    for r in rule_set["rules"]:
        for n in D.condition_atoms(r["condition"]):
            used[n] = sorted(set(used[n]) | {r["action"]})
    pol = {}                                                  # layer 0 names carry the sentences of the rules using them
    for r in rule_set["rules"]:
        for n in D.condition_atoms(r["condition"]):
            pol[n] = sorted(set(pol.get(n, [])) | set(r["sentences"]))
    # real values from the rule table (no default). A fact with two values here gets its final value after the
    # polarity split in SF.finalize; fill_from_rule_table below sets and checks it.
    info = FF.fact_rules(RT.build_table(rule_set))
    blocking = {n: {"blocking_value": (info.get(n, {}).get("blocking") or [False])[0], "policy": pol[n]} for n in used}
    facts, questions = SF.compile_facts(o, used, blocking, domain=domain)
    rule_set, facts = SF.finalize(rule_set, facts)
    paths = SR.write_rule_files(rule_set, str(out_dir), domain)
    rule_table = json.loads(Path(paths["rule_table"]).read_text())
    problems += SF.fill_from_rule_table(facts, rule_table)
    SF.refresh_questions(facts, questions)                    # R2-5: questions follow the final facts, before the check
    problems += SF.check(facts, questions, domain, o, rule_set, rule_table)
    SF.write_files(facts, questions, str(out_dir))
    return {"domain": domain, "rules": len(rule_set["rules"]), "facts": len(facts["facts"]),
            "questions": len(questions["questions"]),
            "helpers": sum(1 for i in o.items if i.kind == "helper" and i.provenance == "added"),
            "drops": len(unexpected), "drop_list": unexpected, "problems": problems,
            "stage1_drops": s1["drops"], "tagger_calls": tb.keys}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--domain", default="both", choices=("both",) + DOMAINS)
    ap.add_argument("--out", default=None, help="default: a new temp folder")
    a = ap.parse_args(argv)
    base = Path(a.out) if a.out else Path(tempfile.mkdtemp(prefix="v5_smoke_"))
    bad = 0
    for d in (DOMAINS if a.domain == "both" else (a.domain,)):
        od = base / d
        od.mkdir(parents=True, exist_ok=True)
        r = run_domain(d, od)
        print(f"{d}: rules={r['rules']} facts={r['facts']} questions={r['questions']} helpers={r['helpers']} "
              f"drops={r['drops']}")
        for x in r["drop_list"]:
            print("  DROP", json.dumps(x)[:400])
        for p in r["problems"]:
            print("  PROBLEM", p)
        bad += r["drops"] + len(r["problems"])
    print(f"out: {base}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
