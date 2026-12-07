# Codebase Structure

Last updated: 2026-12-07 (moved to the Azure VM). Older plans and the `docs/archive/` folder were deleted; tracked parts are in git history.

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
└── predicate_correctness/
    ├── README.md                    map of the code folders below and how to run a module
    ├── from_shieldagent/            the partner's code and data, copied, never edited (PROVENANCE.md, SHA256SUMS)
    ├── base/                        older shared code that v3 and v4 import
    │   ├── guard/                   eval v2 guard (tgr_tracker.py), runner wrapper (run_online.py), runner_path,
    │   │                            soft_stop, write_guard, offline
    │   ├── state_tracker/           database replay, state, lookups (lookups_*.json, tool_table.json), paths.py
    │   ├── fork/                    offline replay base (offline_v3.py) that v3's and v4's offline checks use
    │   └── tests/                   check_copies.py (checks the from_shieldagent/ copies)
    ├── v3/                          tracker v3 (v4 imports much of it)
    │   ├── guard/                   *_v3.py: tracker, direct + facts, feedback, runner, soft stop
    │   ├── state_tracker/           facts (facts_v3_*.json), questions, message view, rule table, frozen manifest
    │   ├── scoring/                 v3_*.py offline scorers that v4 imports
    │   ├── scripts/                 old v3 session scripts (archive copies, see its README.md)
    │   └── tests/                   test_v3_message_view.py, test_no_gold_import.py
    ├── v4/                          tracker v4, the current method
    │   ├── guard/                   *_v4.py: tgr_tracker_v4 (the guard), run_online_v4 (the runner), soft_stop_v4,
    │   │                            direct_facts_v4, feedback_v4
    │   ├── state_tracker/           facts_v4_*.json, questions_v4.json/.py, listing, helpers
    │   ├── scoring/                 v4_*.py|sh: metrics, report, diagnosis, freeze, offline eval, dev check
    │   ├── scripts/                 v4_* run helpers, v4_cases_gen/, build_questions_A4.py
    │   └── tests/                   test_v4_*, audit_v4_*, fixtures_v4/
    └── output/
        ├── eval_v4/                 v4 cases, dev check, fix rounds, overlays, freeze (v4_freeze.json)
        ├── logs/v4_*                final metrics and diagnosis of B2', B3', H
        ├── eval/                    saved TGR conversations (episodes, gold) read by the offline dev sets
        └── p*_*, predicate_types.*  state-tracking outputs still read by state_tracker code
```

## Notes
- Every file kept under `predicate_correctness/` is v4, imported by v4, or listed in the v4 freeze
  (`output/eval_v4/v4_freeze.json`, 204 files). The list with reasons was `docs/planning/cleanup_2026_11/keep_code.txt`
  (deleted; in git history).
- The frozen v4 plan docs (`predicate_table.md`, `cases_spec.md`, `preregistration_v4.md`, `reading_guide_v4.md`)
  and code docstrings still cite old paths (`docs/planning/tracker_v3/...`, `docs/archive/...`); those files are
  only in git history now.
- On this machine (the Azure VM, not in git): live run folders (`output/eval_v4/{B2v4,B3v4,Hv4}/`), `output/eval_v3/`,
  `output/eval_v2/`, `output/_llmcache/`, and the tau-bench venv (`~/venvs/tau-bench`). Live and offline runs need them.
  Paid runs call the model through Azure AI Foundry with managed identity; they only work on this VM.
- 2026-11 reorg: the code moved from `guard/`, `state_tracker/` (+ `v3/`, `v4/`), `fork/`, `scoring/`, `scripts/`,
  `tests/` into `base/`, `v3/`, `v4/`. Module names changed too: `guard.run_online_v4` is now `v4.guard.run_online_v4`,
  `state_tracker.v3.questions` is `v3.state_tracker.questions`, `state_tracker.paths` is `base.state_tracker.paths`.
  The code now differs from the files hashed in `output/eval_v4/v4_freeze.json` and
  `output/eval_v3/manifest_eval_v2_data.sha256` (old paths, old bytes): rebuild those manifests before a run that checks them.
- The paper outline compiles only from `docs/reports/paper/` (figure paths are relative); see `next_time.md`.

## Run the tests
From `predicate_correctness/`, with the tau-bench venv: `~/venvs/tau-bench/bin/python -B -m unittest v4.tests.test_v4_<name>`.
Full set: `bash v4/scripts/v4_run_tests_parallel.sh 'v4/tests/test_v4_*.py'` (uses `~/venvs/tau-bench`; set
`V4_TEST_PY` for another Python). It writes logs to `output/logs/` and prints the summary path.
