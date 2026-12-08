# Progress: what changed so far (read this instead of the whole plan)

Branch `refactor/v4-deepening`. Gate script: `predicate_correctness/scripts/proof_gates.sh light|full [GATES]`
(config block at top: module names, test globs, drop lists, G4 unit counts). Baseline: `output/refactor_baseline/`.

- **P0** baseline green and deterministic. Row normalizer drops `asks[].cached` and freeze fields. Backup of
  `from_shieldagent/runs/` at `/home/azureuser/backups/from_shieldagent_runs_2026-12-07/`.
  Row keys: all written in `v4/scoring/v4_offline_eval.py:841-855`. Keep the string `"v2"` in row key `src`
  (from `SAVED_TO_GUARD`, `base/fork/offline_v3.py:90`) even when the v2 guard mode is deleted.
- **P1.1** freeze/pin/identity machinery removed (528e458). Still left: `base/guard/tgr_tracker.py` check_frozen and
  `base/fork/points_tgr.py` pins (hashed by the eval_v2 METHOD_FILES manifest; P3.2 rebuilds it); "Code sha256"
  table in v4_report; README mentions. `resume_amendment` gone.
- **P1.2** (ddeb38a) arm builders for tgr_tracker_v3/direct_facts_v4 gone (`direct_facts_v4.py` deleted);
  `DROPPED_ARMS` constant in runner; readers unchanged. New dry-run units: B1v4 2, B2v4 297, B3v4 109, Hv4 396.
  **OPEN, owned by P4c:** readers (online_interim, metrics complete-group logic, soft_stop halfway, b1_summary) hard-code
  the old arm sets, so NEW runs would never reach "complete group". Fix: readers take the arm set from each run's
  own run.json / plan. Old runs must still give identical numbers (G2).
- **P2** (running, worktree) delete dead code.
- **P3.1** skeleton + env. `tracker/` (facts view questions guard state runner scoring/{online,offline,analysis}), `data/ vendor/ tests/fixtures/` (.gitkeep), `pyproject.toml`; `pip install -e predicate_correctness --no-deps` into ~/venvs/tau-bench done.
  `tracker/env.py` (stdlib, str paths): ROOT DATA OUTPUT VENDOR, `TGR_ROOT` (one line to change in P3.2), `data()`, `out(step,..)` (steps: eval_v2/v3/v4 logs online _llmcache ...), `setup_imports("tgr"|"tau")` idempotent (tgr: runner at sys.path[0], ROOT appended, as runner_path.setup), `python(kind)` ($TRACKER_PY), `child_env()`, `tau_bench_dir()`.
  No module rewired yet. `tests/test_env.py` (15 tests) added to G3 globs (`tests/test_*.py`; G3 base counts now 680 tests/21 modules; gate light PASS). `tracker.egg-info/` gitignored.
- **P3.2** partner + data moves. `from_shieldagent/` gone: `runner/` -> `vendor/tgr/` (unchanged; `env.TGR_ROOT`),
  LICENSE + trimmed PROVENANCE.md -> `vendor/tgr/`, `tau_bench/` -> `vendor/tau_bench_copy/` (P5 removes it),
  `rules/` -> `data/rules/`, `policies/` -> `data/policies/`, `splits/splits.json` -> `data/splits.json`,
  `runs/` -> `data/partner_runs/` (plain mv, gitignored). Data out of code/output folders (basenames kept):
  `data/facts/facts_v4_*.json`, `data/questions/questions_v4.json`, `data/lookups/lookups_*.json`,
  `data/tool_table.json`, `data/predicate_types.json`, `data/rule_tables/rule_table_*.json`,
  `data/tasks/{online,b3}_tasks.json` (last two groups were untracked in output/eval_v3; now in git).
  `base/state_tracker/paths.py` and `base/guard/runner_path.py` are thin shims over `tracker.env`; other readers use
  `env.data(...)`. `TASKS_REL`/`B3_TASKS_REL` now `data/tasks/...` (labels in new run.json). Kept on purpose: the
  `"from_shieldagent/splits/splits.json"` label inside the tasks doc (its sha is pinned).
  Manifest: `tracker/guard/data_manifest.py` (moved from v3 frozen.py; `v3/state_tracker/frozen.py` re-exports it),
  `data/manifests/eval_v2_data.sha256` = old 807 lines remapped, 16 METHOD_FILES lines dropped -> 791 (eval_v2 736,
  p10 16, partner_runs 32, rules 6, splits 1); new self-pin 8be03802. Old `output/eval_v3/manifest_eval_v2_data.sha256`
  left as-is (output data). No legacy `resolve()` added: no live reader opens stored `from_shieldagent/...` strings.
  No-gold test scans `data/facts data/questions tracker` too; forbids `vendor/gold`, `vendor/tgr/gold`, `data/gold`.
  **Deferred:** `base/guard/tgr_tracker.py` check_frozen (lookups + predicate_types sha; now the only content check
  for them) and `points_tgr` call; v3 `FROZEN_SHA256` keys repointed, not removed; v3 facts/questions stay in
  v3/state_tracker (v3 deletion); `v3/state_tracker/rule_table.py` still writes to output/eval_v3 (generator).
- **P3.3** move base+v3+v4+tests, done by script (`git mv` plus import rewrite; basenames kept). Map: `findings/H_move_map.md`.
  `tracker/facts` gets lookup_format, predicate_types, facts_format_v3, code_helpers, info_classes, tool_check, rule_table, helpers_v4 and helpers_go_ahead_v4.
  `view` gets message_view and listing_v4. `questions` gets questions and questions_v4.
  `guard` gets tgr_tracker(_v3/_v4), feedback_v3/_v4, direct_facts_v3, offline_v3, points_tgr and schema.
  `state` gets state, replay, tau_copy, load_steps and type_counts. `runner` gets run_online(_v4), soft_stop(_v4) and write_guard.
  `scoring/online` gets metrics, interim, diagnosis, report and b1_summary.
  `scoring/offline` gets v4 offline_eval, dev_check, cases and message_check, the v3_* scoring modules, and rebuild_check/rebuild_tasks.
  `scoring/analysis` gets form_check, dev_answers and audit_v4_online_recompute. Tests go flat into `tests/`, fixtures into `tests/fixtures/`, `.sh` into `scripts/`.
  v3 facts/questions JSON go to `data/facts`, `data/questions`.
  Deleted: `paths.py`, `runner_path.py`, `v3/state_tracker/frozen.py` (users import `tracker.guard.data_manifest`) and the dead `run_online_v3.py` / `soft_stop_v3.py`.
  `env.py` gained DOMAINS, RUNS, RUN_DOMAINS, rule_set_path, episodes_path and steps_path, copied verbatim from paths.py.
  Files that have a local `env` variable import `from tracker import env as tenv`: run_online, run_online_v4, soft_stop_v4, facts_format_v3, test_v4_run_online.
  No `if __package__` / sys.path blocks are left. Package imports need the editable install, or cwd=ROOT.
  `.sh` use `${TRACKER_PY:-~/venvs/tau-bench/bin/python}`; v4_interim and after_run no longer use miniconda.
  No-gold tests scan explicit folders. Strict: tracker minus scoring, data/facts, data/questions. Extra: tracker/scoring, tests, scripts. Floors: >33 / >39 files.
  Gate: TEST_GLOBS=`tests/test_*.py`. New `PATH_REMAP` rewrites old source-file paths in the BASELINE before the G1b md and G2 compares; the only output diffs were report `written_by` path labels.
  Process mark `run_online_v4` unchanged.
- **P4a.1+P4a.2** (merged eb39412, light gate green). facts: `fact_eval` (F: registry, `register_all()`, compile,
  `Context`, evaluate; `BUILTIN_HELPERS` names helper modules as strings), `fact_file` (FF: load/validate/paths),
  `expr` (was lookup_format; lookups half still used by tgr_tracker/replay), `helpers_db` (was code_helpers,
  `register()`), predicate_types, info_classes, tool_check, rule_table. questions: `questions` (v3+v4 in one,
  re-exports), `answer_backends`, `answer_stores`, `call_text`; K6/K7 = `h_ask_first_yes_once` (JSON name
  `ask_first_yes`, alias kept). view: `message_view`, `text_forms` (public forms), `listing` (was listing_v4).
  **Left for P4a.3:** 6 modules still register on import; module-level `register_all()` calls in
  tgr_tracker_v3/_v4, feedback_v3/_v4; private names helpers still use from message_view (`_view _tool _db
  _initial_db _state _domain _must ...` ~25) and aliases `_form_re _ORDER_ID _D_* _to_text _scalar`;
  ChainStore v3 fallback is dead (0 of 783 saved keys) but removal touches offline_eval + runner.
  **Known:** scripts/v4_interim.sh hard-codes the main repo PC= path (fix in P5).
- **P4a.3** CheckContext (#1), light gate green (680 tests, G1 standin/saved = baseline). `fact_eval.CheckContext`
  is what every helper gets: attrs `fact part_id part item domain state args notes`; methods `note arg call_args
  view maybe_view answers tool db(kind,id) initial_db ask_first_yes(qid,cands,**kw)` (late-bound to the registry's
  `ask_first_yes_v4`); `CheckContext.of(state, view, args, domain)` for non-evaluate callers (feedback `me`, v4_cases
  window, tests). Module fns `F.initial_db(domain)`, `F.must(obj, what)`. message_view's `_view _state _domain _tool
  _db _must _initial_db/_INITIAL` deleted; view utilities helpers used are public (`airports id_list ref_hit
  change_details names_change_detail unique_word_forms BRAND_WORDS NEG_BEFORE RES6 amount_text bag_counts
  method_kind methods_mentioned user_methods`, listing `flight_line_spec`, IC `output_owner`); aliases `_form_re
  _ORDER_ID _D_* _to_text _scalar` gone. `MV._x` reach-ins: 78 -> 0 (62 outside view/ + 16 in listing).
  `_ASK_OVERRIDE`, go-ahead `_args`, questions `_hook`, feedback `_Ctx`, cases `_WindowCtx` gone.
  Registration: no module registers on import; `BUILTIN_HELPERS` names every register fn; `F.register_all()` is called
  by TrackerTGRv3/v4 `__init__` + `build`, feedback_v3/v4 `build*`, direct_facts `FactsBlock`, v3/v4 offline eval,
  v3_p8 dryrun; tests via `tests/fixtures/conversations.py` (`build`, `Ctx` -> CheckContext, OLIVIA/MIA/ORDER,
  `register_helpers()`). Registry after register_all identical to before (90 names). Test count unchanged.
  **Left:** ChainStore v3 fallback (skipped; offline_eval + runner); `Q._qkey` reach-ins in v3_p8/v3_p12 scoring;
  fact_file CLI `main` still validates without `register_all()` (as before).
- **P4a.3** (c1f749e) see entry above. Full gate green at end of P4a. G4 baseline refreshed (log diffs on again).
- **P4b.1+P4b.2** (merged 8cc0c99, light + G1b + G4 green; 679 tests: `_rebind` test deleted).
  guard/: `tracker.py` one class `Tracker(TGR)` (aliases TrackerTGRv4, check_switches_v4; entry points build,
  register, register_tiny, `_step`, `_feedback`, `_message_data`, `_v3tls`, set_given, commit), `fact_pass.py`
  (Probe, CountingHook, Deferred), `block_memory.py`, `record.py`, `block_message.py` (was feedback_v4),
  `frozen_tgr.py` (build_online, build_offline, GivenJudgeTGR, tools_sha256, feedback_of), `direct.py`
  (direct_guard, load_policy). runner/: `judge_router.py` (JudgeRouter, CallCounter). Deleted: tgr_tracker_v4,
  points_tgr, direct_facts_v3, runner/run_online.py, OfflineTrackerTGR, offline "v2" guard registration.
  **Still present, to delete once unused:** guard/tgr_tracker.py, tgr_tracker_v3.py (v3 scoring modules use it),
  feedback_v3.py (test_v4_feedback). Stored `built_by` strings still name old files (kept byte-identical).
  Arm factories for the registry: `direct`, `frozen_tgr.build_online`, `"none"`, tracker `build`.
  Worktree trap: a symlinked `output/eval_v4/dryrun` trips run_online_v4's realpath check — use a real dir.
- **P4b.3** (guard session + arm registry; light + full G1,G1b,G4 green; 693 tests: +16 test_session, -2 fake
  run_guard/capture tests in test_v4_devcheck). guard/: `session.py` `open(domain, answers, mode=live|offline|capture,
  memory=, capture=, **build switches) -> Session` with `new_conversation()`, `check(history, msg, past, *, n_exec,
  judged=None, messages=None) -> rec` (raw TGR record + trace_len_before), `last_message_inputs` {violated, data,
  text, message}, `commit`, props info/config/rule_table/rule_set/counters/state_source. Memory per mode as before:
  live = conv.v4_blocks (TGR.step on the copy's Conversation), offline = per conversation (offline_eval), capture =
  empty per check (message_check, as O.run_guard). `arms.py` `ARMS`, `FACTORIES`, `build(arm, domain, mode, tools_info,
  answers, **switches) -> (obj, info)`, `LIVE_SWITCHES`, `OFFLINE_VARIANTS` + `register_offline()`, `offline_guard`.
  Tracker: `on_message` sink, `message_inputs(step)`, `message_record()`. Removed: tracker.register/register_tiny/
  VARIANTS, offline_eval build_guard_v4/run_guard_v4/attach_capture/take_capture/`_accepted`, message_check
  build_guard/capture_class/guard_module (Capture class swap), runner v4_module/DEFAULT_V4_SWITCHES and the `_accepts`
  calls on QuestionsV4/RealBackendV4; runner build_arm/build_v4_guard go through arms (OnlineTGRv4Guard = thin
  TGRGuard adapter: meter + where). offline_v3 "frozen" registered via arms. Stored strings unchanged.
  **Left for P4c/P4d:** tgr_tracker.py, tgr_tracker_v3.py, feedback_v3.py stay (v3 scoring imports tgr_tracker_v3,
  which imports tgr_tracker and loads feedback_v3; test_v4_feedback imports feedback_v3). Runner `_accepts` remains
  only for GroupPool's `can_start_unit(running=)` arity (a test passes a 0-arg lambda) -> P4d. O.run_guard/decide/
  register_guard stay for v3 scoring. message_check `Walk` vs P9.WalkStates duplicate untouched.
- **P4b.3** (86797ea) `guard/session.py` open(domain, answers, mode=live|offline|capture) -> Session(new_conversation,
  check, last_message_inputs, commit); `guard/arms.py` FACTORIES/build(arm, domain, mode) for none, direct,
  tgr_frozen, tgr_tracker_v4. Old builders/reflection removed.
- **P4c** (merged 2fc8f4b) scoring/offline: labels (HoldOutData), decision_audit, walk; v3_* scoring files,
  tgr_tracker.py, tgr_tracker_v3.py, feedback_v3.py deleted. Readers take arm sets from each run (`M.run_arms`,
  `M.group_arms`); tests/test_run_arms.py.
- **P4d** (merged) runner/: common, tasks, plan, safety, gates, meters, answers, run_files, pool, locks, sandbox,
  run, cli, soft_stop (merged, halfway uses plan arms); run_online_v4.py = 50-line shim keeping process mark
  "run_online_v4". Scripts derive PC= from their location.
- **End of P4: full gate green** (700 tests, 23 modules). Worktrees cleaned.
- **P5** names + τ-bench (map: `findings/I_rename_map.md`). 15 tracker modules, 19 tests, 3 scripts, 7 data/fixture
  files renamed (scoring `v4_*` -> plain: offline_eval, message_check, metrics, interim, report, ...; helpers_v4 ->
  helpers_code, helpers_go_ahead_v4 -> helpers_go_ahead, offline_v3 -> offline_base; data/facts/facts_<d>.json,
  data/questions/questions.json). 23 fact-helper names lost `_v4` (fact JSON, TEXT_HELPER_RE, block_message lists);
  5 kept (`ask_v4 ask_first_yes_v4 offer_kind_v4 offer_amount_ok_v4 user_named_airport_v4`: live v3 twins in the same
  registry). ~25 functions/classes renamed; aliases TrackerTGRv4/check_switches_v4 removed. Kept: questions.py v4
  names (live v3 half), constants naming stored data (V4_ROOT, V3_STORE, V4_ARM...), `OnlineTGRv4Guard`,
  `run_online_v4.py` + `scripts/v4_interim.sh` (process mark / recorded in run.json), v3 facts/questions (live readers).
  τ-bench copy deleted; tau_copy loads from the venv package. No miniconda/hard-coded venv paths left in code
  (env.tau_bench_dir / env.python / $TRACKER_PY). Gate: G4_P5_SED (facts label+sha, interim module label), PATH_REMAP
  RHS updated. Full gate green (700 tests, 23 modules).
- **P7** cleanup sweep (full gate green: 703 tests, 23 modules). Deleted (Q21, no live reader): `tracker/state/{replay,load_steps,type_counts}.py`,
  `tracker/facts/predicate_types.py`, `data/predicate_types.json`, `data/lookups/`, the lookup-file and lookup-evaluator
  half of `facts/expr.py`. `RecordingState` (the one live piece of replay.py) moved into `facts/fact_eval.py`.
  `facts/rule_table.py` writes to `data/rule_tables/` (rerun differs only in the source path label). ~48 comment fixes
  over 27 tracker files (deleted/renamed module paths; code AST unchanged). New tests in `tests/test_run_arms.py`
  (`RunnerAndScoringAgree`): `soft_stop.plan_group_arms` == `metrics.group_arms` on new-arm-set plans of all 4 steps;
  a new 2-conversation B1 run passes b1_check + b1_summary + b1_gate; the old 2-arm B1v4 run is refused by the gate.
  `findings/J_behaviour_changes.md`: every runner/gate behaviour change, old -> new, and the B1 verdict.
  Counts at P7: MV private reach-ins outside view/ 0; external `_v3tls/_message_data/_feedback` 0, `_step` 2 code
  (session.py, offline_base.py: TGR's own `_step`) + 2 tests; `_accepts/_accepted` 0; sys.path hacks / PC_DIR outside
  env.py and vendor/ 0 (test_env only tests env.setup_imports).
  G4 gap: pre-P1.2 vs current dry runs, kept arms: units per arm, stop limits, episode paths, switches, rule-set sha
  and first groups equal; guard_info differs only in path/module labels and the removed freeze/pin fields.
  **Not done:** v3 removal (questions.py v3 half, V3_STORE / DevOnlyStore, facts_v3/questions_v3 data, the 5 `_v4`
  helpers): v3 facts still feed `labels.world_values` (offline G1), `meaning=tiny` needs the v3 `Questions` hook,
  v3 twins are used by facts_v3_*.json, and dropping V3_STORE changes the offline meta (store info). Own phase.
  `ChainStore` v3 fallback: still used by `offline_eval.make_hook` (count/saved/real) with V3_STORE, same reason.
- **P8** v3 removal (plan `p8_plan.md`, findings `findings/K_v3_leftovers.md`; commits P8.1-P8.6). Removed: the v3 answers
  store (`V3_STORE`, `DevOnlyStore`, ChainStore's v3 half); the v3 `Questions/Stats/FakeBackend/RealBackend` classes (the
  former `*V4` classes took the plain names) and the v3 question flow; `data/facts/facts_v3_*.json`,
  `data/questions/questions_v3.json`; the v3 twins of `ask`, `offer_kind`, `offer_amount_ok`, `user_named_airport` (the four
  lost `_v4`; `ask_first_yes_v4` stays: it is the registered name the fact files call for K6/K7, Q25). P8.6: 17 registered
  structure helpers of `view/message_view.py` that no fact file or live code used (+ 9 private helpers/constants only they
  used) deleted; 6 more (`me`, `reply_after`, `call_details`, `call_key_ids`, `shown_forms`, `tool_output_has`) unregistered
  but kept as plain Python for live callers; `_v3tls` -> `_tls`, `_v3_judge_meter/_v3_inner` -> `_judge_meter/_inner`;
  docstrings fixed. Kept (stored data): `V3_RUN_ROOT`, `V3_BASELINE`, `V3_VERSION`, `v3_part`, report v3 numbers, row keys
  `v3/v3sj/fz/v2`, arm ids, `output/eval_v3` paths, `V3_OUT`/`V3_ANSWERS_PATH` (guards that refuse the old answers file),
  `run_online_v4`. Open (not v3): about 40 plain `_v4`/`V4` names in `questions/questions.py` (`load_questions_v4`,
  `check_doc_v4`, `RENDERS_V4`, ...) and their twins; a separate rename step. Final: 694 tests, 23 modules (P7: 703; the
  drop is deleted v3 tests, net of new v4 ones); full gate PASS (G3, G1 x5, G1b, G2, G4); G3_BASE_TESTS 700 -> 694.
  P8.7: dropped the `_v4`/`V4` suffix from ~45 code names (questions.py loader/key/check/render family, `_QV4` merged into `_Q`, `QV4_MODULE`, `QUESTIONS_FILES_V4`, `safety_v4`, test helpers); dead twins deleted (`question`, `question_ids`, `RENDERS`, `h_ask_first_yes` alias, `_doc_of`, `write_key_v4` alias); live differing twins got descriptive names (`check_inputs_with_message`, `_build_inputs_action_line`, `_ask_rec_wording`, `system_entry_hash`, `REASK_HELPERS`/`register_reask_helpers`, `h_ask_first_yes_reask`, `answer_key`, `question_schema`, `render_question`). Kept: `ask_first_yes_v4` (fact JSON), arm/step/path/process constants (`V4`, `V4_ARM`, `V4_ROOT`, `V4_STEPS`, ...), historical test names.
