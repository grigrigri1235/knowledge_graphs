# Subsystem: live DB state source

Category: Subsystems. Related: [live DB decision](dec-live-db.md), [arm v5](sub-arm-v5.md).

- Path: working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/state/live_db.py (new, untracked). Tests: part of the arm tests.
- Purpose: `live_source(domain)` and `bind(env)`. The guard reads `db_get` and `db_all` from the live env per thread. Offline, `offline_source()` returns None and the DB is rebuilt from the saved run.
