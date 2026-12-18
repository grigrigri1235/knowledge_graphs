# Subsystem: v4 expression language hooks (edited for v5)

Category: Subsystems. Related: [arithmetic](dec-arithmetic.md), [helpers](sub-helpers.md), [runtime v5](sub-runtime-v5.md).

- Paths: committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/facts/expr.py, committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/facts/fact_eval.py, committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/facts/helpers_db.py (all modified, uncommitted).
- Purpose: v4's restricted expression language. v5 edits: arithmetic operators; `HelperScope`, `scoped()` and `_active()` for per-context helper overlays; an `override` hook so a scope may replace `ask_first_yes` (P9b).
- Rule: no scope means exactly v4. Proof gates (`scripts/proof_gates.sh light`) were reported green on 2026-12-18 in the P9a log.

## Session 2 changes (2026-12-18)
- Commit a3e01fb: `fact_eval.py` sends every unary minus on a non-number through `arith("neg")` (type_error). Commit cbd4385: `expr.py` adds `min max abs round exists` and the operators `% // **`; a result that is not True/False gives problem `not_boolean` and the blocking value (v4 raised an error before). The None-comparison block was tried and reverted the same day. Details: [formula decision](dec-formula-language.md). The proof gates light stayed at baseline.
- Working tree, 2026-12-18: the field-name check lives in `extract/ontology.py`, not in these files.
