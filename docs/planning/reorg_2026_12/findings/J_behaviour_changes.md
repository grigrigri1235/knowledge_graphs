# J. Paid-run behaviour changes in the reorg (old -> new, why)

Scope: the online runner (`tracker/runner/*`, shim `run_online_v4.py`), its gates, the soft stop and the B1 summary.
Sources: progress.md and `git log -p main..HEAD` on runner / gates / soft_stop / b1_summary. Stored strings
(arm ids, step names, process mark `run_online_v4`, `scripts/v4_interim.sh`, run.json keys) did not change.

## Arms and units
| # | old | new | why |
|---|---|---|---|
| 1 | runner builds 6 arms (`none direct tgr_frozen tgr_tracker_v3 direct_facts_v4 tgr_tracker_v4`) | 4 arms; `tgr_tracker_v3`, `direct_facts_v4` have no builder. `run.py` build_arm: `unknown arm 'x'` (ValueError); `--arms` naming them refused (RunRefused) | Q12/Q22 (P1.2) |
| 2 | planned units B1v4 4, B2v4 594, B3v4 188, Hv4 594 | 2, 297, 109, 396 | the two arms dropped (P1.2) |
| 3 | `UNITS_PER_GROUP` 2; halfway at 298 (B2v4) / 64 (B3v4) conversations | 1; halfway at **149 / 32** (`HALFWAY_GROUPS` x the 1 live arm) | same number of groups, half the conversations |
| 4 | halfway / complete-group arms: a fixed constant (old arm set) | `soft_stop.plan_group_arms(units)` from the run's own unit plan (P4d); scoring reads `metrics.run_arms/group_arms` from run.json (P4c) | a new run could never reach a "complete group" with the old constant |
| 5 | tiny-question budget halved when the v3 tracker arm ran (two backends, each half) | full shard budget to the one v4 backend | the v3 backend is gone (P1.2) |

## Gates
| # | old | new | why |
|---|---|---|---|
| 6 | B1 gate: a passing B1v4 with the **same v4 freeze-manifest sha256** | no manifest compare; still b1_check AND b1_summary section 13, real step needs a real B1v4, no STOP file | freeze removed (Q3/Q11, P1.1) |
| 7 | b1_check wants 4 conversations (2 tasks x 2 arms) | `B1_CONVERSATIONS` 2; lines of any arm outside `STEP_ARMS["B1v4"]` fail "arms" (dropped-arm folders are read on purpose) | P1.2 |
| 8 | b1_summary expects 2 live arms | arms from the run's run.json (`live_arms`), default `(tgr_tracker_v4,)` | P1.2 / P4c |
| 9 | real run needs the v4 freeze check + freeze manifest; run.json `v4_manifest_sha256`, soft stop `module_sha256` / `v2_soft_stop_sha256` | gone. Kept: approval words, main-chat flag, budget/cap, B1 gate, v3 baseline check, locks, network sandbox, write guard, task-file sha, tools_sha256, eval_v2 data manifest | Q3/Q11, Q26 |
| 10 | partner SHA256SUMS / runner_path cross-copy sha checked at import | gone; partner code is `vendor/tgr` (unchanged) | Q3 |

## Resume and run.json
| # | old | new | why |
|---|---|---|---|
| 11 | resume with a changed plan or guard input: allowed via `resume_amendment` (written to `resume_amendments.jsonl`) | resume needs an **identical** `ident`; any diff -> `RunRefused (plan differs)` | amendments only existed for the freeze manifest (P1.1) |
| 12 | `ident.arms` lists 6 arms; `tasks_file` `output/eval_v3/online_tasks.json` | 4 arms; `data/tasks/online_tasks.json` (sha unchanged) | P1.2, P3.2. Together with #11: a run started before the reorg cannot be resumed by the new runner |
| 13 | run.json `halfway_backup.module` `v4.scoring.v4_online_interim`; B1 summary module `v4.scoring.v4_b1_summary` | `tracker.scoring.online.interim`, `tracker.scoring.online.b1_summary` | P3.3/P5 module moves (labels only) |
| 14 | `.sh` scripts ran miniconda / a hard-coded repo path | `${TRACKER_PY:-~/venvs/tau-bench/bin/python}`; PC= from the script's own location | Q27 |
| 15 | τ-bench tools/data from the partner copy | from the venv's tau_bench package (byte-identical subset) | Q19 (P5) |

## B1 verdict on the old run (P7)
`output/eval_v4/B1v4/B1v4_20261024T101513Z_733d6495` (live `direct_facts_v4` + `tgr_tracker_v4`, 4 conversations):
- b1_summary: **PASS** (scores the run on its own 2 arms).
- runner b1_check: **FAIL** (`arms`, `conversations`: wants 2 conversations of `tgr_tracker_v4` only).
- What gates B2: the runner's `gates.b1_gate` (before any B2v4/B3v4/Hv4 run) needs **both**, so the old run does
  **not** open the gate. A new B1v4 run (2 conversations) is needed before a paid B2v4.
- On a NEW-arm-set B1 run both agree (PASS): `tests/test_run_arms.py::RunnerAndScoringAgree` checks this, the old-run
  case (summary PASS, b1_check FAIL, gate closed), and that `soft_stop.plan_group_arms` equals `metrics.group_arms`
  for B1v4/B2v4/B3v4/Hv4 plans built as `run.py` builds them.
