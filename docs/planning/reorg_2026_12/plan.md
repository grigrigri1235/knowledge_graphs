# Reorg plan: one `tracker` package (Dec 2026)

Status: **draft, waiting for approval**. Branch: `refactor/v4-deepening`. No push.

## Goal
Turn `predicate_correctness/` (base + v3 + v4 + from_shieldagent, ~54k lines of code) into one clear package,
`tracker/`, with data, partner code, tests and scripts in their own folders. Behaviour stays the same:
the same decisions, block messages and metrics.

Three deepenings are built in along the way:
- **#1 CheckContext**: one small interface for fact helpers (`tool() args() db(kind,id) initial_db() view() ask(qid)`).
  It replaces ~100 reach-ins to private functions. Registration becomes explicit (`register_all()`), not a side
  effect of importing a module.
- **#2 Guard session**: `open(domain, answers, mode=live|offline|capture)` gives `new_conversation()`, `check()` and
  `last_message_inputs`. The session owns the block memory. One arm registry `{name: factory}` is used by both the
  runner and the offline eval. It replaces 5 builders, the `_accepts` reflection and the private `tgr._step` calls.
- **#3 env**: one module, `tracker/env.py` (`ROOT`, `data()`, `out()`, `setup_imports()`, `python(kind)`). It replaces
  the path recompute in 34 files, the sys.path hacks in 62 files and the hard-coded interpreters.

The detailed findings, with per-file inventories, moves and hazards, are in `findings/` (A-F). Every phase agent
reads `findings/BRIEF.md` plus the findings files for its own area.

## Decisions (from the grilling)
| # | Decision |
|---|---|
| Q1 | Do #1, #2, #3, plus folding v3 into v4. #4 (runner split) is included as a module split only. #6 is skipped. |
| Q2/Q7/Q13 | Delete v3. Merge the code v4 uses into the module that uses it. No `legacy/` folder. |
| Q3/Q11 | Remove **all** code-hash, freeze and pin checks: v3 pins, `check_frozen_v3`, the v4 freeze gate, `v4_freeze.json`, the identity driver, partner `SHA256SUMS`, `check_copies` and the runner_path sha check. Keep only the **data** manifest for eval_v2 (rebuilt, data groups only), plus the data checks (task-file sha, rules tools_sha256). |
| Q8/Q17 | Dissolve `base/`. Layout and package name `tracker` as in the tree below. |
| Q10/Q18 | `from_shieldagent/` becomes `vendor/tgr/` (the partner's TGR code, unchanged, kept as an import root). Rules and splits go to `data/`. `runs/` goes to `data/partner_runs/`. The partner `code/` copy is deleted. |
| Q19 | Delete the partner's tau_bench copy and load from the τ-bench installed in the venv. |
| Q20 | Delete partner `gold/` and `scoring/` (their git keeps them). The no-gold tests guard the external gold repo through an env var. |
| Q21 | Delete dead code aggressively: dead base, v3 scoring p6/p7/online, Stage-B/fork rebuild tools, the v2 guard mode, lookups, predicate_types, the Part 2-10 CLIs, the overlay merge, `build_questions_A4`, the identity scripts and the old one-off generators. |
| Q12/Q22 | Drop the `tgr_tracker_v3` and `direct_facts` arms. Keep `direct`, `tgr_frozen`, `tgr_tracker_v4` and `none`. |
| Q14/Q23 | Code names lose `_v3`/`_v4`. **Strings stored in data stay as they are**: arm ids, step names (`B2v4`), row keys (`v3`, `v3sj`, `fz`, `v2`) and the `output/eval_v*` folders. |
| Q24 | Old runs (with the v3 arm) stay readable. Recomputed B2/B3/H metrics must equal today's. |
| Q25 | Keep the K6/K7 question helper exactly as the code does it today (v3 `ask_first_yes`, no re-ask), under a new name. |
| Q26 | Keep the paid-run safety gates: approval words, budget, B1 gate, baseline check, locks, network sandbox. |
| Q27 | Interpreters come from env (`TRACKER_PY`, default `~/venvs/tau-bench/bin/python`). |
| Q28 | Each phase passes every proof gate before it is committed. |
| Q29 | Sub-agents, one per phase. Parallel where there is no overlap, in git worktrees. Opus for merges, Sonnet for mechanical moves. I review each phase. |
| Q30 | Docs, `GLOSSARY.md` and the paper check scripts are updated in the last phase. |

## Target tree
```
predicate_correctness/            folder (not importable); ROOT
├── pyproject.toml                pip install -e . into ~/venvs/tau-bench
├── tracker/
│   ├── env.py                    #3
│   ├── facts/                    fact_eval (registry, CheckContext #1, evaluate), fact_file (load/validate), expr
│   │                             (fact-expression language from lookup_format), helpers_db/_misc/_go_ahead,
│   │                             info_classes, tool_check
│   ├── view/                     message_view, text_forms (public versions of ~40 private helpers), listing
│   ├── questions/                questions, answer_backends, answer_stores, call_text
│   ├── guard/                    tracker (TrackerTGR shell + v3 + v4 merged), fact_pass, block_memory, record,
│   │                             session + arms (#2), block_message (feedback), frozen_tgr, direct, data_manifest
│   ├── state/                    replay (state.py + RecordingState), taubench (from the venv package)
│   ├── runner/                   cli, run, plan, tasks, gates, safety, answers, pool, locks, sandbox, meters,
│   │                             run_files, soft_stop, spend, judge_router, write_guard
│   └── scoring/
│       ├── online/               metrics, records, interim, diagnosis, report, b1_summary
│       ├── offline/              offline_eval (+ dev_ledger, dev_stores), dev_check, labels, walk,
│       │                         decision_audit, cases, message_lines, saved (dataset readers)
│       └── analysis/             one-offs (form_check, dev_answers, audit recompute tool)
├── data/                         rules/<domain>/, rule_tables/, facts/, questions/, tool_table.json, policies/,
│                                 splits.json, tasks/, manifests/, partner_runs/
├── vendor/tgr/                   partner TGR code, unchanged, an import root
├── tests/   tests/fixtures/
├── scripts/                      run_tests_parallel.sh, dry_all.sh, after_run.sh, interim.sh
└── output/                       unchanged
```
The exact file-level moves are in findings A-F. Where the findings disagree, this tree wins.

## Proof gates (run after every phase)
- **G1 rows:** the offline dev check with backends `standin`, `saved`, `count`, `fake --policy yes` and
  `fake --policy unclear`. Each `rows_sha256` equals the baseline. `saved` catches key and prompt changes, which
  show up as store misses. Exceptions swallowed in `fix_check`/`_decide` can change rows quietly, which is why
  several backends are run.
- **G1b message check:** the message-check output equals the baseline. It covers the block-memory and capture paths.
- **G2 metrics:** B2v4/B3v4/Hv4/B1v4 online metrics and the report recomputed into a scratch dir. The JSON diff
  against the baseline is empty.
- **G3 tests:** the whole suite passes. Tests deleted on purpose are listed in the commit message, and no test may
  start skipping because of a moved data file (fail on any new skip).
- **G4 dry runs:** `dry_all.sh` plans are equal to the baseline, except the unit counts where the v3 arm was dropped
  (B3 188→173, H 594→495).
- **G5 no-gold:** the no-gold test scans the new folders (explicit allow-list), not filename prefixes.
- If any gate fails, stop and report. Nothing is committed.

## Phases
Arrows show what must finish first. Phases in the same row run in parallel.

Every step below is one agent (~100k tokens) and one commit, and the gates run after each step. Small steps make
a G1 mismatch cheap to bisect.

| Step | What | Who | Needs |
|---|---|---|---|
| **P0.1 Check baseline** | Make the branch. Confirm the venv (exists: `~/venvs/tau-bench`). Run the suite, G1 (×2), G2 (×2) and G4 (×2). **If anything is red or unstable: stop and report before P1.** The last green run was Oct 24, before the VM move. | Sonnet | - |
| **P0.2 Record baseline** | Write `scripts/proof_gates.sh` (G1-G5). Store snapshots in `output/refactor_baseline/`. Back up `from_shieldagent/runs/` (120 MB, gitignored, untracked, no other copy) **outside the repo**. Map which code writes each row key (`v3`, `v3sj`, `fz`, `v2`). Check whether old B-runs hold `direct_facts_v4` records. | Sonnet | P0.1 |
| **P1.1 Strip freeze** | Remove the freeze, pin and identity machinery and its tests. | Sonnet | P0.2 |
| **P1.2 Strip arms** | Remove the **builders** of `tgr_tracker_v3` and `direct_facts`. The **readers** (metrics, report, `BASELINE_ARMS`, `baseline_check`, audit recompute) still know the arm ids, so old runs give the same numbers (G2). Code that writes a row key G1 needs is kept. | Opus | P1.1 |
| **P2 Dead code** | Delete the dead files from findings B, D, E and F (Q21), plus the partner `code/`, `gold/`, `scoring/`, `SHA256SUMS` and the unread `output/eval/` links. All delete targets were checked as git-tracked, except `runs/` (backed up in P0.2). | Sonnet | P1.2 |
| **P3.1 Skeleton + env** | `tracker/`, `env.py`, `pyproject.toml`, `data/`, `vendor/`, `tests/`, `scripts/`. No moves yet. `env` covers the paths the current code uses. | Sonnet | P2 |
| **P3.2 Partner + data** | `git mv` the partner code to `vendor/tgr/`, move rules, splits and runs to `data/`, and the data files out of the code folders. Rebuild the eval_v2 data manifest. | Opus | P3.1 |
| **P3.3 Move base** | `git mv` the live base files to their targets. Only imports change. | Sonnet | P3.2 |
| **P3.4 Move v3** | Same for v3. | Sonnet | P3.3 |
| **P3.5 Move v4 + tests** | Same for v4. Tests go to `tests/`, with fixtures in `tests/fixtures/`. Every path and sys.path use goes through `env`. | Opus | P3.4 |
| **P4a.1 Facts merge** | Merge the v3 facts and expression code into `facts/`. Explicit `register_all()`. | Opus | P3.5 |
| **P4a.2 View + questions** | Merge message_view, text_forms (public helpers), listing and questions. Keep the K6/K7 behaviour. Drop ChainStore's v3 fallback (after a key check). | Opus | P4a.1 |
| **P4a.3 CheckContext #1** | Helpers use only the context. Fixtures are rebuilt on it. | Opus | P4a.2 |
| **P4b.1 Tracker merge** | One tracker class: no subclass, no `_rebind`. | Opus | P4a.3 |
| **P4b.2 frozen_tgr + direct** | One module for frozen TGR (online + offline). `direct` is moved off feedback_v3. | Opus | P4b.1 |
| **P4b.3 Session + arms #2** | `open()` / `check()` and the arm registry. Block memory follows **today's behaviour per mode** (empty per call on the `O.run_guard` path, per conversation in the offline eval). | Opus | P4b.2 |
| **P4c Scoring** ∥ **P4d Runner** | 4c: fold the live v3 scoring into `scoring/offline`, use the session, add `records.py`. 4d: runner module split (see note), soft_stop merge, arm registry, process-name mark. Both run in worktrees that get symlinks to the untracked inputs (`output/`, `data/partner_runs/`). **Every gate runs again after merging both.** | Opus ×2 | P4b.3 |
| **P5.1 Helper names** | Drop the `_v4` from helper names. Five names collide, and the names appear in `TEXT_HELPER_RE`, the feedback name lists **and the fact JSON expressions**, so all of these change together. | Opus | P4c+P4d |
| **P5.2 Other names + τ-bench** | Drop the remaining `_v3`/`_v4` code names. Load `state/taubench` from the venv and delete the copy. Interpreters from env. | Sonnet | P5.1 |
| **P6 Docs** | README, `codebase_structure.md`, `next_time.md`, `GLOSSARY.md`, the paper `check_numbers.py` and figure scripts, `.gitignore`. | Sonnet | P5.2 |

Each agent gets: this plan, BRIEF, the findings files for its area, and the gate script.

**Note on the runner split (#4):** your Q1 answer ("1,2,3,5") left #4 out. It came back only through the Q17 tree
(`runner/` modules). P4d splits the file into modules and moves code without redesigning it. If you'd rather not,
P4d only moves the file to `runner/run.py`, wired to the arm registry.

## Main hazards (and the guard against each)
1. Quiet changes to rows from swallowed exceptions → G1 with 3 backends.
2. Dropping the v3 arm can change "complete group" metrics → G2. Readers take the arm set from each run's data.
3. Names stored as strings (process mark `run_online_v4`, `INTERIM_MODULE`, driver source strings,
   `V4_MODULE`) → grep for module-name strings in every phase. The process mark changes together in soft_stop,
   interim.sh and the test fakes.
4. Import-time registration and import order (message_view ↔ info_classes cycle; `ask_first_yes_v4` lookup)
   → `register_all()` in P4a.
5. The no-gold test scans by filename prefix and would pass vacuously after renames → explicit allow-list (G5).
6. Partner code must stay an import root, and it builds an Azure client when `utility/utils.py` is imported
   → `env.setup_imports("tgr")`, imported lazily.
7. `DOMAINS` order sets the row order → don't dedupe the tuples blindly.
8. `RecordingState` is imported lazily from replay → move it with `facts_format`.
9. Tests that `skipTest` when a data file is missing → G3 fails on any new skip.

## Out of scope
Porting to new benchmarks (the seams take `domain` as a parameter, but no new domain is added). Deep redesign of the
gates. Changing `output/` names.

## Speed-ups (applied after P1.1, on request)
These override the step table above where they differ.
1. P3.3+P3.4+P3.5 → one step **P3.3 Move base+v3+v4+tests**. P5.1+P5.2 → one step **P5 Names + τ-bench**.
2. P2 runs in a worktree in parallel with the end of P1.2. The gates run once after both are merged.
3. P6 (docs) runs in parallel with P5.
4. P4a.1 ∥ P4a.2 in worktrees, then P4a.3 after both.
5. P4b.1 ∥ P4b.2 in worktrees, then P4b.3 after both.
6. Light gate: while working, run only the affected test modules. Run the whole suite once before the commit. G1
   standin and saved run at the same time (`--workers 2` each).
7. Agents read `progress.md` (a short "what changed so far") instead of the whole plan and findings.
8. No double runs.
Kept: a gate before every commit, Opus for the merges, and the full gate at the end of each phase. After every
parallel pair is merged, the gates run again on the merged tree.
