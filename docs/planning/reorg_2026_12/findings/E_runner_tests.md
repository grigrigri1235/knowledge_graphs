# E: online runner, soft stop, scripts, tests (area E)

Repo root = /home/azureuser/code_projects/predicate_correctness (PC). Read-only investigation. Line counts from `wc -l`.
Run folders for B1v4/B2v4/B3v4/Hv4 exist under output/eval_v4/ (next_time.md and codebase_structure.md mention only the B2v4/B3v4/Hv4 folders as live on the VM; I did not verify that every step is complete, so treat "no paid step pending" as likely, not confirmed; D2 depends on it).

## 1. Inventory

### 1.1 v4/guard (runner + soft stop)

| file | purpose | lines | live/dead | target |
|---|---|---|---|---|
| v4/guard/run_online_v4.py | online runner for paid steps (tasks, units/shards, arms, gates, pool, sandbox, CLI) | 2750 | live; imported by v4/scoring/v4_b1_summary.py, v4_identity_driver, tests; run as `-m v4.guard.run_online_v4` by v4_dry_all.sh + tests | split, see 2.1 |
| v4/guard/soft_stop_v4.py | spend scan, per-step limits, cap, stop rules, halfway rule, ledgers, orphan spend | 1077 | live; imported by runner, v4/scoring/{v4_report,v4_offline_eval,v4_b1_summary}.py | `guard/soft_stop.py` merged with base/guard/soft_stop.py (JsonlTail, SpendScanner, is_episodes_file, line_cost) |

### 1.2 v4/scripts

| file | purpose | lines | live/dead | target |
|---|---|---|---|---|
| __init__.py | empty | 0 | needed only for `-m v4.scripts.v4_merge_overlays` | drop (scripts/ is not a package) |
| v4_run_tests_parallel.sh | runs each test module in own process, 8 parallel, logs to output/logs | 40 | LIVE (README names it) | `scripts/run_tests_parallel.sh` |
| v4_dry_all.sh | 0-call dry runs of every shard of every step; checks unit totals (4/594/188/594) | 64 | LIVE (pre-run check) but hard-codes unit totals and arm plan | `scripts/dry_all.sh` (totals change when arm dropped) |
| v4_identity_check.sh | rsync sandbox copy, runs v3 vs v4 runner, compares none/direct/tgr_frozen records | 54 | DEAD after v3 deletion (needs run_online_v3) | delete |
| v4_identity_driver.py | python half of identity check (fake client, scripted user, compare) | 326 | DEAD (imports v3 runner; the user said remove identity driver) | delete |
| v4_merge_overlays.py | builds v4/state_tracker/facts_v4_*.json + questions_v4.json from v3 files + output/eval_v4/overlays/*.json | 395 | ONE-OFF, done. Base inputs are v3/state_tracker/facts_v3_*.json + questions_v3.json (deleted). Refs: feedback_v4.py error text, test_v4_no_gold_import asserts it is scanned | delete (or archive). Built files are the source of truth now |
| build_questions_A4.py | one-off writer of output/eval_v4/overlays/questions_A4.json (imports v3 questions, reads questions_v3.json, hard-coded PC path) | 444 | DEAD one-off | delete |
| v4_cases_gen/__init__.py | empty | 0 | | delete |
| v4_cases_gen/gen_a17.py, gen_k1.py, gen_k3.py, gen_k4k6.py, make_v4_A15.py | one-off generators of the made-up case files output/eval_v4/cases/*.jsonl (hard-coded PC output path, or sys.argv out dir) | 46k+20k+14k+16k+27k bytes | DEAD one-offs (cases already written; cases are data read by v4_cases.py / devcheck) | delete, or move under `scripts/archive/`; recommend delete (git history keeps them) |
| v4_cases_gen/check_fewshot_overlap.py | $0 check: made-up cases vs few-shots of the question (leakage) | 4.9k bytes | semi-live (a guard against inflating the dev pass mark; reads questions_v4.json + output/eval_v4/cases) | `scripts/check_fewshot_overlap.py` (keep) |

### 1.3 v3/scripts (all deleted with v3)

| file | purpose | verdict |
|---|---|---|
| README.md, SHA256SUMS | archive note; sha list of copies | delete (pin machinery) |
| b3_interim.sh | one-off watcher of the v3 B3 run (hard-coded pids, run id, miniconda python) | delete |
| run_v3_tests_parallel.sh | v3 test runner | delete (v4 runner already covers v3 tests glob; drop that glob) |
| b3/tools/identity_check.sh | v3 identity check (reads v3 sandbox) | delete |

### 1.4 v3/tests (deleted, but see hazard H1: parts must survive)

| file | purpose | lines | verdict |
|---|---|---|---|
| __init__.py | | 1 | delete |
| test_no_gold_import.py | v3 no-gold scan (STRICT/EXTRA dirs for base/v3/v4), has ALLOWED_TEXT for v4 runner | 442 | delete; v4 copy replaces it (see 3) |
| test_v3_message_view.py | (a) shared test helpers `build()`, `Ctx`, consts MIA/OLIVIA/OLIVIA_EMAIL/ORDER (lines 1-70); (b) real tests: TestNormalize, TestMatching, TestView, TestHelpers, TestScreens of message_view / helpers / screens | 375 | SPLIT: helpers -> tests/fixtures; the five test classes test code that survives (merged v3 message_view/helpers) -> `tests/test_message_view.py` (do NOT lose coverage) |

### 1.5 v4/tests

Run model: each module is run alone by `python -B -m unittest v4.tests.<mod>` (PYTHONHASHSEED=0, PYTHONDONTWRITEBYTECODE=1). Interpreters: `~/venvs/tau-bench/bin/python` for anything touching tau_bench (guard, runner, facts, questions, direct_facts, devcheck, feedback, listing, go_ahead, fix2, code_facts, unclear, question_texts, questions, no_gold, form_check, cases_window); `/home/azureuser/miniconda3/bin/python3` (stdlib only) documented for freeze, interim, metrics, report, recompute. The parallel runner uses the venv python for all (works because venv has stdlib too).

| file | lines | what it tests | verdict | notes |
|---|---|---|---|---|
| __init__.py | 1 | | delete/keep as package marker | tests/ stays a package only if run with `-m unittest tests.test_x` |
| test_v4_cases_window.py | 70 | v4_cases K3 window | SURVIVES; import rewrite (v4.scoring.v4_cases, `OE._QV4()`) | PC_DIR sys.path insert |
| test_v4_code_facts.py | 728 | code-fact helpers (helpers_v4) + A5 overlay facts | REWRITE: imports v3 facts_format/code_helpers/message_view/questions + `v3.tests.test_v3_message_view`; reads `output/eval_v4/overlays/facts_A5_<d>.json` (line 54) | switch to merged facts_<domain>.json (see H5) |
| test_v4_devcheck.py | 727 | v4_offline_eval/dev_check/dev_answers/cases scripts | SURVIVES; rewrite `v3.state_tracker.questions`, `v3.scoring.v3_labels` (line 224, v3 scoring is another area), `OE.paths.OUTPUT_DIR/eval_v3` (217); skipTests when state_tracker/questions_v4.json missing (path moves: 478-658) | the only SHA hit is line 401: a temp cases dir with a SHA256SUMS file that `v4_cases.load_cases` must ignore (harmless; delete if the cases dir loses its SHA256SUMS) |
| test_v4_direct_facts.py | 578 | Direct+facts guard v4 | REWRITE: uses `v3.guard.direct_facts_v3 as DF3` as a 2nd variant (line 122 `(DF if v==4 else DF3)`) and "v4 equals v3" tests (447-457, 508) -> those become obsolete, rest survives | `direct` arm lives on DF3 code: merged into direct_facts, so v3-vs-v4 comparisons go |
| test_v4_feedback.py | 864 | block messages + message checks | REWRITE: `FB3` comparisons at 240-256, 756 (FB3.render source equals, `FB3.build`) obsolete; imports v3 facts_format/questions/feedback_v3 + shared fixtures | |
| test_v4_fix2.py | 199 | K3 reminder facts, K13 window on REAL merged facts+questions | REWRITE imports (v3 F, MV, CH, IC, fixtures); line 194 reads overlays questions_A4.json | |
| test_v4_form_check.py | 106 | form check reads DB/wiki only (static scan of v4_form_check source) | SURVIVES; only the scanned file name changes; its banned-word list contains `from_shieldagent` (line 39) -> new partner folder name | |
| test_v4_freeze.py | 245 | v4/scoring/v4_freeze.py manifests (+ runner `freeze_required_files`) | OBSOLETE, delete | |
| test_v4_go_ahead.py | 643 | go-ahead helpers + A2/A5 overlays + questions_A4 overlay | REWRITE (imports, fixtures, overlays 406/491/602) | |
| test_v4_guard.py | 735 | tracker v4 build/step/record | REWRITE heavily: `TestV3Reused` (683-700, `__code__` identity vs v3, `_rebind`), `TestV3Untouched` (719-731: v3 sha, `check_frozen_v3`, fixtures==v3 files), `test_v3_freeze_still_checked`, `test_v4_freeze_flag`, `test_real_freeze_module_api`, V3_GUARD_SHA256 -> delete; the rest survives. `isinstance(g, V3.TrackerTGRv3)` (153) goes with merge | |
| test_v4_interim.py | 364 | halfway check/stop rules (v4_online_interim) | SURVIVES; rename import | stdlib only |
| test_v4_listing.py | 582 | K2 listing line checks; reads facts_A1 overlay (line 523-527) | REWRITE imports + overlay | |
| test_v4_metrics.py | 933 | online metrics, after-run chain (bash script via subprocess, lines 889-925 run `v4/scoring/...sh`) | SURVIVES; rename imports + script path strings | arm name `tgr_tracker_v3` appears in data only |
| test_v4_no_gold_import.py | 460 | no gold import/path/module-string/runtime scan | REWRITE as THE single no-gold test (see H3) | |
| test_v4_question_texts.py | 463 | question-text overlay A4 vs v3 questions/facts (reads output/eval_v4/overlays/questions_A4.json, v3 questions_v3.json, facts_v3_<d>.json at 30/305) | OBSOLETE in its overlay-vs-v3 comparisons; keep only checks of the final questions_<..>.json texts | decide per class |
| test_v4_questions.py | 401 | questions_v4: format, keys, render, stores, hook | SURVIVES; rewrite imports (v3 F, Q) + fixture path | uses fixtures_v4/questions_v4_fixture.json, A4 overlay at 22/113 (skip if absent) |
| test_v4_recompute.py | 868 | the audit tool (audit_v4_online_recompute) on synthetic run folders | SURVIVES; `from v4.tests import audit_v4_online_recompute` | |
| test_v4_report.py | 576 | diagnosis/report/B1 summary | SURVIVES; rename imports | writes under output/logs/<TAG> |
| test_v4_run_online.py | 2217 | runner + soft_stop; includes subprocess dry/sandbox runs | REWRITE heavily; see 2.4.2 | |
| test_v4_unclear.py | 271 | unclear handling in question helpers | SURVIVES; rewrite v3 imports | |
| test_v4_v3_untouched.py | 401 | sha256 pins of ~dozens of v3 files (95 'v3' strings, 55 freeze) | OBSOLETE, delete | |
| audit_v4_online_recompute.py | 1280 | independent recompute of live-run numbers (stdlib + v3 tool_check); CLI `-m v4.tests.audit_v4_online_recompute` | LIVE TOOL living in tests/; TAU_ENVS hard-coded to `/home/azureuser/venvs/tau-bench/lib/python3.12/...` (line 105); `V3T="tgr_tracker_v3"` (data string for old arms, keep) | move to scoring/ (`recompute_online.py`); import `tool_check` from its merged home |
| fixtures_v4/__init__.py, build_questions_fixture_v4.py, questions_v4_fixture.json, guard/facts_v4_{retail,airline}.json, feedback/facts_patch_v4.json | 272 KB | test fixtures | MOVE to tests/fixtures/ (see 2.4); the builder module is `-m v4.tests.fixtures_v4.build_questions_fixture_v4` -> becomes tests/fixtures/build_questions_fixture.py |

Overall (21 test_*.py modules + 1 audit tool): 9 rename-only (cases_window, devcheck, form_check, interim, metrics, questions, recompute, report, unclear), 9 need real rewrites (code_facts, direct_facts, feedback, fix2, go_ahead, guard, listing, run_online, no_gold), 1 partial (question_texts), 2 deleted (freeze, v3_untouched); plus audit_v4_online_recompute.py to relocate.

## 2. Moves/merges

### 2.1 run_online_v4.py: regions and split

Line map (old lines) -> verdict:

| lines | region | fate |
|---|---|---|
| 1-139 | docstring + imports + sys.path hack (`__package__` trick, 135-137) | rewrite docstring (it is mostly history), drop path hack (#3) |
| 140-267 | constants: steps table STEPS, WANT_UNITS, BASELINES, ARMS, module-name strings (V4_MODULE, DF4_MODULE, QV4_MODULE, FREEZE_MODULE, B1_SUMMARY_MODULE, INTERIM_MODULE, V3_RUNNER_MODULE), FREEZE_REQUIRED_EXTRA, FACTS_V4_DIR, TASKS/B3 sha pins | drop freeze/v3 constants; freeze/v3 module strings (FREEZE_MODULE, V3_RUNNER_MODULE) and their getters are deleted. Scoring and runner-copy imports MUST STAY deferred: B1_SUMMARY_MODULE and INTERIM_MODULE are scoring modules (the runner is in a STRICT no-gold dir: test_runtime_strict forbids loading any scoring module on import), and write_guard/network block are installed 'before any runner import' (cmd_run), and tests plant stand-ins in sys.modules. Only the v4 guard/direct/questions getters could become plain imports |
| 269-296 | RunRefused, sha256_file/text, canonical, utc_stamp | `runner/common.py` (sha256_text still used for policy_sha) |
| 298-518 | tasks files: load_splits, interleave, tau_test_tasks, build_tasks_doc, load_tasks_file (TASKS_FILE_SHA256 pin), b3 variants, select_tasks, b1_tasks | `runner/tasks.py`. The two sha pins here are DATA pins of output/eval_v3/online_tasks.json and b3_tasks.json (open decision D3) |
| 520-750 | units/shards/ids: arm_order, unit_arms, plan_units, shard_units, parse_*, run ids, watcher command/lock, approval_used_elsewhere, other_runs_live, real_start_problems, resolve_paths | `runner/plan.py` (units, shards, ids, paths) + `runner/safety.py` (approval, real_start_problems, other_runs_live, watcher) |
| 752-855 | guard_input_files, extra_input_files, guard_inputs_sha256, facts_v4_files, freeze_required_files, _manifest_real_path, freeze_coverage | DELETE (freeze). Keep `approval_problem` (847) in safety.py |
| 857-1025 | TinyMeter, is_tiny_call_failure, TinyQuestionCallFailed, tracker_part, finish_v4_check, JudgeMeter | `runner/meters.py` |
| 1027-1100 | lazy module getters (v4_module, df4_module, questions_v4_module, freeze_module), v4_switches, `_accepts` (reflection), freeze_check | DELETE freeze_module, freeze_check, `_accepts` (reflection #2 names; arm registry replaces it). The v4/df4/questions getters can become registry imports but tests stub them via sys.modules (H7). `v4_switches` -> arm factory |
| 1102-1200 | conversation_id, unit_where, set/current conversation `where`, ConversationStore, AskLog | `runner/answers.py` (this is the "where" plumbing; candidate to fold into the session `open(...mode=live)` of #2) |
| 1200-1241 | make_answers_hook (QuestionsV4 + RealBackendV4/Fake; uses v3 questions Q3.ANSWERS_PATH, FakeBackend, MemoryStore, JsonlStore) | `runner/answers.py`; the v3 fallbacks (`getattr(QV4,'FakeBackend',Q3.FakeBackend)`) disappear once questions is merged |
| 1243-1285 | build_v4_guard: OnlineTGRv4Guard wrapper around the tracker (sets `where`, meters tiny cost, `new_episode` adds `v4_blocks`) | arm registry factory for `tracker`; the wrapper is the runner's half of #2 (session owns block memory) |
| 1287-1347 | v3_runner_module, make_v3_answers_hook, build_arm (none/direct/direct_facts_v4/tgr_frozen/tgr_tracker_v4/tgr_tracker_v3) | `runner/arms.py` = registry {name: factory}. DELETE v3_runner_module, make_v3_answers_hook, V3_ARM branch, NOT_RUNNABLE_ARMS. `direct` arm calls `v3.guard.direct_facts_v3.direct_guard` -> merged direct module. `tgr_frozen` calls `base.guard.run_online.build_guard` (v2 runner; other area) |
| 1349-1540 | RunFiles, write_line, write_atomic_json, halfway_backup, others_live, write_runner_stop | `runner/run_files.py` |
| 1546-1734 | PoolAborted, GroupPool (thread pool of groups, retries, drops, locks) | `runner/pool.py` (self-contained, 190 lines, easy to move first) |
| 1736-1917 | install_sandbox, urllib3 preload, _NoClient, net recorder, shard lock, step flock, ledger_line | `runner/sandbox.py` (network/write guards) + `runner/locks.py` (shard/step locks + ledger). Uses v3 `questions.block_network` (merge it into a sandbox helper) |
| 1919-2030 | b1_check, b1_summary_module, b1_summary_check, b1_gate (compares the freeze manifest sha: drop that part) | `runner/gates.py` (B1 gate; simplified: no manifest sha equality) |
| 2032-2104 | baseline_info, baseline_check (reads old v3 run folders in output/eval_v3 for the arms not run) | `runner/gates.py`; open decision D4 (drop `tgr_tracker_v3` from BASELINES arms) |
| 2106-2220 | plan_identity, ensure_run_json, superseded_manifest, manifest_changes, resume_amendment, RESUME_AMENDABLE (v4_freeze.json.superseded, guard_inputs_sha256) | keep plan_identity + ensure_run_json (run.json identity). DELETE superseded_manifest, manifest_changes, resume_amendment (all freeze). A resume then = identical plan or refuse |
| 2221-2255 | load_step_tasks, step_tasks_file, check_role_models, main_chat_given, real_approval_flag, tiny_budget | tasks.py / safety.py |
| 2257-2325 | cmd_run: step checks, write_guard, locks | `runner/cli.py` or `runner/run.py` |
| 2326-2667 | _cmd_run_locked (340 lines): frozen.check_manifest (KEEP: eval v2 data), freeze_check (DELETE), B1 gate, task selection, models/env setup, tools_sha256 vs rule set, DF.load_policy check, tau_copy.preload, answers hooks, arm building, run.json, run_unit closure, pool | split into `build_world()` (models, env, tools, wikis), `build_arms()`, `run_unit()` and `run()`; remove freeze/v3 bits (lines 2331, 2406-2413, 2418-2427 v3 hook, 2437-2447 guard inputs + freeze coverage, 2552-2553/2571-2573 v3_meter, run.json keys `v4_freeze`, `v4_manifest_sha256`, `guard_inputs_sha256`) |
| 2668-2750 | main, argparse subcommands (tasks-file, b3-tasks-file, new-id, run, b1-check, baseline-check) | `runner/cli.py` (`python -m <pkg>.runner`) |

Proposed module split (names without version suffix; folder name is a suggestion, deepening #2/#3 decide the final home):
`runner/{__main__.py (CLI), common.py, tasks.py, plan.py, safety.py, meters.py, answers.py, arms.py, run_files.py, pool.py, sandbox.py, locks.py, gates.py, run.py}`. Typical file 100-350 lines instead of one 2750-line file. First low-risk cuts (pure, no deps on the rest): pool.py, sandbox.py/locks.py, run_files.py, meters.py.

Estimated deletions: guard-inputs/freeze (752-855 minus approval_problem ~100 lines), freeze_check (~40), v3 arm path (~75: 1287-1347 + cmd_run bits), resume_amendment machinery (~65), getters/_accepts (~40): about 330 lines of 2750, more once the docstring (270 lines of history) is cut.

soft_stop_v4.py changes: `ALL_ARMS`, `STEP_ARMS`, `B3_FILL_ARMS`, `ARM_*` threshold dicts (lines 138-170) drop `tgr_tracker_v3`; `B3_FILL_TASKS` (15 tasks) are only there to feed v3 arm + none/direct/frozen fill (still valid for 3 arms); `HALFWAY_ARMS = ("tgr_tracker_v4","tgr_frozen")` unaffected; `run_json()` writes `module_sha256` (line 1057, `file_sha256(here)`) -> pin, delete; `RUNNER_CMD_MARK = b"run_online_v4"` (206) must follow the runner module rename (H2). Counts to change: WANT_UNITS B3v4 188 -> 173 (64x2+15x3), Hv4 594 -> 495 (99x5), also WANT in v4_dry_all.sh and in tests (`test_v4_run_online.py` TestP10ArmPlan, TestDryRuns).

### 2.2 Scripts

| old | new |
|---|---|
| v4/scripts/v4_run_tests_parallel.sh | scripts/run_tests_parallel.sh (globs `tests/test_*.py`; drop `v3/tests/test_v3_*.py`) |
| v4/scripts/v4_dry_all.sh | scripts/dry_all.sh (module name + unit totals update) |
| v4/scripts/v4_cases_gen/check_fewshot_overlap.py | scripts/check_fewshot_overlap.py |
| v4/scripts/v4_identity_check.sh, v4_identity_driver.py | delete |
| v4/scripts/v4_merge_overlays.py, build_questions_A4.py, v4_cases_gen/gen_*.py, make_v4_A15.py | delete (or scripts/archive) |
| v3/scripts/* | delete with v3 |

### 2.3 Tests

| old | new |
|---|---|
| v3/tests/test_v3_message_view.py lines 1-70 (build, Ctx, ctx_of, MIA, OLIVIA, OLIVIA_EMAIL, ORDER) | tests/fixtures/conversations.py (or `tests/fixtures/__init__.py`) |
| v3/tests/test_v3_message_view.py TestNormalize/Matching/View/Helpers/Screens | tests/test_message_view.py (against merged module) |
| v3/tests/test_no_gold_import.py, __init__.py | delete |
| v4/tests/test_v4_*.py (kept) | tests/test_<name>.py (drop `v4_` prefix; runner script globs `tests/test_*.py`) |
| v4/tests/test_v4_freeze.py, test_v4_v3_untouched.py | delete |
| v4/tests/audit_v4_online_recompute.py | scoring/ (tool), keep test_v4_recompute -> tests/test_recompute.py |
| v4/tests/fixtures_v4/** | tests/fixtures/ (questions_fixture.json, build_questions_fixture.py, facts_<domain>.json under `fixtures/guard/`, `fixtures/feedback/facts_patch.json`) |

### 2.4 Test details

#### 2.4.1 Shared fixtures to move to tests/fixtures
- `build(domain, steps, pending)` -> (history, state, view), `Ctx` (state, view, args, domain, notes, need_view(), arg(k) raising MissingArgument), `ctx_of`, constants MIA (mia_moore_8366), OLIVIA, OLIVIA_EMAIL (olivia.ito5204@example.com), ORDER (#W5442520). Used by test_v4_code_facts, go_ahead, feedback, listing, fix2 (+ message_view tests). NOTE: `Ctx` is exactly the fact-helper context that deepening #1 replaces; the fixture must implement the new interface (tool(), args(), db(kind,id), initial_db(), view(), ask(qid)), and `build` should construct it. Do the fixture move AFTER (or together with) #1 or tests are rewritten twice.
- questions_v4_fixture.json + its builder (used by test_v4_questions, test_v4_unclear).
- fixtures_v4/guard/facts_v4_{retail,airline}.json: copies of v3 fact files for test_v4_guard (build(facts_path=...)); test_fixtures_are_v3_copies (guard) compares them to F.facts_path(d) -> delete that test. Consider replacing these by the real facts_<domain>.json (then the fixture dir is no longer needed).
- fixtures_v4/feedback/facts_patch_v4.json: test_v4_feedback builds a made-up v4 fact file = v3 file + patch; with real merged files this patch fixture probably becomes obsolete (check in that test).
- Tests also each re-implement small helpers (`docs()`, `line()`, `write_lines()`, `fake_b1_run`, `full_manifest` in test_v4_run_online; `_Inner`); keep local.

#### 2.4.2 test_v4_run_online.py class by class (2217 lines)
Survive: TestArmsAndSteps (arm names, 7 freeze/v3 refs to prune), TestTasks, TestIdsAndPaths (line 284-285 lists paths incl. `v3/guard/tgr_tracker_v3.py`, `from_shieldagent/...`), TestRefusalsBeforeTheRunner, TestWhereAndConversationId, TestSoftStop, TestBackupsByCopy, TestRecords, TestGroupPool, TestGroupPoolShardRace, TestB1Gate (drops manifest-sha part), TestCapWithLiveSteps, TestKilledShardSpend, TestDroppedDev20, TestP9Fixes, TestHalfwayWatcher (bash v4_interim.sh via `WATCHER` path, 1652), TestDryRuns, TestSandboxB1, TestB1GateInASandbox, TestShardLockAndMovedBackup.
Obsolete: TestFreezeCheck (533-633, 31 refs), TestV3Untouched (1236-1246), TestResumeAmendment (645-706; keep only the "same plan resumes / different plan refused" case), manifest bits of TestP10ArmPlan (1565-1650: tgr_tracker_v3 + baseline), `full_manifest`.
Heavily affected by arm drop: TestP10ArmPlan, TestDryRuns (expect 188/594 units), TestSandboxB1.

#### 2.4.3 Test run model (for the new layout)
- `scripts/run_tests_parallel.sh`: `cd PC` (hard-coded `/home/azureuser/code_projects/predicate_correctness`), PY=`${V4_TEST_PY:-$HOME/venvs/tau-bench/bin/python}`, globs relative to PC, converts path to module with `sed 's#/#.#g; s#\.py$##'`, `xargs -P 8`, per-module `python -B -m unittest -v <mod>`, timeout 3000, logs `output/logs/v4_tests_<UTC>_{<module>,summary,totals}.txt`. Moving tests requires only changing the default glob; the module name is derived, so `tests/` must be an importable package from the cwd (tests/__init__.py, root on sys.path).
- No LLM call, no network. Subprocess tests: test_v4_no_gold_import (fresh interpreter importing every module), test_v4_run_online (dry/sandbox runs, `VENV_PY = ~/venvs/tau-bench/bin/python`, `-m v4.guard.run_online_v4`), test_v4_metrics (runs bash scoring script), HalfwayWatcher (bash).

## 3. Hazards

H1. v3_test_message_view mixes fixtures and real tests (see 1.4). Deleting "v3 tests" naively loses message_view/helpers/screens coverage.
H2. Runner module name is used as a process-identity string. `RUNNER_CMD_MARK = b"run_online_v4"` (soft_stop_v4.py:206), `pid_alive` checks /proc/<pid>/cmdline for it, `v4/scoring/v4_interim.sh` `DEF_MARK=run_online_v4` and `V4_INTERIM_CMD_MARK`, `v4_online_interim.py`, and test fake processes (`exec -a run_online_v4_fake`, `fake_runner("run_online_v4 run ...")`, test_v4_run_online 1283-1314, 1700-1772). A rename without updating all breaks live-runner detection silently (orphan-unit spend, other_runs_live, watcher). Also do NOT name the new runner `run_online` (substring clashes with base/guard/run_online.py = v2 runner, `from base.guard import run_online as V2` in build_arm).
H3. Hard-coded module/path strings that renames break:
  - subprocess `-m v4.guard.run_online_v4`: v4_dry_all.sh:37; tests 2170, 2192 (argv lists); runner's own `cmd_run(a, ["-m","v4.guard.run_online_v4"] + argv)` (2746) and watcher_command text; docstring commands.
  - `-m v4.tests.audit_v4_online_recompute`, `-m v4.tests.fixtures_v4.build_questions_fixture_v4`, `-m v4.scripts.v4_merge_overlays`.
  - test_v4_no_gold_import.py: `STRICT_DIRS = ("base/guard","v3/guard","v4/guard","v4/state_tracker")`, `V4_EXTRA_GLOBS` (v4/scoring/v4_*.py|sh, v4/tests/test_v4_*.py, v4/tests/audit_v4_*.py, v4/scripts/v4_*.py|sh), `SELF`, `ALLOWED_SCORING_TEXT=("v3/scoring/v3_","v4/scoring/v4_")`, `SCORING_PARENTS`, regex `_MODULE_STRING` with `(base|v3|v4)\.scoring`, `GOLD_PATTERNS` ("from_shieldagent/gold", "from_shieldagent.gold", ...), `gold_dir = pc/from_shieldagent/gold` in `_RUNTIME`, asserts for specific files (`v3/guard/tgr_tracker_v3.py`, `v4/scripts/v4_merge_overlays.py`, `v4.guard.run_online_v4`, `v4.tests.test_v4_v3_untouched` in modules list, line 453). The partner-folder rename and gold-outside-package decision change these. Also the scan globs match `v4_*` prefixes: after dropping `v4_` from names the globs scan nothing (test_scan_sets_are_not_empty would catch some, but "no gold import" would pass vacuously for renamed files). MUST re-derive scan sets as "every .py under the importable package roots + tests + scripts + scoring".
  - The gold-free rule has a plain-text allowance: "a mention of v3/scoring/v3_.../v4/scoring/v4_... is not a hit". After removing version prefixes this allow-list changes.
  - guard-side constants: `QUESTIONS_FILES` (soft_stop_v4: `output/eval_v4/questions_answers_v4.jsonl`, `output/eval_v4/cases/answers.jsonl`), TASKS_REL / B3_TASKS_REL (`output/eval_v3/online_tasks.json`, `b3_tasks.json`), BASELINES run dirs `output/eval_v3/B2/B2_20261023T155537Z_c842d895`, `output/eval_v3/B3/B3_20261023T190740Z_9bf882c0`, `FACTS_V4_DIR = "v4/state_tracker"`, `facts_v4_<d>.json` (also test_v4_run_online 587-606, fix2 50, feedback 246, guard 48-49), `v4/state_tracker/questions_v4.json` (test_v4_devcheck 478-658, skipTest if absent: a path move makes these SKIP SILENTLY, not fail). Prefer failing over skipping when the file moves.
  - `from_shieldagent/...` strings: runner (`guard_input_files` roots, paths.RULES_DIR/SPLITS_FILE), tests (test_v4_run_online 284-285, audit_v4_online_recompute 103 `SPLITS`, test_v4_form_check 39, no_gold), test_v4_run_online docstring `from_shieldagent/runner/exp_core/model_profiles.json`. Runner imports gold-free partner code via `base.guard.runner_path.setup()` (adds from_shieldagent/runner to sys.path): partner rename must update runner_path.
  - Interpreter paths: `~/venvs/tau-bench/bin/python` (v4_run_tests_parallel.sh default, v4_dry_all.sh:36, test_v4_run_online VENV_PY line 54, 2059, 2172...), miniconda python3 (v4_identity_check.sh, v4_interim.sh DEF_PY, test_v4_run_online 1822 asserts the string `/home/azureuser/miniconda3/bin/python3 -B -m v4.scoring.v4_online_interim`), audit TAU_ENVS site-packages path (line 105). Deepening #3 `python(kind)` should serve these.
  - PC path: shell scripts hard-code `/home/azureuser/code_projects/predicate_correctness`; build_questions_A4.py, make_v4_A15.py, gen_a17.py too. 12+ tests recompute `PC_DIR = dirname(dirname(dirname(abspath(__file__))))` and `sys.path.insert(0, PC_DIR)`: depth changes when tests move from v4/tests/ (3 dirnames) to tests/ (2): wrong depth gives a wrong root silently for tests that only read paths. Affected: audit, cases_window, devcheck, direct_facts, fix2, freeze, interim, guard, question_texts, no_gold, metrics, report, recompute, run_online, v3_untouched (all that define PC_DIR) + test_v4_questions (`dirname(dirname(HERE))`).
H3b. no-gold test vs the renames (the hardest coupling). The v4 no-gold scan separates scoring from allowed code only by FILENAME PREFIX: root `scoring` is in BANNED_IMPORT_ROOTS, the bare text `scoring/` is in GOLD_PATTERNS, and `allowed_scoring_module` / `ALLOWED_SCORING_TEXT` / the runtime `allowed_scoring` accept only `v3.scoring.v3_*` and `v4.scoring.v4_*` (gold loader / p7_results live in the same scoring folders and are caught only because they lack the prefix). Dropping the `v4_` prefix and flattening to a `scoring/` folder removes the discriminator: every legitimate scoring import then looks like a gold import, or the allow-list must be inverted. Also the proposed `runner/` is outside STRICT_DIRS (base/guard, v3/guard, v4/guard, v4/state_tracker): decide whether the runner stays "strict" (no scoring import at load). See D12.
H3c. Suffix-drop collisions: `facts_v3_<d>.json` and `facts_v4_<d>.json` both become `facts_<d>.json` (v3 dir is deleted, but test_v4_guard fixtures `test_fixtures_are_v3_copies`, test_v4_feedback (v3 file + patch), test_v4_question_texts:305 read the v3 files); `run_online_v4`/`soft_stop_v4` -> `run_online`/`soft_stop` collide with base/guard/run_online.py and soft_stop.py (merge needed, plus H2 substring).
H3d. Strings in OTHER areas that name my files: v4/scoring/v4_report.py:99 (path list incl. runner, soft_stop, direct_facts), v4_online_interim.py:77 (LEDGER_DIRNAME comment), v4_interim.sh DEF_PY=/home/azureuser/miniconda3/bin/python3 and DEF_MARK, v4_freeze.py RUNNER_MODULE, v4_online_metrics BASELINES comment, v4_b1_summary lazy `from v4.guard import run_online_v4 as R`, check_fewshot_overlap.py reading questions_v4.json.
H3e. The kept eval v2 DATA manifest check is `from v3.state_tracker import frozen; frozen.check_manifest()` (runner 2328, reads output/eval_v3/manifest_eval_v2_data.sha256): `frozen` lives in the v3 tree being deleted and needs a new home (and the manifest file location output/eval_v3/ stays as data).
H4. Arm / step / run-id strings are persisted data, not code names: `tgr_tracker_v4`, `direct_facts_v4`, `tgr_tracker_v3` (old B2/B3 lines), steps `B1v4/B2v4/B3v4/Hv4`, `RUN_ID_RE`, output dir `output/eval_v4/`, run.json keys (`soft_stop_v4`, `v4_freeze`, `v4_manifest_sha256`, `guard_inputs_sha256`), episode `guard`/`arm` fields. Scoring code (metrics, diagnosis, report, recompute, interim) matches on these strings; renaming them (e.g. arm `tracker`) breaks reading old output/ folders ("old results stay as files"). Dropping `tgr_tracker_v3` from the code is fine, but the readers (v4_online_metrics BASELINES pooling, audit `V3T`) must still understand old lines. Keep these identifiers (or add an alias table in the readers).
H5. Overlay dependency: tests read `output/eval_v4/overlays/{facts_A1,A2,A5,F2}_<d>.json` and `questions_A4.json` as live data: test_v4_code_facts 54, go_ahead 406/491/602, listing 527, fix2 194, questions 113-115, question_texts 192/305. Overlay files are one-off build inputs (output/ stays as files, so tests still PASS, but they now test files nothing consumes). The merged `facts_v4_*.json` should be the source for the same fact entries; verify merged entry == overlay entry (merge replaced some parts, F2 overlay retail only).
H6. Import cycles: runner <-> soft_stop_v4 is one-way (runner imports soft_stop). v4_b1_summary.py imports runner (`b1_check`), runner lazily imports v4_b1_summary: cycle via lazy getters (works only because lazy). After the split put `b1_check` in `gates.py`, which scoring may import, and have the runner/gates use the scoring summary lazily; or move b1_check to scoring. v4_report/v4_offline_eval import soft_stop_v4 (limits/spend): new `guard/soft_stop` must stay import-light (no runner import, no tau_bench, no runner copy).
H7. runner_path/global state: `models.CACHE_ROOT`, `models._base_client = _NoClient()`, `write_guard.install([OUTPUT_DIR])` (process-global monkeypatch), `calls_module` patched by JudgeRouter.install/JudgeMeter.install, `T4.build` monkeypatched by tests (`install_standins`): tests replace `T4.build` and read `T4.SEEN` and `require_freeze` kw. Registry-based arms (#2) must keep a seam for the spy or tests rewrite their driver strings (`_STANDINS`, `_DRY_DRIVER`, `_SANDBOX_DRIVER` are Python source text run via `python -c`, with `from v4.guard import run_online_v4 as R`, `from v3.state_tracker import questions as Q3`: strings, invisible to grep-based import rewriting and to a linter).
H8. Sandbox identity: `block_network` lives in v3.state_tracker.questions (used by cmd_run 2300-ish and install_sandbox) and `Q3.ANSWERS_PATH` banned-path check: keep these when v3 questions merges into v4 questions.
H9. `v4/state_tracker` INPUT_FILES: only tgr_tracker_v4.py (line 117) declares it, feeding guard_inputs_sha256 (freeze). Remove with the freeze; tgr_tracker_v4 also writes `v4_freeze` into its record (602) and takes `require_freeze=`/`freeze_module=` (tests); the runner passes `require_freeze=real` (2426) and the guard wrapper stores it in info (build_v4_guard) -> signature change touches area owner of tgr_tracker.
H10. `soft_stop_v4.run_json()` records `module_sha256` of the file (1057) and runner RESUME_AMENDABLE lists `v4/tests/test_v4_run_online.py`: both are pin-style and go.
H11. Interpreter mix: five test modules are documented to run on miniconda stdlib (no tau_bench); if any rewritten import pulls tau_bench-dependent merged code into them (e.g. via merged state_tracker/paths importing the runner copy) they will fail under miniconda but not under the venv runner script. Not a failure of the parallel runner (always venv).
H12. test_v4_report writes under output/logs/<TAG>, test_v4_run_online creates temp sandboxes (`shutil.rmtree(self.pc/output)` at 1615 on a temp copy: check path before moving PC discovery).

## 4. Open decisions

D1. Runner home. Recommend one package `runner/` (CLI `python -m <pkg>.runner`) rather than one flat file; first cut = pool, locks/sandbox, run_files, meters (pure). Name must not contain the substring `run_online` (H2) and the mark constants updated in soft_stop, v4_interim.sh, tests together.
D2. Keep paid-run gates (B1 gate, approval words, main-chat flag, watcher, halfway backup) as-is minus the manifest sha? Recommend yes now (no behaviour change), plus delete `resume_amendment`; consider dropping them in a later pass since all four paid steps are finished.
D3. The sha pins of the two task files (`TASKS_FILE_SHA256`, `B3_TASKS_FILE_SHA256`, runner lines 158/163 + test_v4_run_online 1242 + `load_tasks_file(want_sha256=...)` + `check_task_file`): data pins, not code pins; the user keeps "only the eval_v2 DATA manifest check". Recommend: keep a task-file check but fold it into the existing data-manifest mechanism (add the two files to the eval_v2 manifest or a sibling data manifest) rather than literal constants in code. Same question for other runner-side checks that behave like pins: `tools_sha256` vs rule-set manifest (cmd_run 2392-2396), policy file == tau wiki (2397-2400), `_check_task_file` fresh-build equality (2670), and the `V3_VERSION`/`B3_BUILD` stamps. Recommend keep these (they validate data/inputs, not code) and say so to the user.
D4. BASELINES / baseline_check (reads old v3 run folders in output/eval_v3 for the arms not run): recommend keep info-only (write `baseline` into run.json), drop the `baseline_check` gate and `baseline-check` subcommand, remove `tgr_tracker_v3` from the arms tuple (counts `lines_per_arm`, `tasks_per_arm` stay for data readers).
D5. Arm/step/run-id identifiers (H4): recommend keep the persisted identifiers as they are (they are data), rename only modules/functions; or ship an alias table in readers. Dropping `_v4` from arm names would be a data-format change.
D6. Overlays and one-off scripts: delete v4_merge_overlays.py, build_questions_A4.py, v4_cases_gen/gen_*.py + make_v4_A15.py (git history keeps them), keep `check_fewshot_overlap.py`. Recommend delete. If kept, they must import merged modules and read facts_v3 inputs that no longer exist (merge_overlays cannot run without the v3 files: dead either way).
D7. Tests that read overlays (H5): switch to the merged facts/questions files, and delete overlay-vs-v3 comparisons in test_v4_question_texts. Recommend yes, then overlay files can sit in output/ untouched.
D8. test_v4_direct_facts v3 variant: since `direct` arm is v3-code, keep a test of the plain Direct guard (DF3.DirectFactsGuard without facts) only if the merged module still has that class; drop the v4==v3 equality tests.
D9. audit_v4_online_recompute.py: move out of tests/ into scoring/ (it is a tool, scanned as tests today). Recommend yes.
D10. Where `tests/` sits: top-level `tests/` with `tests/fixtures/`, package-importable from PC (no per-file PC_DIR/sys.path boilerplate: #3's `setup_imports()`/conftest-like `tests/__init__.py`). Recommend one shared `tests/_env.py` imported first instead of 15 copies of the PC_DIR block.
D11. Time order: do the fixtures move together with deepening #1 (Ctx) to avoid editing 6 test files twice; do no-gold test rewrite last (it validates the final tree).
D12. No-gold discriminator after prefix drop (H3b). Recommend: gold-free rule becomes path-based, not prefix-based. Scoring modules that read gold live in one named folder (or keep a `gold_*`/`p7_*` naming rule), and the test lists the gold-reading modules explicitly (an allow-list of files that MAY import gold), asserting that no other module, including the runner, guards, state tracker, tests and scripts, imports from `scoring` ones in that list or the partner `gold/`. Keep the runner (and all guard code) strict: no scoring import at load, scoring only deferred inside functions. Scan roots: every .py under package, tests, scripts (not a v4_ glob).
