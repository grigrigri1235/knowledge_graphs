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
