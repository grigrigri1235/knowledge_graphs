# Subsystem: Stage 2 rules compiler

Category: Subsystems. Related: [Stage 2 facts](sub-stage2-facts.md), [exceptions](method-o-type-tree.md).

- Path: committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/extract/stage2_rules.py. Tests: `test_extract_stage2_rules.py`.
- Purpose: `apply_exceptions`, `compile_rules`, `write_rule_files`. Writes `rule_set.json` and `rule_table_<domain>.json` in v4's format.
- Logged 2026-12-18 (P8a): rules use the tool's original name; dispositions are rule, exception or no_rule; rule ids stay global (`C2.r1`); `rename_atoms` supports splits from the P11a fix.
