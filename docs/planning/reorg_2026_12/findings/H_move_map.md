# H. P3.3 move map (old path -> new path)

Paths relative to `predicate_correctness/`. Basenames kept (renames are P5). `deleted` = shim or dead code.
Every `base/`, `v3/`, `v4/` `__init__.py` was deleted; `v4/tests/__init__.py` became `tests/__init__.py`.

Data-layout names from `paths.py` (`DOMAINS`, `RUNS`, `RUN_DOMAINS`, `rule_set_path`, `episodes_path`, `steps_path`) now live in `tracker/env.py`.
`runner_path.setup()` became `env.setup_imports("tgr")`. `v3/state_tracker/frozen.py` importers now use `tracker.guard.data_manifest`.

| old | new |
|---|---|
| `base/fork/offline_v3.py` | `tracker/guard/offline_v3.py` |
| `base/fork/points_tgr.py` | `tracker/guard/points_tgr.py` |
| `base/fork/schema.py` | `tracker/guard/schema.py` |
| `base/fork/rebuild_check.py` | `tracker/scoring/offline/rebuild_check.py` |
| `base/fork/rebuild_tasks.py` | `tracker/scoring/offline/rebuild_tasks.py` |
| `base/guard/run_online.py` | `tracker/runner/run_online.py` |
| `base/guard/soft_stop.py` | `tracker/runner/soft_stop.py` |
| `base/guard/tgr_tracker.py` | `tracker/guard/tgr_tracker.py` |
| `base/guard/write_guard.py` | `tracker/runner/write_guard.py` |
| `base/guard/runner_path.py` | deleted |
| `base/state_tracker/paths.py` | deleted |
| `base/state_tracker/load_steps.py` | `tracker/state/load_steps.py` |
| `base/state_tracker/lookup_format.py` | `tracker/facts/lookup_format.py` |
| `base/state_tracker/predicate_types.py` | `tracker/facts/predicate_types.py` |
| `base/state_tracker/replay.py` | `tracker/state/replay.py` |
| `base/state_tracker/state.py` | `tracker/state/state.py` |
| `base/state_tracker/tau_copy.py` | `tracker/state/tau_copy.py` |
| `base/state_tracker/type_counts.py` | `tracker/state/type_counts.py` |
| `v3/guard/direct_facts_v3.py` | `tracker/guard/direct_facts_v3.py` |
| `v3/guard/feedback_v3.py` | `tracker/guard/feedback_v3.py` |
| `v3/guard/run_online_v3.py` | deleted |
| `v3/guard/soft_stop_v3.py` | deleted |
| `v3/guard/tgr_tracker_v3.py` | `tracker/guard/tgr_tracker_v3.py` |
| `v3/scoring/v3_audit.py` | `tracker/scoring/offline/v3_audit.py` |
| `v3/scoring/v3_labels.py` | `tracker/scoring/offline/v3_labels.py` |
| `v3/scoring/v3_offline_eval.py` | `tracker/scoring/offline/v3_offline_eval.py` |
| `v3/scoring/v3_p12_offline.py` | `tracker/scoring/offline/v3_p12_offline.py` |
| `v3/scoring/v3_p8_dryrun.py` | `tracker/scoring/offline/v3_p8_dryrun.py` |
| `v3/scoring/v3_p9_run.py` | `tracker/scoring/offline/v3_p9_run.py` |
| `v3/state_tracker/code_helpers.py` | `tracker/facts/code_helpers.py` |
| `v3/state_tracker/facts_format_v3.py` | `tracker/facts/facts_format_v3.py` |
| `v3/state_tracker/facts_v3_airline.json` | `data/facts/facts_v3_airline.json` |
| `v3/state_tracker/facts_v3_retail.json` | `data/facts/facts_v3_retail.json` |
| `v3/state_tracker/frozen.py` | deleted |
| `v3/state_tracker/info_classes.py` | `tracker/facts/info_classes.py` |
| `v3/state_tracker/message_view.py` | `tracker/view/message_view.py` |
| `v3/state_tracker/questions.py` | `tracker/questions/questions.py` |
| `v3/state_tracker/questions_v3.json` | `data/questions/questions_v3.json` |
| `v3/state_tracker/rule_table.py` | `tracker/facts/rule_table.py` |
| `v3/state_tracker/tool_check.py` | `tracker/facts/tool_check.py` |
| `v3/tests/test_no_gold_import.py` | `tests/test_no_gold_import.py` |
| `v3/tests/test_v3_message_view.py` | `tests/test_v3_message_view.py` |
| `v4/guard/feedback_v4.py` | `tracker/guard/feedback_v4.py` |
| `v4/guard/run_online_v4.py` | `tracker/runner/run_online_v4.py` |
| `v4/guard/soft_stop_v4.py` | `tracker/runner/soft_stop_v4.py` |
| `v4/guard/tgr_tracker_v4.py` | `tracker/guard/tgr_tracker_v4.py` |
| `v4/scoring/v4_after_run.sh` | `scripts/v4_after_run.sh` |
| `v4/scoring/v4_interim.sh` | `scripts/v4_interim.sh` |
| `v4/scoring/v4_b1_summary.py` | `tracker/scoring/online/v4_b1_summary.py` |
| `v4/scoring/v4_diagnosis.py` | `tracker/scoring/online/v4_diagnosis.py` |
| `v4/scoring/v4_online_interim.py` | `tracker/scoring/online/v4_online_interim.py` |
| `v4/scoring/v4_online_metrics.py` | `tracker/scoring/online/v4_online_metrics.py` |
| `v4/scoring/v4_report.py` | `tracker/scoring/online/v4_report.py` |
| `v4/scoring/v4_cases.py` | `tracker/scoring/offline/v4_cases.py` |
| `v4/scoring/v4_dev_check.py` | `tracker/scoring/offline/v4_dev_check.py` |
| `v4/scoring/v4_message_check.py` | `tracker/scoring/offline/v4_message_check.py` |
| `v4/scoring/v4_offline_eval.py` | `tracker/scoring/offline/v4_offline_eval.py` |
| `v4/scoring/v4_dev_answers.py` | `tracker/scoring/analysis/v4_dev_answers.py` |
| `v4/scoring/v4_form_check.py` | `tracker/scoring/analysis/v4_form_check.py` |
| `v4/scripts/v4_dry_all.sh` | `scripts/v4_dry_all.sh` |
| `v4/scripts/v4_run_tests_parallel.sh` | `scripts/v4_run_tests_parallel.sh` |
| `v4/state_tracker/helpers_go_ahead_v4.py` | `tracker/facts/helpers_go_ahead_v4.py` |
| `v4/state_tracker/helpers_v4.py` | `tracker/facts/helpers_v4.py` |
| `v4/state_tracker/listing_v4.py` | `tracker/view/listing_v4.py` |
| `v4/state_tracker/questions_v4.py` | `tracker/questions/questions_v4.py` |
| `v4/tests/audit_v4_online_recompute.py` | `tracker/scoring/analysis/audit_v4_online_recompute.py` |
| `v4/tests/__init__.py` | `tests/__init__.py` |
| `v4/tests/fixtures_v4/__init__.py` | `tests/fixtures/__init__.py` |
| `v4/tests/fixtures_v4/build_questions_fixture_v4.py` | `tests/fixtures/build_questions_fixture_v4.py` |
| `v4/tests/fixtures_v4/feedback/facts_patch_v4.json` | `tests/fixtures/feedback/facts_patch_v4.json` |
| `v4/tests/fixtures_v4/guard/facts_v4_airline.json` | `tests/fixtures/guard/facts_v4_airline.json` |
| `v4/tests/fixtures_v4/guard/facts_v4_retail.json` | `tests/fixtures/guard/facts_v4_retail.json` |
| `v4/tests/fixtures_v4/questions_v4_fixture.json` | `tests/fixtures/questions_v4_fixture.json` |
