# Decision: arithmetic in the expression language

Category: Decisions. Related: [model-written helpers](dec-model-helpers.md), [sub: facts expr](sub-facts-expr.md).

- On 2026-12-18 (P1 log), a gap was logged: v4's language had no arithmetic, so a fare difference could not be an O item.
- On 2026-12-18, the user decided the expression language gets `+ - * /`. v4's `expr.py` is extended. v4 files never use them. Proof gates must stay green (`decisions.md`, "User decisions 2026-12-18"). The P1 gap is SUPERSEDED.
- Built the same day: numbers only. A None, text or bool operand, or divide by zero, raises TypeError and the fact takes its blocking value.
- Code: working tree, uncommitted, 2026-12-18: `predicate_correctness/tracker/facts/expr.py`, `predicate_correctness/tracker/facts/fact_eval.py`; test `predicate_correctness/tests/test_expr_arith.py`.
- Review, 2026-12-18 (finding 12, low): unary minus accepted any operand. `-True` gave -1 with no TypeError. Fix proposed, not logged as done.

- Update, 2026-12-18: the finding 12 line above is SUPERSEDED. Unary minus on a non-number gives type_error (commit a3e01fb, log 2-C). Also SUPERSEDED: the `% // **` rejection. On 2026-12-18 `% // **`, `min max abs round` and `exists` were added at the user's order, commit cbd4385 ([formula decision](dec-formula-language.md)).
