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
