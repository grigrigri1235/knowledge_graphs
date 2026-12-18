# Subsystem: live DB state source

Category: Subsystems. Related: [live DB decision](dec-live-db.md), [arm v5](sub-arm-v5.md).

- Path: committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/state/live_db.py (new in session 1). Tests: part of the arm tests.
- Purpose: `live_source(domain)` and `bind(env)`. The guard reads `db_get` and `db_all` from the live env per thread. Offline, `offline_source()` returns None and the DB is rebuilt from the saved run.

## Session 2 changes (2026-12-18)
- Commit a3e01fb (log 2-B1): SUPERSEDES the review note that live reads use `data/tool_table.json` (finding 6). `LiveState`, `NoReplayTracker`, `build_live_state` and `live_source` take kinds, spec and today from O (`kinds_from_o`, `spec_from_o`). `changes_db` = the tool's `writes` flag. With O given, no table or policy file is read.
- Still true as logged 2026-12-18: the live-DB path has no end-to-end coverage. Offline replay rebuilds the DB from the saved run (`study/1_e2e_result.md`, repeated in `study/5d_standin_run2_e2e.md`).
- v4 rerun with the live DB: not done as of 2026-12-18.
