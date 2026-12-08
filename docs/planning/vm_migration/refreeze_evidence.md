# Re-freeze evidence (Phase B)

> Paths in this file are as of 2026-10 (before the 2026-12 reorg: `base/`, `v3/`, `v4/`, `from_shieldagent/`). Old to new: `docs/planning/reorg_2026_12/findings/H_move_map.md`, `I_rename_map.md`.


Base = commit whose file content has the recorded sha (9b87983, or fc372b0 = 9b87983 + home-path swap stash). New = working tree at HEAD 210e2e8 (equal to HEAD blob for every tracked file).
Hunk classes: import (import lines only, equal after dropping base./v3./v4. prefixes), move-pathtext (path text/literals equal after dropping prefixes), depth (sys.path/__file__/PC_DIR dirname depth, __package__), home (/home/grigrigri1235 -> /home/azureuser). OTHER = reviewed by hand, see notes.


## FROZEN_SHA256 in v3/guard/tgr_tracker_v3.py: RE-FROZEN (11 hashes)

24 entries; 13 unmoved and byte-identical (not listed).

| stored path | new path | base | old sha | new sha | classes | note |
|---|---|---|---|---|---|---|
| predicate_correctness/v3/state_tracker/facts_format_v3.py | = | 9b87983 | c4de3e63502e | 6f12b709f4fa | import, move-pathtext |  |
| predicate_correctness/v3/state_tracker/code_helpers.py | = | 9b87983 | 53f08edd0675 | 6eb05ae630b1 | import, move-pathtext |  |
| predicate_correctness/v3/state_tracker/message_view.py | = | 9b87983 | 4d302a75b150 | f4c6d6a494c9 | import |  |
| predicate_correctness/v3/state_tracker/info_classes.py | = | 9b87983 | ba55362a818d | 7831abec6d9f | import |  |
| predicate_correctness/v3/state_tracker/questions.py | = | 9b87983 | 0d43eb128272 | 8d6544155bd1 | import, move-pathtext |  |
| predicate_correctness/v3/guard/feedback_v3.py | = | 9b87983 | d7c7085eaeb4 | 7a47764df9d3 | import, move-pathtext |  |
| predicate_correctness/base/guard/tgr_tracker.py | = | 9b87983 | a8d65e8f2fb9 | aef83cd7b78a | import, move-pathtext |  |
| predicate_correctness/base/state_tracker/lookup_format.py | = | 9b87983 | 934a074f660d | 22d55d107940 | import, move-pathtext |  |
| predicate_correctness/base/state_tracker/replay.py | = | 9b87983 | 6259af674649 | 1de14f65675d | import, move-pathtext |  |
| predicate_correctness/base/state_tracker/state.py | = | 9b87983 | a61b7f6214c3 | bceb44f0d4c8 | move-pathtext |  |
| predicate_correctness/base/state_tracker/tau_copy.py | = | 9b87983 | 339bfc40d8af | 3f24c47350de | move-pathtext |  |

## output/eval_v3/manifest_eval_v2_data.sha256: RE-FROZEN (rebuilt with v3.state_tracker.frozen --build; MANIFEST_SHA256 pin updated)

807 entries; 797 unmoved and byte-identical (not listed).

| stored path | new path | base | old sha | new sha | classes | note |
|---|---|---|---|---|---|---|
| predicate_correctness/fork/points_tgr.py | predicate_correctness/base/fork/points_tgr.py | 9b87983 | d3c3d94904ae | d89bcaefbe79 | import, move-pathtext |  |
| predicate_correctness/guard/run_online.py | predicate_correctness/base/guard/run_online.py | fc372b0 | 0d91d68442b9 | c0fd05df7f30 | import, move-pathtext |  |
| predicate_correctness/guard/soft_stop.py | predicate_correctness/base/guard/soft_stop.py | 9b87983 | 9230dc30ea3f | 976676795f19 | import, move-pathtext |  |
| predicate_correctness/guard/tgr_tracker.py | predicate_correctness/base/guard/tgr_tracker.py | 9b87983 | a8d65e8f2fb9 | aef83cd7b78a | import, move-pathtext |  |
| predicate_correctness/state_tracker/lookup_format.py | predicate_correctness/base/state_tracker/lookup_format.py | 9b87983 | 934a074f660d | 22d55d107940 | import, move-pathtext |  |
| predicate_correctness/state_tracker/lookups_airline.json | predicate_correctness/base/state_tracker/lookups_airline.json | 9b87983 | 882ca35ed6a1 | 882ca35ed6a1 | rename only |  |
| predicate_correctness/state_tracker/lookups_retail.json | predicate_correctness/base/state_tracker/lookups_retail.json | 9b87983 | 77918b772783 | 77918b772783 | rename only |  |
| predicate_correctness/state_tracker/replay.py | predicate_correctness/base/state_tracker/replay.py | 9b87983 | 6259af674649 | 1de14f65675d | import, move-pathtext |  |
| predicate_correctness/state_tracker/state.py | predicate_correctness/base/state_tracker/state.py | 9b87983 | a61b7f6214c3 | bceb44f0d4c8 | move-pathtext |  |
| predicate_correctness/state_tracker/tau_copy.py | predicate_correctness/base/state_tracker/tau_copy.py | 9b87983 | 339bfc40d8af | 3f24c47350de | move-pathtext |  |

## output/eval_v4/v4_freeze.json: STOPPED (not touched)

204 entries; 97 unmoved and byte-identical (not listed).

| stored path | new path | base | old sha | new sha | classes | note |
|---|---|---|---|---|---|---|
| predicate_correctness/guard/direct_facts_v4.py | predicate_correctness/v4/guard/direct_facts_v4.py | 9b87983 | 98442646ce77 | 4bbd3c3095a4 | import, move-pathtext |  |
| predicate_correctness/guard/feedback_v4.py | predicate_correctness/v4/guard/feedback_v4.py | 9b87983 | 9c6fd733a37c | 31bc52882c7a | depth, import, move-pathtext |  |
| predicate_correctness/guard/run_online_v4.py | predicate_correctness/v4/guard/run_online_v4.py | 9b87983 | b82712b1990e | b89e2189f3dc | import, move-pathtext, **NOT ALLOWED** | written_by literals of build_tasks_doc/build_b3_tasks_doc changed "guard/run_online_v3.py" -> "v3/guard/run_online_v3.py" (path text, but it is DATA written into online_tasks.json/b3_tasks.json; breaks their pre-registered sha) |
| predicate_correctness/guard/soft_stop_v4.py | predicate_correctness/v4/guard/soft_stop_v4.py | 9b87983 | 78922e178f2c | 084f7b85d63c | import, move-pathtext, move (hand-checked) | "module" string in records: guard/soft_stop_v4.py -> v4/guard/soft_stop_v4.py; v2 path depth |
| predicate_correctness/guard/tgr_tracker_v4.py | predicate_correctness/v4/guard/tgr_tracker_v4.py | 9b87983 | 9db9c861f6a1 | 8df84dae8970 | import, move-pathtext |  |
| predicate_correctness/scoring/v4_after_run.sh | predicate_correctness/v4/scoring/v4_after_run.sh | fc372b0 | d5b341e40ccb | 79d8bd4c892f | depth, move-pathtext |  |
| predicate_correctness/scoring/v4_b1_summary.py | predicate_correctness/v4/scoring/v4_b1_summary.py | fc372b0 | 18ebb03baafb | 6ebe82bb724a | import, move-pathtext |  |
| predicate_correctness/scoring/v4_cases.py | predicate_correctness/v4/scoring/v4_cases.py | 9b87983 | ef4d59e603f1 | e7e44c42c507 | import, move-pathtext |  |
| predicate_correctness/scoring/v4_dev_answers.py | predicate_correctness/v4/scoring/v4_dev_answers.py | 9b87983 | d7afd0d69bde | 1c17213c96d2 | import, move-pathtext |  |
| predicate_correctness/scoring/v4_dev_check.py | predicate_correctness/v4/scoring/v4_dev_check.py | 9b87983 | 40e7ef99ff11 | b518c702c54e | import, move-pathtext |  |
| predicate_correctness/scoring/v4_diagnosis.py | predicate_correctness/v4/scoring/v4_diagnosis.py | fc372b0 | 4bc58ba0d872 | d26a33115432 | import, move-pathtext |  |
| predicate_correctness/scoring/v4_form_check.py | predicate_correctness/v4/scoring/v4_form_check.py | fc372b0 | 5add9a725d8e | 952854b9650b | move-pathtext |  |
| predicate_correctness/scoring/v4_freeze.py | predicate_correctness/v4/scoring/v4_freeze.py | fc372b0 | 497d224e47c0 | d57033cd129d | move-pathtext |  |
| predicate_correctness/scoring/v4_interim.sh | predicate_correctness/v4/scoring/v4_interim.sh | fc372b0 | 4a710353eaf1 | 04c0dd5db1f5 | move-pathtext |  |
| predicate_correctness/scoring/v4_message_check.py | predicate_correctness/v4/scoring/v4_message_check.py | 9b87983 | 6bf4c054822b | 4f469cc24343 | import, move-pathtext |  |
| predicate_correctness/scoring/v4_offline_eval.py | predicate_correctness/v4/scoring/v4_offline_eval.py | 9b87983 | 315ed1c722bc | e8e0b88a130c | import, move-pathtext |  |
| predicate_correctness/scoring/v4_online_interim.py | predicate_correctness/v4/scoring/v4_online_interim.py | fc372b0 | 232ffa44e98b | 110cdba67b08 | import, move-pathtext |  |
| predicate_correctness/scoring/v4_online_metrics.py | predicate_correctness/v4/scoring/v4_online_metrics.py | fc372b0 | ba045d699e76 | c8104956bed4 | import, move-pathtext |  |
| predicate_correctness/scoring/v4_report.py | predicate_correctness/v4/scoring/v4_report.py | fc372b0 | 78440799dedc | f52d9b83dded | import, move-pathtext |  |
| predicate_correctness/scripts/v4_cases_gen/check_fewshot_overlap.py | predicate_correctness/v4/scripts/v4_cases_gen/check_fewshot_overlap.py | 9b87983 | 6f05204e6acb | 7f61f85bc7e4 | move-pathtext |  |
| predicate_correctness/scripts/v4_cases_gen/gen_a17.py | predicate_correctness/v4/scripts/v4_cases_gen/gen_a17.py | fc372b0 | baa504b8d3b2 | ee8144fcfe2f | move-pathtext |  |
| predicate_correctness/scripts/v4_cases_gen/gen_k1.py | predicate_correctness/v4/scripts/v4_cases_gen/gen_k1.py | 9b87983 | a1336816f1cf | a1336816f1cf | rename only |  |
| predicate_correctness/scripts/v4_cases_gen/gen_k3.py | predicate_correctness/v4/scripts/v4_cases_gen/gen_k3.py | 9b87983 | 358c0f96a054 | 358c0f96a054 | rename only |  |
| predicate_correctness/scripts/v4_cases_gen/gen_k4k6.py | predicate_correctness/v4/scripts/v4_cases_gen/gen_k4k6.py | 9b87983 | 4d3527b83f7c | 4d3527b83f7c | rename only |  |
| predicate_correctness/scripts/v4_cases_gen/make_v4_A15.py | predicate_correctness/v4/scripts/v4_cases_gen/make_v4_A15.py | fc372b0 | d21af5c32b71 | d21af5c32b71 | rename only |  |
| predicate_correctness/scripts/v4_dry_all.sh | predicate_correctness/v4/scripts/v4_dry_all.sh | fc372b0 | 4bc32952c39d | d12696345097 | move-pathtext |  |
| predicate_correctness/scripts/v4_identity_check.sh | predicate_correctness/v4/scripts/v4_identity_check.sh | fc372b0 | 5df0d858820d | 2fab3032a43c | move-pathtext |  |
| predicate_correctness/scripts/v4_identity_driver.py | predicate_correctness/v4/scripts/v4_identity_driver.py | 9b87983 | 399740adabfc | 34f8e1f1b34b | import, move-pathtext |  |
| predicate_correctness/scripts/v4_merge_overlays.py | predicate_correctness/v4/scripts/v4_merge_overlays.py | 9b87983 | 7cfed398462e | 762afe3f6eaf | import, move-pathtext |  |
| predicate_correctness/scripts/v4_run_tests_parallel.sh | predicate_correctness/v4/scripts/v4_run_tests_parallel.sh | fc372b0 | 4a46993c705e | 79c29755a3ae | move-pathtext |  |
| predicate_correctness/state_tracker/v4/__init__.py | predicate_correctness/v3/__init__.py | 9b87983 | e3b0c44298fc | e3b0c44298fc | rename only |  |
| predicate_correctness/state_tracker/v4/facts_v4_airline.json | predicate_correctness/v4/state_tracker/facts_v4_airline.json | 9b87983 | acc994ddf778 | acc994ddf778 | rename only |  |
| predicate_correctness/state_tracker/v4/facts_v4_retail.json | predicate_correctness/v4/state_tracker/facts_v4_retail.json | 9b87983 | 58c06504a4cf | 58c06504a4cf | rename only |  |
| predicate_correctness/state_tracker/v4/helpers_go_ahead_v4.py | predicate_correctness/v4/state_tracker/helpers_go_ahead_v4.py | 9b87983 | e0d603ba6af9 | 5712a514c7ad | import, move-pathtext |  |
| predicate_correctness/state_tracker/v4/helpers_v4.py | predicate_correctness/v4/state_tracker/helpers_v4.py | 9b87983 | 7b142a04ed47 | 7a97d0e2eb7d | import |  |
| predicate_correctness/state_tracker/v4/listing_v4.py | predicate_correctness/v4/state_tracker/listing_v4.py | 9b87983 | 5a0f6b702307 | 18095afabed5 | import |  |
| predicate_correctness/state_tracker/v4/questions_v4.json | predicate_correctness/v4/state_tracker/questions_v4.json | 9b87983 | cbc2b2eaa5f3 | cbc2b2eaa5f3 | rename only |  |
| predicate_correctness/state_tracker/v4/questions_v4.py | predicate_correctness/v4/state_tracker/questions_v4.py | 9b87983 | f3206ee1df70 | d146b6a8f066 | import, move-pathtext |  |
| predicate_correctness/tests/audit_v4_online_recompute.py | predicate_correctness/v4/tests/audit_v4_online_recompute.py | fc372b0 | ac2f2049bb4b | 3a8fb3c96c5a | import, move-pathtext |  |
| predicate_correctness/tests/fixtures_v4/build_questions_fixture_v4.py | predicate_correctness/v4/tests/fixtures_v4/build_questions_fixture_v4.py | 9b87983 | f1ac6add91d5 | 86a6ce208aa9 | import, move-pathtext |  |
| predicate_correctness/tests/fixtures_v4/feedback/facts_patch_v4.json | predicate_correctness/v4/tests/fixtures_v4/feedback/facts_patch_v4.json | 9b87983 | 32e5d06bf3b5 | 32e5d06bf3b5 | rename only |  |
| predicate_correctness/tests/fixtures_v4/guard/facts_v4_airline.json | predicate_correctness/v4/tests/fixtures_v4/guard/facts_v4_airline.json | 9b87983 | c49deb8c4102 | c49deb8c4102 | rename only |  |
| predicate_correctness/tests/fixtures_v4/guard/facts_v4_retail.json | predicate_correctness/v4/tests/fixtures_v4/guard/facts_v4_retail.json | 9b87983 | 0122a87da755 | 0122a87da755 | rename only |  |
| predicate_correctness/tests/fixtures_v4/questions_v4_fixture.json | predicate_correctness/v4/tests/fixtures_v4/questions_v4_fixture.json | 9b87983 | d447e429e080 | d447e429e080 | rename only |  |
| predicate_correctness/tests/test_v4_cases_window.py | predicate_correctness/v4/tests/test_v4_cases_window.py | 9b87983 | 553f36d1b735 | caeb4e9121f7 | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_code_facts.py | predicate_correctness/v4/tests/test_v4_code_facts.py | 9b87983 | bfb14d2bd199 | 8904726ab542 | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_devcheck.py | predicate_correctness/v4/tests/test_v4_devcheck.py | 9b87983 | 608fef3dde2e | 8d7ae34ea545 | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_direct_facts.py | predicate_correctness/v4/tests/test_v4_direct_facts.py | 9b87983 | 940b46ee5f9e | 5fdade348714 | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_feedback.py | predicate_correctness/v4/tests/test_v4_feedback.py | 9b87983 | bd928d8aaf43 | 1ae983abbd24 | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_fix2.py | predicate_correctness/v4/tests/test_v4_fix2.py | 9b87983 | a15b4352c404 | 81e40b18d1e4 | depth, import, move-pathtext |  |
| predicate_correctness/tests/test_v4_form_check.py | predicate_correctness/v4/tests/test_v4_form_check.py | 9b87983 | 153640138d37 | 282a02c5001d | move-pathtext |  |
| predicate_correctness/tests/test_v4_freeze.py | predicate_correctness/v4/tests/test_v4_freeze.py | fc372b0 | 3b8f91a5393d | af8bd539d6f2 | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_go_ahead.py | predicate_correctness/v4/tests/test_v4_go_ahead.py | 9b87983 | b2dfb13d4b8b | 6be0f737fab7 | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_guard.py | predicate_correctness/v4/tests/test_v4_guard.py | 9b87983 | d6d553f56a68 | 9272514273a5 | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_interim.py | predicate_correctness/v4/tests/test_v4_interim.py | fc372b0 | f67f372d37de | a7c78b36833d | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_listing.py | predicate_correctness/v4/tests/test_v4_listing.py | 9b87983 | 5cf938c9c083 | c46cf92e13e7 | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_metrics.py | predicate_correctness/v4/tests/test_v4_metrics.py | fc372b0 | 555254fc5e59 | 965d759e70bd | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_no_gold_import.py | predicate_correctness/v4/tests/test_v4_no_gold_import.py | 9b87983 | 23fad82043cc | 9943f6e008f6 | depth, move-pathtext, **NOT ALLOWED** | test logic adapted to new layout (e3c2dbb): new is_scoring_module()/SCORING_PARENTS, rel.count("/")==2, new assertions, new docstring paragraph |
| predicate_correctness/tests/test_v4_question_texts.py | predicate_correctness/v4/tests/test_v4_question_texts.py | 9b87983 | fe206af46fc3 | 9d4d548193a4 | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_questions.py | predicate_correctness/v4/tests/test_v4_questions.py | 9b87983 | ed4a8deab09f | 1b54414b3dae | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_recompute.py | predicate_correctness/v4/tests/test_v4_recompute.py | fc372b0 | 8f7fce5a1e69 | e2f1994fd535 | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_report.py | predicate_correctness/v4/tests/test_v4_report.py | fc372b0 | 56edd0f896ac | 007de5e5715b | import, move-pathtext, **NOT ALLOWED** | test_real_v3_reports removed (210e2e8, Phase A3) |
| predicate_correctness/tests/test_v4_run_online.py | predicate_correctness/v4/tests/test_v4_run_online.py | fc372b0 | 0d1b8c264238 | b9897ef0bfb6 | depth, import, move-pathtext, move (hand-checked) | import split (from guard import runner_path, run_online_v4 -> base.guard/v4.guard) |
| predicate_correctness/tests/test_v4_unclear.py | predicate_correctness/v4/tests/test_v4_unclear.py | 9b87983 | b80a9a73baa1 | af22444f6471 | import, move-pathtext |  |
| predicate_correctness/tests/test_v4_v3_untouched.py | predicate_correctness/v4/tests/test_v4_v3_untouched.py | 9b87983 | 215c1bfc1892 | 51c57665485d | import, move-pathtext |  |
| predicate_correctness/guard/__init__.py | predicate_correctness/base/guard/__init__.py | 9b87983 | a2e960475787 | a2e960475787 | rename only |  |
| predicate_correctness/guard/direct_facts_v3.py | predicate_correctness/v3/guard/direct_facts_v3.py | 9b87983 | 3913e60019d0 | 4917212f559d | import, move-pathtext |  |
| predicate_correctness/guard/feedback_v3.py | predicate_correctness/v3/guard/feedback_v3.py | 9b87983 | d7c7085eaeb4 | 7a47764df9d3 | import, move-pathtext |  |
| predicate_correctness/guard/offline.py | predicate_correctness/base/guard/offline.py | 9b87983 | 0690612c965a | 7c741fb558ef | import, move-pathtext |  |
| predicate_correctness/guard/run_online.py | predicate_correctness/base/guard/run_online.py | fc372b0 | 0d91d68442b9 | c0fd05df7f30 | import, move-pathtext |  |
| predicate_correctness/guard/run_online_v3.py | predicate_correctness/v3/guard/run_online_v3.py | 9b87983 | 0daab01d99c4 | 2ab5644f8058 | import, move-pathtext, **NOT ALLOWED** | same written_by literal change as run_online_v4.py (data text) |
| predicate_correctness/guard/runner_path.py | predicate_correctness/base/guard/runner_path.py | 9b87983 | e21177aa0902 | 10a87a154ee5 | move-pathtext |  |
| predicate_correctness/guard/soft_stop.py | predicate_correctness/base/guard/soft_stop.py | 9b87983 | 9230dc30ea3f | 976676795f19 | import, move-pathtext |  |
| predicate_correctness/guard/soft_stop_v3.py | predicate_correctness/v3/guard/soft_stop_v3.py | 9b87983 | f83a04b44c56 | 233e69814b74 | import, move-pathtext, move (hand-checked) | "module" string in records + v2 path depth |
| predicate_correctness/guard/tgr_tracker.py | predicate_correctness/base/guard/tgr_tracker.py | 9b87983 | a8d65e8f2fb9 | aef83cd7b78a | import, move-pathtext |  |
| predicate_correctness/guard/tgr_tracker_v3.py | predicate_correctness/v3/guard/tgr_tracker_v3.py | 9b87983 | 3afdc3a5c0ab | d631e71d3fc6 | import, move-pathtext |  |
| predicate_correctness/guard/write_guard.py | predicate_correctness/base/guard/write_guard.py | 9b87983 | b7e88f9f2212 | 54cde53e4f7a | move-pathtext |  |
| predicate_correctness/state_tracker/__init__.py | predicate_correctness/base/state_tracker/__init__.py | 9b87983 | 689e8afa9de3 | 689e8afa9de3 | rename only |  |
| predicate_correctness/state_tracker/decide_again.py | predicate_correctness/base/state_tracker/decide_again.py | 9b87983 | 1966dece578e | c01f45f5d867 | import, move-pathtext |  |
| predicate_correctness/state_tracker/load_steps.py | predicate_correctness/base/state_tracker/load_steps.py | 9b87983 | 2813f004d295 | 51580cce5035 | import, move-pathtext |  |
| predicate_correctness/state_tracker/lookup_format.py | predicate_correctness/base/state_tracker/lookup_format.py | 9b87983 | 934a074f660d | 22d55d107940 | import, move-pathtext |  |
| predicate_correctness/state_tracker/lookups_airline.json | predicate_correctness/base/state_tracker/lookups_airline.json | 9b87983 | 882ca35ed6a1 | 882ca35ed6a1 | rename only |  |
| predicate_correctness/state_tracker/lookups_retail.json | predicate_correctness/base/state_tracker/lookups_retail.json | 9b87983 | 77918b772783 | 77918b772783 | rename only |  |
| predicate_correctness/state_tracker/p7_sample.py | predicate_correctness/base/state_tracker/p7_sample.py | 9b87983 | af72e4237dac | 6b8ae3477047 | import, move-pathtext |  |
| predicate_correctness/state_tracker/paths.py | predicate_correctness/base/state_tracker/paths.py | 9b87983 | 17f3478c7b78 | 5c9326357330 | depth, move-pathtext | move + two new explanatory comments (no logic) |
| predicate_correctness/state_tracker/predicate_types.py | predicate_correctness/base/state_tracker/predicate_types.py | 9b87983 | 07b27ee01749 | c4c6044e5ab8 | import, move-pathtext |  |
| predicate_correctness/state_tracker/replay.py | predicate_correctness/base/state_tracker/replay.py | 9b87983 | 6259af674649 | 1de14f65675d | import, move-pathtext |  |
| predicate_correctness/state_tracker/replay_check.py | predicate_correctness/base/state_tracker/replay_check.py | 9b87983 | 086e3288492b | 0e3df087aba0 | move-pathtext |  |
| predicate_correctness/state_tracker/run_lookups.py | predicate_correctness/base/state_tracker/run_lookups.py | 9b87983 | 77bbe676cc2c | ac537301641c | import, move-pathtext |  |
| predicate_correctness/state_tracker/state.py | predicate_correctness/base/state_tracker/state.py | 9b87983 | a61b7f6214c3 | bceb44f0d4c8 | move-pathtext |  |
| predicate_correctness/state_tracker/tau_copy.py | predicate_correctness/base/state_tracker/tau_copy.py | 9b87983 | 339bfc40d8af | 3f24c47350de | move-pathtext |  |
| predicate_correctness/state_tracker/tgr_to_aspm.py | predicate_correctness/base/state_tracker/tgr_to_aspm.py | 9b87983 | 47baead1369b | 47baead1369b | rename only |  |
| predicate_correctness/state_tracker/tool_table.json | predicate_correctness/base/state_tracker/tool_table.json | 9b87983 | e2631238ff5f | e2631238ff5f | rename only |  |
| predicate_correctness/state_tracker/type_counts.py | predicate_correctness/base/state_tracker/type_counts.py | 9b87983 | df4e37e3f6af | c03216b525d1 | import, move-pathtext |  |
| predicate_correctness/state_tracker/v3/__init__.py | predicate_correctness/v3/state_tracker/__init__.py | 9b87983 | 2c353fcfb3f8 | 9b234d2efad6 | move-pathtext |  |
| predicate_correctness/state_tracker/v3/code_helpers.py | predicate_correctness/v3/state_tracker/code_helpers.py | 9b87983 | 53f08edd0675 | 6eb05ae630b1 | import, move-pathtext |  |
| predicate_correctness/state_tracker/v3/facts_format_v3.py | predicate_correctness/v3/state_tracker/facts_format_v3.py | 9b87983 | c4de3e63502e | 6f12b709f4fa | import, move-pathtext |  |
| predicate_correctness/state_tracker/v3/facts_v3_airline.json | predicate_correctness/v3/state_tracker/facts_v3_airline.json | 9b87983 | c49deb8c4102 | c49deb8c4102 | rename only |  |
| predicate_correctness/state_tracker/v3/facts_v3_retail.json | predicate_correctness/v3/state_tracker/facts_v3_retail.json | 9b87983 | 0122a87da755 | 0122a87da755 | rename only |  |
| predicate_correctness/state_tracker/v3/frozen.py | predicate_correctness/v3/state_tracker/frozen.py | 9b87983 | d90e5db71eeb | 33f29d7929d9 | move-pathtext |  |
| predicate_correctness/state_tracker/v3/info_classes.py | predicate_correctness/v3/state_tracker/info_classes.py | 9b87983 | ba55362a818d | 7831abec6d9f | import |  |
| predicate_correctness/state_tracker/v3/message_view.py | predicate_correctness/v3/state_tracker/message_view.py | 9b87983 | 4d302a75b150 | f4c6d6a494c9 | import |  |
| predicate_correctness/state_tracker/v3/questions.py | predicate_correctness/v3/state_tracker/questions.py | 9b87983 | 0d43eb128272 | 8d6544155bd1 | import, move-pathtext |  |
| predicate_correctness/state_tracker/v3/questions_v3.json | predicate_correctness/v3/state_tracker/questions_v3.json | 9b87983 | 892b0ea5ace3 | 892b0ea5ace3 | rename only |  |
| predicate_correctness/state_tracker/v3/rule_table.py | predicate_correctness/v3/state_tracker/rule_table.py | 9b87983 | 6593aa658c42 | 25d180bd45ab | import, move-pathtext |  |
| predicate_correctness/state_tracker/v3/tool_check.py | predicate_correctness/v3/state_tracker/tool_check.py | 9b87983 | 493591328ad4 | f0d090bd1f3e | import, move-pathtext |  |
| docs/planning/tracker_v4/preregistration_v4.md | = | fc372b0 | 59b2dc2032db | 027db5cb90b7 | move-pathtext |  |

## b3_tasks.json: STOPPED (not touched)

Fresh build (v4.guard.run_online_v4.build_b3_tasks_doc, saved to scratchpad b3_tasks_rebuilt.json): 64 tasks, identical; only `written_by` differs ("guard/run_online_v3.py ..." -> "v3/guard/run_online_v3.py ..."). With the old written_by text the rebuild is byte-identical to the file. Not replaced: its sha 0394a99a... is pre-registered (docs/planning/tracker_v4/preregistration_v4.md, no-touch), pinned in run_online_v3.py, run_online_v4.py, audit_v4_online_recompute.py ("pre-registered"), 5 v4 tests, and recorded in 58 run/log files under output/. Same defect hits online_tasks.json (B2, 5f7b9b71...). Root cause: the written_by literal in run_online_v3.py/run_online_v4.py build_tasks_doc/build_b3_tasks_doc was path-swapped by e3c2dbb.


## V3_PINNED in v4/tests/test_v4_v3_untouched.py (+ test_v4_guard V3_GUARD_SHA256, test_v4_run_online): RE-PINNED (2026-12-07)

New baseline after the owner's decision ("we build from here"). 27 existing v3 files re-pinned (new sha = working tree after
steps 1-2 of the re-baseline); 8 unchanged (the json/md records); 34 pins dropped (files deleted in f0f7a24, none moved).
Old sha = the pinned bytes (found at 9b87983; for 5 scoring files changed by 099fdb7, found at fc372b0 = 9b87983 + home-path swap).

| stored path | new path | base | old sha | new sha | classes | note |
|---|---|---|---|---|---|---|
| predicate_correctness/fork/offline_v3.py | predicate_correctness/base/fork/offline_v3.py | 9b87983 | 7d2eec758bd0 | b576ad2ffe8e | import, move-pathtext |  |
| predicate_correctness/guard/direct_facts_v3.py | predicate_correctness/v3/guard/direct_facts_v3.py | 9b87983 | 3913e60019d0 | 4917212f559d | import, move-pathtext |  |
| predicate_correctness/guard/feedback_v3.py | predicate_correctness/v3/guard/feedback_v3.py | 9b87983 | d7c7085eaeb4 | 7a47764df9d3 | import, move-pathtext |  |
| predicate_correctness/guard/run_online_v3.py | predicate_correctness/v3/guard/run_online_v3.py | 9b87983 | 0daab01d99c4 | 27a22cc4a481 | import, move-pathtext, hand-checked | written_by literals restored to the 9b87983 text (step 1); remaining diff = imports + guard_input_files() folder list split into base/v3/v4 (same files) |
| predicate_correctness/guard/soft_stop_v3.py | predicate_correctness/v3/guard/soft_stop_v3.py | 9b87983 | f83a04b44c56 | 233e69814b74 | import, move-pathtext, hand-checked | "module" string in records + v2 path depth (hand-checked) |
| predicate_correctness/guard/tgr_tracker_v3.py | predicate_correctness/v3/guard/tgr_tracker_v3.py | 9b87983 | 3afdc3a5c0ab | 9c79d9b8d237 | import, move-pathtext, hand-checked | FROZEN_SHA256 keys moved + 11 hashes re-frozen (e148e32, table above) |
| predicate_correctness/scoring/v3_audit.py | predicate_correctness/v3/scoring/v3_audit.py | fc372b0 | e418902e213b | 06041c022025 | import, move-pathtext |  |
| predicate_correctness/scoring/v3_labels.py | predicate_correctness/v3/scoring/v3_labels.py | fc372b0 | 060a827a543d | 026233d19a9e | import, move-pathtext |  |
| predicate_correctness/scoring/v3_offline_eval.py | predicate_correctness/v3/scoring/v3_offline_eval.py | 9b87983 | d9483a7691b1 | 4edcdefa2577 | import, move-pathtext |  |
| predicate_correctness/scoring/v3_online_interim.py | predicate_correctness/v3/scoring/v3_online_interim.py | fc372b0 | a95d09893153 | 606cbe1f0ae1 | import, move-pathtext |  |
| predicate_correctness/scoring/v3_online_metrics.py | predicate_correctness/v3/scoring/v3_online_metrics.py | fc372b0 | daafa873bd8c | 694138e9bb03 | import, move-pathtext |  |
| predicate_correctness/scoring/v3_p12_offline.py | predicate_correctness/v3/scoring/v3_p12_offline.py | 9b87983 | 91785624b637 | 306bb4811b65 | import, move-pathtext |  |
| predicate_correctness/scoring/v3_p6_agreement.py | predicate_correctness/v3/scoring/v3_p6_agreement.py | fc372b0 | 9df0299653d5 | b83cff20f806 | import, move-pathtext |  |
| predicate_correctness/scoring/v3_p7_structure.py | predicate_correctness/v3/scoring/v3_p7_structure.py | 9b87983 | 8930a4d4f752 | 67ed93b03086 | import, move-pathtext |  |
| predicate_correctness/scoring/v3_p8_dryrun.py | predicate_correctness/v3/scoring/v3_p8_dryrun.py | 9b87983 | aa086928b8d9 | 0cc9fe08a018 | import, move-pathtext |  |
| predicate_correctness/scoring/v3_p9_run.py | predicate_correctness/v3/scoring/v3_p9_run.py | 9b87983 | e9f3f458f4a1 | 301276ab0c2e | import, move-pathtext |  |
| predicate_correctness/state_tracker/v3/__init__.py | predicate_correctness/v3/state_tracker/__init__.py | 9b87983 | 2c353fcfb3f8 | 9b234d2efad6 | move-pathtext |  |
| predicate_correctness/state_tracker/v3/code_helpers.py | predicate_correctness/v3/state_tracker/code_helpers.py | 9b87983 | 53f08edd0675 | 6eb05ae630b1 | import, move-pathtext |  |
| predicate_correctness/state_tracker/v3/facts_format_v3.py | predicate_correctness/v3/state_tracker/facts_format_v3.py | 9b87983 | c4de3e63502e | 6f12b709f4fa | import, move-pathtext |  |
| predicate_correctness/state_tracker/v3/frozen.py | predicate_correctness/v3/state_tracker/frozen.py | 9b87983 | d90e5db71eeb | adf0de797364 | move-pathtext, hand-checked | MANIFEST_SHA256 re-pinned to the rebuilt manifest (e148e32) |
| predicate_correctness/state_tracker/v3/info_classes.py | predicate_correctness/v3/state_tracker/info_classes.py | 9b87983 | ba55362a818d | 7831abec6d9f | import |  |
| predicate_correctness/state_tracker/v3/message_view.py | predicate_correctness/v3/state_tracker/message_view.py | 9b87983 | 4d302a75b150 | f4c6d6a494c9 | import |  |
| predicate_correctness/state_tracker/v3/questions.py | predicate_correctness/v3/state_tracker/questions.py | 9b87983 | 0d43eb128272 | 8d6544155bd1 | import, move-pathtext |  |
| predicate_correctness/state_tracker/v3/rule_table.py | predicate_correctness/v3/state_tracker/rule_table.py | 9b87983 | 6593aa658c42 | 25d180bd45ab | import, move-pathtext |  |
| predicate_correctness/state_tracker/v3/tool_check.py | predicate_correctness/v3/state_tracker/tool_check.py | 9b87983 | 493591328ad4 | f0d090bd1f3e | import, move-pathtext |  |
| predicate_correctness/tests/test_no_gold_import.py | predicate_correctness/v3/tests/test_no_gold_import.py | 9b87983 | b219333693d9 | a17516b9a613 | depth?, move-pathtext, hand-checked | NOT MECHANICAL (test only): e3c2dbb layout adaptation (is_scoring_module: base/v3/v4.scoring also banned = stricter; new self-test asserts); 210e2e8 dropped 3 asserts on files deleted in f0f7a24; step 2 narrow allowlists ALLOWED_TEXT / ALLOWED_GOLD_DATA + self-tests |
| predicate_correctness/tests/test_v3_message_view.py | predicate_correctness/v3/tests/test_v3_message_view.py | 9b87983 | 352a66cb95f8 | 1ade450c4711 | import, move-pathtext |  |
