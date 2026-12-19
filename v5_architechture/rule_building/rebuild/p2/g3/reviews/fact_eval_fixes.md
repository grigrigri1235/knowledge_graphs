# fact_eval fixes (review 1), file predicate_correctness/v5/fact_eval.py
1. PaidCallRefused kept through formula.evaluate: `_Run.refused` :156, set :189, re-raised :248 (code item) and :494 (code part).
2. Scope.from_o failure -> FactBookError: ~:288.
3. Strict bool: `_strict_bool` :142; used :343, :360 (if_nonexistent), :374, :394, :540.
4. `getattr(e, "key", e)` for AnswerPending/StaleAnswer: ~:565-567.
5. `windows_done = True` before `ctx.windows()`: :558.
Pytest: 209 passed (not 210), $0 guard 0 refused.
