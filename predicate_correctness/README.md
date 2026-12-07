# predicate_correctness: code map

The code is grouped by version (2026-11 reorg). v4 is the current method; it imports
much of v3 and of base.

| folder | what is in it |
|---|---|
| `base/guard/` | eval v2 guard `tgr_tracker.py`, runner wrapper `run_online.py`, `runner_path.py`, `soft_stop.py`, `write_guard.py`, `offline.py` |
| `base/state_tracker/` | database replay, state, lookups (`lookups_*.json`, `tool_table.json`), `paths.py` (folders of the copies and of `output/`) |
| `base/fork/` | offline replay base (`offline_v3.py`, `points_tgr.py`, `rebuild*.py`) used by the v3 and v4 offline checks |
| `base/tests/` | `check_copies.py` (checks the `from_shieldagent/` copies against `SHA256SUMS`) |
| `v3/guard/` | tracker v3: `tgr_tracker_v3.py`, `direct_facts_v3.py`, `feedback_v3.py`, `run_online_v3.py`, `soft_stop_v3.py` |
| `v3/state_tracker/` | v3 facts (`facts_v3_*.json`, `facts_format_v3.py`), questions, message view, rule table, frozen manifest check |
| `v3/scoring/` | `v3_*.py` offline scorers (v4 imports several) |
| `v3/scripts/` | old v3 session scripts, archive copies (see its `README.md`) |
| `v3/tests/` | `test_v3_message_view.py`, `test_no_gold_import.py` |
| `v4/guard/` | tracker v4: `tgr_tracker_v4.py` (the guard), `run_online_v4.py` (the live runner), `soft_stop_v4.py`, `direct_facts_v4.py`, `feedback_v4.py` |
| `v4/state_tracker/` | v4 facts (`facts_v4_*.json`), the 12 questions (`questions_v4.json`, `questions_v4.py`), listing and helpers |
| `v4/scoring/` | `v4_*.py` / `v4_*.sh`: online metrics, report, diagnosis, freeze, offline eval, dev check, after-run chain |
| `v4/scripts/` | `v4_*` run helpers (dry runs, identity check, test runner, overlay merge), `v4_cases_gen/`, `build_questions_A4.py` |
| `v4/tests/` | `test_v4_*.py`, `audit_v4_online_recompute.py`, `fixtures_v4/` |
| `from_shieldagent/` | the partner's code and data, copied, never edited |
| `output/` | results and inputs of the runs |

## Main v4 entry points
- `v4/guard/run_online_v4.py`: the live runner (steps B1v4, B2v4, B3v4, Hv4).
- `v4/guard/tgr_tracker_v4.py`: the v4 guard (TGR rules, facts set by code + tiny questions).
- `v4/state_tracker/`: the v4 fact files and questions.
- `v4/scoring/`: metrics (`v4_online_metrics.py`), report (`v4_report.py`), freeze (`v4_freeze.py`).

## How to run a module
Always from this folder, as a module (the package names start at `base`, `v3`, `v4`):
```bash
cd predicate_correctness && python -B -m v4.guard.run_online_v4 new-id --step B2v4 > output/logs/new_id.txt 2>&1
cd predicate_correctness && python -B -m v4.scoring.v4_freeze --check > output/logs/v4_freeze_check.txt 2>&1
cd predicate_correctness && python -B -m unittest v4.tests.test_v4_questions > output/logs/t.txt 2>&1
```
All v4 tests: `bash v4/scripts/v4_run_tests_parallel.sh 'v4/tests/test_v4_*.py'`.

## Note
The reorg changed file paths and import lines, so the sha256 manifests in `output/` (`output/eval_v4/v4_freeze.json`,
`output/eval_v3/manifest_eval_v2_data.sha256`) no longer match the code: rebuild them before a run that checks them.
