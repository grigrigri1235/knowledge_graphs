# Subsystem: guard arm tracker_v5 and runner wiring

Category: Subsystems. Related: [pipeline](method-pipeline-stages.md), [live DB](sub-live-db.md), [runtime v5](sub-runtime-v5.md).

- Paths: committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/guard/arms.py, committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/guard/tracker.py, committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/runner/{answers,common,plan,run,run_files,tasks}.py (all modified, uncommitted). Tests: `tests/test_arm_v5.py`, `tests/test_session.py`.
- Purpose: arm `tracker_v5` reads `data/v5/<domain>/` (O.json or O0.json, rule_set.json, rule_table, facts.json, questions.json). v4 defaults unchanged.
- Logged 2026-12-18 (P9a, P9c): `common.SELECTABLE_ARMS` adds the arm, but `common.ARMS` and the soft-stop lists are unchanged, so no step plans it yet. The v5 answers hook (`make_v5_answers`) wraps the v4 metered backend. Suite reported at 985 tests, proof gates light PASS (P9a log).
- Not done: planning the arm in a step; the offline registry only lists v5 names on request.

## Session 2 changes (2026-12-18)
- Commit a3e01fb (logs 2-B3, 2-B1, 2-B2): SUPERSEDES the 2026-12-18 purpose line's implicit v4 reads. `build_v5_tracker` loads the v5 rule set and rule table, calls `FF.validate` with them and O's types, reads `<dir>/policy.txt` if present, and builds the state, block message and block memory from O. v4 defaults are unchanged. See [no v4 data](dec-no-v4-domain-data.md).
- Commit 9365db7 (review R3-5, R3-7, R3-8): the arm refuses an answers hook without `v5_doc is True`; it adds a problem for every v4 helper a fact calls that is not in the v5 scope; offline it uses an empty database only when the env package is absent (`state_source` "empty_db"), else "rebuilt".
- Tracker maps the call name to the rule atom via `rule_set["tool_originals"]` (log G2, FU9). Rule ids in files are digit strings, readable ids in `rule_ids` (log 2-C).
- End to end, 2026-12-18: `scripts/v5_e2e.py` drives the arm offline on saved conversations with the fake backend. Wave 1 found 6 bugs (log P10b); all closed by commit a3e01fb. Results: [stand-in results](res-standin-runs.md).
- Still true as logged 2026-12-18: the arm is not planned in any runner step; the `common.ARMS` list is unchanged.
