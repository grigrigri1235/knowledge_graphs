# Phase 2, Fable A (2026-12-18)

## Confirmed by the rundown
1. Layer 1 has only names and AND/OR/NOT. Layer 2 already does the comparing and arithmetic. So the user's shape is what exists. The failure was the silent prompt (rundown box 4).
2. A read into a missing record gives the blocking value. `x is None` / `is not None` is the only explicit test. There is no `exists()`, no `if/else`, no `min/max`. All as in my p1.
3. Drift is wider than I listed: the prompt omits `.get(k,d)`, `shown`, `in`, `is`, list displays, the stub outcome (it says "dropped") and the 4000-character / 600-node helper limits. The expr.py docstring still carries v2 text (`None`, `if_missing`). So three copies, all out of step.

## Changed or new
4. New hole: a definition whose final value is not True/False raises `FactEvalError`. Example: `db(..) and db(..)['n'] > 1` with no record gives None. The validator passes it. How the guard treats the raise is not checked. This is the next Python habit after `or {}`. A model told "no `{}`" will likely write `x and x[...]`. So `exists(x)` plus the prompt line "do not guard a read, a missing record is handled" matters more than I said. And a non-boolean result must end in the blocking value, not a raise.
5. New quiet default: `.get(k, d)` is legal, with a list default too. On an existing record with an absent key it returns `d`, a real answer, where `x[k]` gives `missing_field` and blocks. It is narrower than `or {}` (missing field, not missing record). v4 uses the language, so do not ban it. The prompt should say: use `x[k]` unless the policy itself names a default.
6. My p1 point 7 (`None == 'x'` gives a plain False) is still open. The rundown only ran `>` and `+` on None. It needs a test before the meeting relies on it.
7. My p1 point 7b is half answered: a helper gets copies and never sees the database, and its errors block. But the rundown does not say a None record cannot be passed in. Still to check.
8. `% // **` are rejected in code items. I missed that. Add `%` and `//` with the same None and zero rules as `/`. Leave `**` out of code items.
9. Cap removal: the 600-node limit bounds helper size, not run time. My run-time budget risk stands.

## Updated answers
- Q1. Same as p1: keep v4's language, fix the prompt, add `exists(x)`, `a if c else b`, `min max abs round`, now also `% //`. No dict, no full Python in code items.
- Q2. Same core: implicit missing gives the blocking value; explicit test is `exists(x)` (= `is not None`). Added: a non-True/False result gives the blocking value at run time and is rejected at build where it can be seen; `.get(k,d)` is for policy-named defaults only; test `None == x` and None passed to a helper.
- Q3. Same: one spec table drives checker, generated prompt section and the docstring; a test runs good and banned examples. Added: the table also holds size limits and the failure outcome (always-block stub), and the banned list gains `x and x[k]`. Keep the stub-rate gate.
