# Subsystem: Stage 2 facts and questions compiler

Category: Subsystems. Related: [Stage 2 rules](sub-stage2-rules.md), [runtime v5](sub-runtime-v5.md), [review gaps](prob-review-gaps.md).

- Path: committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/extract/stage2_facts.py. Tests: `test_extract_stage2_facts.py`.
- Purpose: `compile_facts`, `fill_from_rule_table`, `check`, `write_files`. Writes `facts.json` and `questions.json` and runs v4's validators.
- Logged 2026-12-18 (P8b, p11a F1, F2): one fact per used boolean name; non-code facts get a question part plus an optional skip part; a fact bound differently per action is split as `<name>__at_<action>`; a fact with both blocking values gets a `__bv_true` twin. The questions file copies v4's system 2 including its `missing` field (open).

## Session 2 changes (2026-12-18)
- Commit a3e01fb (logs 2-B5, F4): questions store `allow`; `set_if_nonexistent` gives each part the if_nonexistent that yields the blocking value (R2-1, R3-1, the largest fail-open finding); `refresh_questions` recomputes `facts` and `allow` after splits; an unbindable fact is a stub with a warning instead of an exception. Rule files use digit-string ids with readable ids in `rule_ids`. Callers must call `refresh_questions` before `check` (the smoke script does).
