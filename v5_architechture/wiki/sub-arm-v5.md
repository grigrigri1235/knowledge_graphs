# Subsystem: guard arm tracker_v5 and runner wiring

Category: Subsystems. Related: [pipeline](method-pipeline-stages.md), [live DB](sub-live-db.md), [runtime v5](sub-runtime-v5.md).

- Paths: working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/guard/arms.py, working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/guard/tracker.py, working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/runner/{answers,common,plan,run,run_files,tasks}.py (all modified, uncommitted). Tests: `tests/test_arm_v5.py`, `tests/test_session.py`.
- Purpose: arm `tracker_v5` reads `data/v5/<domain>/` (O.json or O0.json, rule_set.json, rule_table, facts.json, questions.json). v4 defaults unchanged.
- Logged 2026-12-18 (P9a, P9c): `common.SELECTABLE_ARMS` adds the arm, but `common.ARMS` and the soft-stop lists are unchanged, so no step plans it yet. The v5 answers hook (`make_v5_answers`) wraps the v4 metered backend. Suite reported at 985 tests, proof gates light PASS (P9a log).
- Not done: planning the arm in a step; the offline registry only lists v5 names on request.
