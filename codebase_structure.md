# Codebase Structure

Last updated: 2026-12-08 (code reorg on branch `refactor/v4-deepening`). Older plans and the `docs/archive/` folder were deleted; tracked parts are in git history.

```text
code_projects/
├── README.md, next_time.md (project state, start here), codebase_structure.md, environment.yml
├── advisor_asked.md                 Omer's questions (company contact); the reply is in docs/planning/paper/
├── files_given/                     airline_wiki.md, retail_wiki.md (the policy texts)
├── third_party/                     tau2-bench clone (τ² / τ³ harness; not in git)
├── .venv_tau3/                      Python venv for third_party/tau2-bench (not in git)
├── docs/
│   ├── reports/
│   │   ├── tracker_v4_report.md     report of the method and the development runs
│   │   ├── figures/                 make_v4_figures.py and the v4 figures (PNG) of the report
│   │   └── paper/                   outline_method.tex/.pdf (the paper outline), build/, method_figs/
│   │                                (figure PDFs; src/ = figure scripts + check_tex.py, check_numbers.py; data/)
│   ├── paper/                       ShieldAgent_paper.md
│   └── planning/
│       ├── paper/                   brainstorm.md (decisions: §14 open items, §15 log), email_omer_reply.txt,
│       │                            outline_number_check.md (written by check_numbers.py)
│       ├── tracker_v4/              v4 plan, predicate table, pre-registration, reading guide, cases, reading_notes/
│       ├── vm_migration/            plan for moving the repo to the Azure VM (paths, docs)
│       └── rules_determinism/       brainstorm: a steadier rule build (idea for later)
└── predicate_correctness/           the code; map and how to run: predicate_correctness/README.md; terms: GLOSSARY.md
    ├── pyproject.toml               `pip install -e predicate_correctness` makes `tracker` importable
    ├── tracker/                     the one package
    │   ├── env.py                   paths (ROOT, DATA, OUTPUT, VENDOR), data(), out(), setup_imports(), python(), TRACKER_PY
    │   ├── facts/                   fact_eval (registry, CheckContext, evaluate), fact_file, expr, helpers_*, info_classes,
    │   │                            predicate_types, tool_check, rule_table
    │   ├── view/                    message_view, text_forms, listing (the conversation as typed messages)
    │   ├── questions/               questions (tiny questions), answer_backends, answer_stores, call_text
    │   ├── guard/                   tracker (the guard), session + arms (guard session, arm registry), fact_pass,
    │   │                            block_memory, record, block_message, frozen_tgr, direct, data_manifest
    │   ├── state/                   replay and database state (replay, state, tau_copy, load_steps, type_counts)
    │   ├── runner/                  live runner: cli, run, plan, tasks, gates, safety, answers, pool, locks, sandbox,
    │   │                            meters, run_files, soft_stop, judge_router, write_guard; run_online_v4 = entry shim
    │   └── scoring/
    │       ├── online/              metrics, interim, diagnosis, report, b1_summary (score the live runs)
    │       ├── offline/             offline_eval, dev_check, message_check, cases, labels, walk, decision_audit
    │       └── analysis/            one-off checks: form_check, dev_answers, audit_online_recompute
    ├── data/                        inputs, in git except partner_runs/
    │   ├── rules/ rule_tables/      the 98 rules per domain; the rule table that feeds block messages
    │   ├── facts/ questions/        fact files (code facts) and the 12 tiny questions
    │   ├── lookups/ tool_table.json predicate_types.json   lookup tables and tool/fact type tables
    │   ├── policies/ splits.json tasks/   policy texts, task splits, the online task lists
    │   ├── manifests/               eval_v2_data.sha256 (the one data manifest)
    │   └── partner_runs/            partner's saved runs (120 MB; not in git; backup in ~/backups/)
    ├── vendor/tgr/                  the partner's TGR code, copied, never edited (an import root; PROVENANCE.md, LICENSE)
    ├── tests/                       test_*.py, tests/fixtures/
    ├── scripts/                     proof_gates.sh, run_tests_parallel.sh, dry_all.sh, after_run.sh, v4_interim.sh
    └── output/                      results of the runs; folder names unchanged (not all in git)
        ├── eval_v2/ eval_v3/        old runs and results (on disk only)
        ├── eval_v4/                 v4 cases, dev check, fix rounds, live runs B1v4/B2v4/B3v4/Hv4 (runs on disk only)
        ├── logs/                    stdout of every command; final v4 metrics and diagnosis of B2', B3', H are in git
        ├── online/ _llmcache/       earlier online runs; the LLM answer cache (on disk only)
        ├── refactor_baseline/       proof-gate baseline for the reorg (see proof_gates.sh)
        └── p*_*, steps_*, predicate_types.*   state-tracking outputs, still read by some code
```

## Notes
- Code names have no `_v3`/`_v4` suffix. Strings stored in data keep the old names: arm ids (`tgr_tracker_v4`,
  `direct`, `tgr_frozen`, `none`), step names (`B2v4`...), row keys (`v3`, `fz`, `v2`), `output/eval_v*` folders,
  the process mark `run_online_v4`, and the `v4_interim.sh` file name.
- Reorg of 2026-12 (branch `refactor/v4-deepening`): `base/`, `v3/`, `v4/`, `from_shieldagent/` became `tracker/`,
  `data/`, `vendor/tgr/`. No code hashes or freeze files any more (`v4_freeze.json` is gone); only the eval_v2 data
  manifest stays. Plan and findings: `docs/planning/reorg_2026_12/` (`progress.md` first).
- Old docs and code comments still cite old paths (`v4/guard/...`, `base/...`, `from_shieldagent/...`). The frozen plan
  docs in `docs/planning/tracker_v4/` and `docs/planning/vm_migration/` and the result report are history: paths as
  of 2026-10. Map old to new: `docs/planning/reorg_2026_12/findings/H_move_map.md` and `I_rename_map.md`.
- On this machine (the Azure VM, not in git): live run folders (`output/eval_v4/{B2v4,B3v4,Hv4}/`), `output/eval_v3/`,
  `output/eval_v2/`, `output/_llmcache/`, `data/partner_runs/`, and the tau-bench venv (`~/venvs/tau-bench`).
  Live and offline runs need them. Paid runs call the model through Azure AI Foundry with managed identity; they only
  work on this VM.
- The paper outline compiles only from `docs/reports/paper/` (figure paths are relative); see `next_time.md`.

## Run the tests
```bash
~/venvs/tau-bench/bin/pip install -e predicate_correctness --no-deps        # once
cd predicate_correctness && ~/venvs/tau-bench/bin/python -B -m unittest tests.test_guard
bash scripts/run_tests_parallel.sh                  # all tests/test_*.py, 8 at a time; prints the summary path
bash scripts/proof_gates.sh light                   # tests + offline row hashes against the baseline (~4 min)
```
`TRACKER_PY` sets another Python for the scripts. Details: `predicate_correctness/README.md`.
