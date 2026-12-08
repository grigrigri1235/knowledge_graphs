# Next time: start here

Handoff written 2026-12-08.

## The project in 5 lines
- **Goal:** a cheap policy guard for tool-using LLM agents (customer service: cancel, refund, change a flight).
  It checks each write the agent tries against the written policy, before the write runs.
- **Baseline:** TGR, the partner's guard, called "Rules + Judge" in the paper. It has 98 rules over 66 facts, and
  one big LLM judge sets every fact at every check. The partner's code is in `predicate_correctness/vendor/tgr/`.
- **Our method** ("tracker v4" in the code; `[METHOD]` in the paper, name still open): the same rules and facts,
  but each fact comes from its cheapest source. 40 facts are set by code (call arguments, DB replay, tool log,
  message structure). 26 facts use code plus one tiny yes/no LLM question on 1-2 messages (12 questions).
- **Dev results** (τ-bench airline + retail): the guard costs 6-10% of Rules + Judge, and task success is not worse.
  Full report: `docs/reports/tracker_v4_report.md`.
- **Paper:** outline in `docs/reports/paper/outline_method.tex`. Plan and decision log in
  `docs/planning/paper/brainstorm.md` (§14 open items, §15 decision log: the newest row wins).

## Where we are
1. **Codebase restructuring: done.** It's on branch `refactor/v4-deepening`, not pushed and not merged into `main`.
   - `base/`, `v3/`, `v4/` and `from_shieldagent/` became one package, `predicate_correctness/tracker/`, plus
     `data/`, `vendor/tgr/`, `tests/` and `scripts/`.
   - Every proof check passes: offline rows, metrics, message check and dry runs all equal the old code.
     694 tests pass. No v3 code is left; `v3`/`v4` stay only in names of stored data (arm ids such as
     `tgr_tracker_v4`, steps such as `B2v4`, row keys, `output/eval_v*`, the process mark `run_online_v4`).
   - Minor: 4 class names still carry v4 (`V4SpendScanner`, `build_v4_guard`, `OnlineTGRv4Guard`, `_V4Hook`).
     Rename them only if they aren't written into run records.
2. **Next big task: literature review of deterministic guards.** See the next section.

## Next focus: literature review (for a future agent)
Study the **deterministic guards** (rule- or code-based tool-call guards, not LLM judges). For each one answer:
- What does it check, and how (formal rules, temporal logic, code, a policy compiler)? Where do its rules come from?
- Its strengths: what can we take into our method?
- Its weaknesses: where does it fail, and why (vague policy text, facts that need conversation meaning, rule-writing effort)?
- What does it fail at that our method handles (facts from the conversation via tiny questions, cheap per check)?
- Its reported results: benchmarks, success, violations caught or missed, cost, latency. Are they comparable to ours?
- Can we run it as an arm in our paper (code available, domains, licence)?

Start from the paper's arm list: PolicyGuard, LeanGuard, ToolGuard, FORGE, plus ShieldAgent
(`docs/paper/ShieldAgent_paper.md`). Then search for more. Write the result as a markdown review in
`docs/planning/lit_review/` with one comparison table plus one section per guard. Only cite sources you actually read.

## Open
- **Reorg branch:** decide whether to merge `refactor/v4-deepening` into `main` and push it.
- **Before any paid run:** rerun B1v4 first (2 conversations). The runner refuses the old B1v4 run, because it holds
  arms that were dropped. Then read `docs/planning/reorg_2026_12/findings/J_behaviour_changes.md`: 15 runner and gate
  changes from the reorg.
- **Paper:** the company contact (who approves models and money) hasn't approved the plan yet. The reply email
  hasn't been sent: `docs/planning/paper/`.

## Suggested skills (call with the Skill tool)
- Finishing the restructuring: `codebase-design` (module, seam, depth vocabulary), `grilling` (settle the open
  decisions with the user before editing).
- Literature review: `deep-research` (many sources, one synthesized report), `research` (focused questions against
  primary sources, saved as markdown in the repo).
- Before any commit of code: `code-review`.

## How to work with the code
- Install once: `~/venvs/tau-bench/bin/python -m pip install -e predicate_correctness --no-deps`.
- Run modules: `python -B -m tracker.<area>.<module>` (interpreter from `TRACKER_PY`, default `~/venvs/tau-bench`).
- Proof checks: `predicate_correctness/scripts/proof_gates.sh light` (about 4 min: tests + 2 offline backends) or
  `full` (about 12 min: all checks). Baseline: `predicate_correctness/output/refactor_baseline/` (not in git).
- Maps: `codebase_structure.md`, `predicate_correctness/README.md`, `predicate_correctness/GLOSSARY.md`.
- Reorg history: `docs/planning/reorg_2026_12/progress.md` (what each step changed), `plan.md`, `findings/`.
- Not in git, only on this VM: `predicate_correctness/output/` run folders, `predicate_correctness/data/partner_runs/`
  (backup: `/home/azureuser/backups/from_shieldagent_runs_2026-12-07/`), and the venv. Paid runs go through Azure
  AI Foundry with managed identity, so they only work on this VM.

## Paper outline build
```bash
cd docs/reports/paper
pdflatex -interaction=nonstopmode -output-directory=build outline_method.tex   # twice
cp build/outline_method.pdf .
cd ../../.. && python docs/reports/paper/method_figs/src/check_tex.py && python docs/reports/paper/method_figs/src/check_numbers.py
```
Expected: 9 pages, `no errors`, `rows=237 mismatches=0`.

## Working rules (user)
- Plan (.md + .html) and approval before any edit or run.
- No paid call without explicit approval.
- Short, simple language.
- Commits: allowed on the reorg branch (approved for it). No push.
