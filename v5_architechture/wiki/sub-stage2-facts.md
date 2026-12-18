# Subsystem: Stage 2 facts and questions compiler

Category: Subsystems. Related: [Stage 2 rules](sub-stage2-rules.md), [runtime v5](sub-runtime-v5.md), [review gaps](prob-review-gaps.md).

- Path: working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/extract/stage2_facts.py. Tests: `test_extract_stage2_facts.py`.
- Purpose: `compile_facts`, `fill_from_rule_table`, `check`, `write_files`. Writes `facts.json` and `questions.json` and runs v4's validators.
- Logged 2026-12-18 (P8b, p11a F1, F2): one fact per used boolean name; non-code facts get a question part plus an optional skip part; a fact bound differently per action is split as `<name>__at_<action>`; a fact with both blocking values gets a `__bv_true` twin. The questions file copies v4's system 2 including its `missing` field (open).
