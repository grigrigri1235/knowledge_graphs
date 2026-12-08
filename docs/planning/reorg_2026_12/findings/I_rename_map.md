# I. P5 rename map (old -> new)

Paths relative to `predicate_correctness/`. Applied in the P5 commit. Docs (P6) should use the new names.
Stored strings are NOT renamed (Q23): arm ids (`tgr_tracker_v4`, `direct_facts_v4`, ...), step names (`B2v4`, ...),
row keys (`v3`, `v3sj`, `v4`, `fz`, `v2`), `output/eval_v*` dirs and output file names
(`questions_answers_v4.jsonl`, `v4_message_check_details.json`, `message_check_v4.md`, `tracker_v4_report.md`,
`v4_after_run_<step>_<tag>.txt`), answer-store keys, `built_by` / `online_wrapper` strings, NAME constants.

## Module files
| old | new |
|---|---|
| tracker/facts/helpers_v4.py | tracker/facts/helpers_code.py |
| tracker/facts/helpers_go_ahead_v4.py | tracker/facts/helpers_go_ahead.py |
| tracker/guard/offline_v3.py | tracker/guard/offline_base.py |
| tracker/scoring/analysis/audit_v4_online_recompute.py | tracker/scoring/analysis/audit_online_recompute.py |
| tracker/scoring/analysis/v4_dev_answers.py | tracker/scoring/analysis/dev_answers.py |
| tracker/scoring/analysis/v4_form_check.py | tracker/scoring/analysis/form_check.py |
| tracker/scoring/offline/v4_cases.py | tracker/scoring/offline/cases.py |
| tracker/scoring/offline/v4_dev_check.py | tracker/scoring/offline/dev_check.py |
| tracker/scoring/offline/v4_message_check.py | tracker/scoring/offline/message_check.py |
| tracker/scoring/offline/v4_offline_eval.py | tracker/scoring/offline/offline_eval.py |
| tracker/scoring/online/v4_b1_summary.py | tracker/scoring/online/b1_summary.py |
| tracker/scoring/online/v4_diagnosis.py | tracker/scoring/online/diagnosis.py |
| tracker/scoring/online/v4_online_interim.py | tracker/scoring/online/interim.py |
| tracker/scoring/online/v4_online_metrics.py | tracker/scoring/online/metrics.py |
| tracker/scoring/online/v4_report.py | tracker/scoring/online/report.py |
| tracker/runner/run_online_v4.py | **kept** (process mark `run_online_v4`, recorded in run.json / dry-run logs) |

## Tests and scripts
| old | new |
|---|---|
| tests/test_v4_<x>.py (17 other files) | tests/test_<x>.py (e.g. test_v4_guard.py -> test_guard.py) |
| tests/test_v4_no_gold_import.py | tests/test_no_gold_scan.py (test_no_gold_import.py exists) |
| tests/test_v3_message_view.py | tests/test_message_view.py |
| tests/fixtures/build_questions_fixture_v4.py | tests/fixtures/build_questions_fixture.py |
| tests/fixtures/questions_v4_fixture.json | tests/fixtures/questions_fixture.json |
| tests/fixtures/feedback/facts_patch_v4.json | tests/fixtures/feedback/facts_patch.json |
| tests/fixtures/guard/facts_v4_<d>.json | tests/fixtures/guard/facts_<d>.json |
| scripts/v4_after_run.sh | scripts/after_run.sh |
| scripts/v4_dry_all.sh | scripts/dry_all.sh |
| scripts/v4_run_tests_parallel.sh | scripts/run_tests_parallel.sh |
| scripts/v4_interim.sh | **kept** (path written into run.json `watcher_command` and STOP lines `"by"`) |

## Data files
| old | new |
|---|---|
| data/facts/facts_v4_<d>.json | data/facts/facts_<d>.json |
| data/questions/questions_v4.json | data/questions/questions.json |
| data/facts/facts_v3_<d>.json, data/questions/questions_v3.json | **kept** (live readers: fact_file.facts_path, labels, questions v3 half) |

## Fact helpers (registry names = fact JSON expressions = python functions)
Dropped `_v4` (23 registry names; python `h_<name>_v4` -> `h_<name>`, plain functions likewise):
insurance_stated, listing_window, listing_anchors, listing_ok, listing_missing_count, listing_reason_ok,
listing_reason_candidates, go_ahead_anchors, go_ahead_candidates, go_ahead_fast, clash_free, short_go_ahead,
insurance_candidates, reply_names_other_db_user, other_person_precondition, trip_fits, anchor_names_route,
trip_type_stated, anchor_names_flights, offer_db_kinds, user_not_found, cancel_attempted,
user_messages_with_agent_before.
`TEXT_HELPER_RE`: `listing_\w*_v4|go_ahead_\w*_v4` -> `listing_\w+|go_ahead_\w+` (same 9 helpers match).
**Kept** `_v4` (a live v3 helper of the same base name is in the same registry): ask_v4, ask_first_yes_v4,
offer_kind_v4, offer_amount_ok_v4, user_named_airport_v4.
`register_helpers_v4` -> `register_helpers` in listing, helpers_go_ahead, helpers_code (kept in questions.py,
which also has the v3 `register_helpers`).

## Other functions / classes
| old | new | where |
|---|---|---|
| TrackerTGRv4, check_switches_v4 | removed aliases (use Tracker, check_switches) | guard/tracker.py |
| load_checked_facts_v4 | load_checked_facts | guard/tracker.py |
| facts_path_v4 | default_facts_path | guard/tracker.py |
| FACTS_V4_REL | FACTS_REL | guard/tracker.py |
| helpers_go_ahead: b_messages_v4 brand_mismatch_v4 call_methods_v4 clash_in_v4 form_map_v4 go_ahead_yes_v4 is_short_go_ahead_v4 methods_named_v4 own_anchors_v4 span_start_v4 | drop `_v4` | facts/helpers_go_ahead.py |
| helpers_code: airport_forms_v4 _names_airport_v4 | airport_forms, _names_airport | facts/helpers_code.py |
| listing: line_present_v4 line_specs_v4 listing_missing_v4 option_clashes_v4 payment_check_v4 payment_named_v4 reason_phrase_in_v4 span_refs_v4 | drop `_v4` | view/listing.py |
| CountingFakeV4, StoreOnlyV4, load_v4_docs, make_questions_v4, short_v4 | CountingFake, StoreOnly, load_docs, make_questions, short_record | scoring/offline/offline_eval.py |
| check_v4_advice, V4_ADVICE | check_advice, ADVICE | scoring/offline/message_check.py |
| SoftStopV4 | SoftStop | runner/soft_stop.py |
| finish_v4_check | finish_check | runner/meters.py |
| v4_state_error_checks | state_error_checks | runner/run_files.py |
| v4_error_checks | error_checks | scoring/online/b1_summary.py |
| questions_v4_module | questions_module | runner/answers.py |

**Kept on purpose**
- `tracker/questions/questions.py` v4 names (`QuestionsV4`, `RealBackendV4`, `FakeBackendV4`, `load_questions_v4`,
  `key_v4`, ...): the module holds the live v3 half with the same base names (`Questions`, `load_questions`, ...).
- Constants that name stored v3/v4 data: `V4_ROOT`/`V3_RUN_ROOT` (output/eval_v4, eval_v3), `V3_STORE`/`V4_STORE`,
  `V3_BASELINE`, `V4_ARM` (= arm id `tgr_tracker_v4`), `V4_STEPS`, `V3_VERSION`, record field names
  (`v4_blocks`, `v4_state`, `v4_fields`, `v4_spend`, `v3_part`, `_v3tls`).
- `OnlineTGRv4Guard` (named in the stored `online_wrapper` string).

## Added after the first commit (P5 commit)
- Tests: `tests/fixtures/conversations.py` gains `RENAMED_HELPERS` + `load_overlay_json(path)`: the build-agent overlays
  in `output/eval_v4/overlays/*.json` (stored output, not edited) still use the old `_v4` helper names; three tests
  read them through it. `test_helper_names_end_in_v4` -> `test_helper_names_have_no_version_suffix` (asserts no `_v4`).
- Gate labels: G4 dry-run logs name `data/facts/facts_<d>.json`, its sha256 (helper names changed the bytes) and the
  halfway module `tracker.scoring.online.interim`; `proof_gates.sh` `G4_P5_SED` maps these back to the baseline's.
  G1b/G2: `PATH_REMAP` right-hand sides now name the new files, plus `questions_v4.json -> questions.json`.
- τ-bench: `vendor/tau_bench_copy/` deleted (a byte-identical subset of the venv package). `tracker/state/tau_copy.py`
  reads tools/data from `env.tau_bench_dir()`; policies stay in `data/policies/`. Private module names
  `_pc_tau_copy_<d>_*` kept (recorded in the run plan).
