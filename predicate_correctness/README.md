# predicate_correctness: code map

One package, `tracker`, plus data, the partner's code, tests and scripts. Terms: [GLOSSARY.md](GLOSSARY.md).
Repo map: [../codebase_structure.md](../codebase_structure.md). Method and results: [../docs/reports/tracker_v4_report.md](../docs/reports/tracker_v4_report.md).

## Map
| folder | what is in it |
|---|---|
| `tracker/env.py` | the one place for paths (`ROOT`, `DATA`, `OUTPUT`, `VENDOR`), `data()`, `out()`, `setup_imports("tgr"\|"tau")`, `python()` |
| `tracker/facts/` | the fact engine: `fact_eval` (registry, `CheckContext`, evaluate), `fact_file` (load, validate), `expr`, fact helpers (`helpers_db`, `helpers_code`, `helpers_go_ahead`), `info_classes`, `predicate_types`, `tool_check`, `rule_table` |
| `tracker/view/` | the conversation as typed messages: `message_view`, `text_forms`, `listing` |
| `tracker/questions/` | the 12 tiny questions: `questions`, `answer_backends`, `answer_stores`, `call_text` |
| `tracker/guard/` | the guard: `tracker` (one class), `session` (guard session), `arms` (arm registry), `fact_pass`, `block_memory`, `record`, `block_message`, `frozen_tgr` (Rules + Judge), `direct`, `data_manifest` |
| `tracker/state/` | database replay and state: `replay`, `state`, `tau_copy`, `load_steps`, `type_counts` |
| `tracker/runner/` | the live runner: `cli`, `run`, `plan`, `tasks`, `gates`, `safety`, `answers`, `pool`, `locks`, `sandbox`, `meters`, `run_files`, `soft_stop`, `judge_router`, `write_guard`. `run_online_v4.py` is the entry shim (the name is a process mark stored in run.json) |
| `tracker/scoring/online/` | score the live runs: `metrics`, `interim`, `diagnosis`, `report`, `b1_summary` |
| `tracker/scoring/offline/` | score saved conversations: `offline_eval`, `dev_check`, `message_check`, `cases`, `labels`, `walk`, `decision_audit` |
| `tracker/scoring/analysis/` | one-off checks: `form_check`, `dev_answers`, `audit_online_recompute` |
| `data/` | rules, rule tables, fact files, questions, lookups, policies, splits, tasks, `manifests/`; `partner_runs/` (not in git) |
| `vendor/tgr/` | the partner's TGR code, never edited; an import root (`env.setup_imports("tgr")`) |
| `tests/` | `test_*.py`, `fixtures/` |
| `scripts/` | `proof_gates.sh`, `run_tests_parallel.sh`, `dry_all.sh`, `after_run.sh`, `v4_interim.sh` |
| `output/` | results and inputs of the runs (folder names `eval_v2`, `eval_v3`, `eval_v4` stay) |

The v3 half of some modules is still live: old runs and the offline scorers read v3 data (`data/facts/facts_v3_*.json`,
`questions_v3.json`). Code names have no version suffix, but strings in data keep them (arm ids, `B2v4`, row keys).

## Set up (once)
```bash
~/venvs/tau-bench/bin/pip install -e predicate_correctness --no-deps
```
`tracker` is then importable from any folder. Without the install, run from `predicate_correctness/`.
The Python is `~/venvs/tau-bench/bin/python`. Scripts take another one from `TRACKER_PY`.

## Run a module
As a module, never as a file. Send output to a file under `output/logs/`.
```bash
cd predicate_correctness
PY=~/venvs/tau-bench/bin/python
$PY -B -m tracker.runner.run_online_v4 run --step B2v4 --run-id <id> --shard 0/6 --dry-run   # plan only, $0
$PY -B -m tracker.scoring.offline.offline_eval --backend standin --workers 8 --out-dir /tmp/x   # $0
$PY -B -m tracker.scoring.online.metrics run --run-dir output/eval_v4/<step>/<id> --out m.json --out-md m.md
```
Paid steps (`--backend real`, a live `run`) need the user's approval words and `--i-am-the-main-chat`; the runner
refuses without them. Never run one without approval.

## Tests and gates
```bash
cd predicate_correctness
$PY -B -m unittest tests.test_guard                   # one module
bash scripts/run_tests_parallel.sh                    # all tests/test_*.py, 8 at a time; prints the summary path
bash scripts/proof_gates.sh light                     # tests + offline row hashes vs baseline, ~4 min
bash scripts/proof_gates.sh full                      # + message check, metrics, dry runs, ~15 min
```
The gates compare against `output/refactor_baseline/` and run no paid call. A change that moves a row hash,
a metric or a dry-run plan is a change of behaviour: stop and look.
Dry runs of every live step: `bash scripts/dry_all.sh`. After a live run: `scripts/after_run.sh`; halfway
watcher: `scripts/v4_interim.sh`.

## Notes
- Imports of the partner's code go through `tracker.env.setup_imports("tgr")`, called lazily. The partner code builds an
  Azure client on import of its `utility` module.
- No code hashes or freeze files. Only `data/manifests/eval_v2_data.sha256` (data of the old runs) is checked.
- The no-gold tests scan the code and data folders; the partner's gold and the 66 test tasks must never enter.
- Reorg history: `../docs/planning/reorg_2026_12/progress.md`.
