"""v5 stand-in driver: one command a stand-in agent (a person or a subagent) loops on.

    python scripts/v5_standin.py --domain D --dir DIR [--policy PATH] [--env-root PATH --package NAME]

Stage 0 (tagger, key tag_<D>) -> Stage 1 (one request per chunk) -> Stage 2 compile, all through FileBackend:
a request is written as <key>.request.json, the stand-in writes <key>.answer.json next to it, then reruns.
Exit 3 and one line `PENDING <absolute request file>` while an answer is missing. Exit 4 for a stale answer.
When every answer exists: compile into DIR/compiled/, run the v4 validators, write DIR/summary.json, exit 0
(exit 1 when a validator reports a problem). Reruns replay the saved answers. No LLM call, no network.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PC = Path(__file__).resolve().parents[1]
if str(PC) not in sys.path:
    sys.path.insert(0, str(PC))

from tracker import env as _env                             # noqa: E402
_env.setup_imports("tau")
from tracker.extract import draft as D                      # noqa: E402
from tracker.extract import ontology as O                   # noqa: E402
from tracker.extract import stage0, stage1, stage2_facts as SF, stage2_rules as SR, tagger as TG   # noqa: E402
from tracker.extract.backends import AnswerPending, FileBackend, StaleAnswer   # noqa: E402
from tracker.extract.splitter import split_policy           # noqa: E402
from tracker.facts import fact_file as FF, rule_table as RT                  # noqa: E402

EXIT_PENDING, EXIT_STALE = 3, 4


def compile_stage2(o: O.Ontology, s1_dir: Path, policy_text: str, domain: str, out: Path) -> tuple:
    """Same calls and order as scripts/v5_smoke.py run_domain. Returns (rule_set, facts, questions, problems)."""
    out.mkdir(parents=True, exist_ok=True)
    O.save(o, str(out / "O.json"))                           # the guard arm reads <folder>/O.json (with the helpers)
    rules = [D.rule_from_dict(r) for r in json.loads((s1_dir / "rules.json").read_text())]
    (out / "policy.txt").write_text(policy_text, encoding="utf-8")
    _chunks, sentences = split_policy(policy_text)
    rule_set = SR.compile_rules(o, rules, sentences, domain)
    used = {n: [] for n in rule_set["predicates"]}
    pol: dict = {}
    for r in rule_set["rules"]:
        for n in D.condition_atoms(r["condition"]):
            used[n] = sorted(set(used[n]) | {r["action"]})
            pol[n] = sorted(set(pol.get(n, [])) | set(r["sentences"]))
    info = FF.fact_rules(RT.build_table(rule_set))
    blocking = {n: {"blocking_value": (info.get(n, {}).get("blocking") or [False])[0], "policy": pol[n]} for n in used}
    facts, questions = SF.compile_facts(o, used, blocking, domain=domain)
    rule_set, facts = SF.finalize(rule_set, facts)
    paths = SR.write_rule_files(rule_set, str(out), domain)
    rule_table = json.loads(Path(paths["rule_table"]).read_text())
    problems = list(SF.fill_from_rule_table(facts, rule_table))
    SF.refresh_questions(facts, questions)
    problems += SF.check(facts, questions, domain, o, rule_set, rule_table)
    SF.write_files(facts, questions, str(out))
    return rule_set, facts, questions, problems


def run(domain: str, base: Path, policy_path: str | None = None, env_root: str | None = None,
        package: str = stage0.ENV_PACKAGE, log=print) -> tuple:
    """Returns (exit code, summary or None). Prints the PENDING line itself."""
    base = Path(base).resolve()
    base.mkdir(parents=True, exist_ok=True)
    try:
        tb = FileBackend(base / "tagger", TG.SCHEMA)
        o0, _log = stage0.build_domain(domain, env_root, package, tagger=TG.make_tagger(tb))
    except AnswerPending as e:
        print(f"PENDING {Path(e.request_path).resolve()}")
        return EXIT_PENDING, None
    O.save(o0, str(base / "O0.json"))
    pol_file = Path(policy_path) if policy_path else stage1.POLICY_DIR / f"{domain}_wiki.txt"
    policy_text = pol_file.read_text(encoding="utf-8")
    s1_dir = base / "stage1"
    s1 = stage1.run(domain, FileBackend(s1_dir, stage1.draft_schema()), policy_text=policy_text, o0=o0,
                    out_dir=s1_dir, log=lambda *_: None)
    status = s1.get("status", "")
    if status.startswith("pending at "):
        print(f"PENDING {(s1_dir / (status[len('pending at '):] + '.request.json')).resolve()}")
        return EXIT_PENDING, None
    if status not in ("complete", "incomplete"):
        raise RuntimeError(f"stage1 run ended with status {status!r}")
    o = O.load(str(s1_dir / "O.json"))
    rule_set, facts, questions, problems = compile_stage2(o, s1_dir, policy_text, domain, base / "compiled")
    unknown = sorted(t.name for t in o.tools if t.writes and t.kind != "respond" and not t.effect)
    summary = {"domain": domain, "status": status, "rules": len(rule_set["rules"]), "facts": len(facts["facts"]),
               "questions": len(questions["questions"]),
               "helpers": sum(1 for i in o.items if i.kind == "helper" and i.provenance == "added"),
               "drops": s1["drops"], "unexpected_drops": sum(v for k, v in s1["drops"].items() if k != "no_rule_reason"),
               "dropped_rules": s1.get("dropped_rules", []),
               "stubs": s1.get("stubbed_items", []), "warnings": s1["warnings"],
               "lost_sentences": s1.get("lost_sentences", []), "unknown_effect_tools": unknown,
               "problems": problems, "compiled_dir": str(base / "compiled")}
    (base / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return (1 if problems else 0), summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--domain", required=True)
    ap.add_argument("--dir", required=True, help="working folder: tagger/, stage1/, compiled/, summary.json")
    ap.add_argument("--policy", default=None, help="default: the domain's policy text input (as stage1's CLI)")
    ap.add_argument("--env-root", default=None, help="folder holding <domain>/data and <domain>/tools (default: the env package)")
    ap.add_argument("--package", default=stage0.ENV_PACKAGE)
    a = ap.parse_args(argv)
    try:
        code, s = run(a.domain, Path(a.dir), a.policy, a.env_root, a.package)
    except StaleAnswer as e:
        print(f"STALE {e}", file=sys.stderr)
        return EXIT_STALE
    if s is not None:
        print(f"{a.domain}: rules={s['rules']} facts={s['facts']} questions={s['questions']} helpers={s['helpers']} "
              f"drops={s['drops']} stubs={len(s['stubs'])} warnings={s['warnings']} "
              f"lost_sentences={len(s['lost_sentences'])} unknown_effect_tools={s['unknown_effect_tools']}")
        for x in s["dropped_rules"]:
            print("  DROPPED RULE", json.dumps(x)[:300])
        for p in s["problems"]:
            print("  PROBLEM", p)
        print(f"compiled: {s['compiled_dir']}")
    return code


if __name__ == "__main__":
    sys.exit(main())
