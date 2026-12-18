# Phase 2, Fable B (2026-12-18)
## Confirmed by the rundown
- Layer 2 already is logic, comparisons and arithmetic over O items. Layer 1 is names and AND/OR/NOT only. So "layer 1 plus arithmetic" describes what exists.
- Reading into a missing record gives the fact's blocking value. `x is None` / `is not None` is the explicit test. `exists()` is not in the function list. All as in my phase 1.
- The list-shaped holes are real: list displays and `.get(k, d)` pass the checker.
## Changed or new
- New hole 1: a part whose final value is not True/False raises `FactEvalError` (fe:781-783). `db(..) and db(..)['n'] > 1` with no record gives None and raises. The validator passes it. The guard's `_run` (guard/tracker.py:358-371) catches any Exception and gives the fact its blocking value as a counted `fact_error`. So it blocks, but through a catch-all, with the whole fact lost and not the one part. Read in code, not run. Not checked: other callers of the evaluator.
- This is the Python habit that replaces `or {}` once `{}` is banned. So a prompt ban alone turns a stub at build time into a fact error at run time. Better: on the v5 path a non-True/False part takes the blocking value by design (small, additive), or the checker rejects a bare record as an `and`/`or` operand.
- New hole 2: on a record that exists, `x['q']` on an absent key blocks (`missing_field`), but `x.get('q')` gives None with no problem logged. `None != 'gold'` is then True: fact_eval.py has no rewrite for comparisons, so it is plain Python `!=` (grep, not run on the evaluator). So `.get` is a quiet way to pick the value for missing. The prompt should teach `x['k']` as the default and keep `.get` for fields the policy calls optional.
- My open point "is `None == 'x'` a type_error" is answered: no. `==` / `!=` are plain; only `<`, `>` and arithmetic on None give `type_error`.
- `exists(x)` moves from "optional sugar" to "add it". Reason: it returns a real True/False. `x is not None` does too, but models reach for bare `x and ...`, which is hole 1.
- No `if/else` (IfExp rejected) is a likely next reject source. Keep it rejected: it lets the writer pick both sides. Name it in the bad-habit list, and point tables and branches to helpers.
- The prompt drift is wider than I listed: `.get(k,d)`, `shown`, `in`, `is`, list displays are unnamed; "a failed part is dropped" is wrong (it becomes an always-block stub); helper size limits (4000 chars, 600 nodes) are code-only. The expr.py docstring is stale (v2 text). So generate from the tables, never from the docstring.
- Still not checked: what a bare db_field name gives when its row is missing on the v5 path.
## Updated answers
- Q1. Keep v4's expression language, no reshape, no full Python. Fix the prompt. Add `exists(x)` (additive). On the v5 path, make a non-True/False result take the blocking value instead of raising.
- Q2. Missing is None. Reading into it with `x['k']` blocks, and that is the default to teach. Explicit test: `exists(x)` or `x is None`. `x and ...`, `x or []`, `.get(k)`, `.get(k, d)` each let the writer pick the value for missing: allowed only when the policy sentence says what missing means. The non-boolean raise fails closed only through the guard's catch-all.
- Q3. Unchanged, wider scope: language and helper sections generated from the checker's tables plus a hand-kept bad-habit list in code; a test that every prompt example validates and evaluates to True/False with a record missing, every bad habit is rejected and named in the prompt, and every helper limit in helpers.py is named in the prompt.
