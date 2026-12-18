# Subsystem: v4 expression language hooks (edited for v5)

Category: Subsystems. Related: [arithmetic](dec-arithmetic.md), [helpers](sub-helpers.md), [runtime v5](sub-runtime-v5.md).

- Paths: working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/facts/expr.py, working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/facts/fact_eval.py, working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/facts/helpers_db.py (all modified, uncommitted).
- Purpose: v4's restricted expression language. v5 edits: arithmetic operators; `HelperScope`, `scoped()` and `_active()` for per-context helper overlays; an `override` hook so a scope may replace `ask_first_yes` (P9b).
- Rule: no scope means exactly v4. Proof gates (`scripts/proof_gates.sh light`) were reported green on 2026-12-18 in the P9a log.
