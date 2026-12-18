# Phase 3 (meeting), Fable B (2026-12-18)
## Agreements (all three)
1. Keep v4's expression language. No reshape, no dict, no full Python in code items. The wave 5 failure was a prompt gap. Layer 2 already is "layer 1 plus comparisons and arithmetic".
2. Missing is None. Reading into it with `x['k']` gives the blocking value. That is the default to teach. `{}` is a stand-in record, not a "not".
3. A non-True/False result takes the blocking value by design on the v5 path, with a problem logged. Today it blocks only through the guard's catch-all, and the whole fact is lost.
4. Quiet defaults (`.get(k, d)`, `x and ...`, `x or []`, `is None or ...`): no ban, because v4 shares the checker. No silent rewrite (Opus p1 reason 8 is right: it changes what the author wrote). Prompt rule: use them only when the policy sentence says what missing means.
5. Q3: generated prompt sections plus a test. Tables go in a helper.
## Where I changed my mind
6. `% //` and `min max abs round`: Fable A is right, add them. They are total, and none lets the writer pick the value for missing. With no fix loop, each reject is an always-block stub. Each must get the same None and zero rules as `/` (None in, `type_error`, blocking value).
7. Do not reject bare `x and ...` at build (my p2 option, Fable A's p2). A build reject is an always-block stub. The run-time blocking value blocks only when the record is missing. So point 3 alone is the better fix.
## Disagreements
8. `exists(x)`, against Opus: add it. It costs one alias for `is not None`. It gives the prompt one named form to offer in place of `or {}` and bare `x and`. Opus already allows "a one-line alias", so this should be signable.
9. `a if c else b`, against Fable A: hold it. No wave 5 reject needed it; the 2 table items go to helpers. My p2 reason ("the writer picks both sides") was weak, since `and`/`or` can do the same. The real reason is evaluator surface with no evidence. Add it if the rerun's reject log shows it.
10. `None == 'x'`: it is plain Python, so `x.get('k') != 'gold'` is True on an absent key (read by grep, not run). Opus calls type checks low priority. I do not: this one passes quietly, it does not block. Test it first. Then, v5 path only, `==` / `!=` with a None operand gives the blocking value; `is None` stays the explicit test.
## Final recommendation
- Q1. Keep the language. Fix the prompt: not Python, the full allowed list, the bad-habit list, a failed item is an always-block stub. Add `exists(x)`, `% //`, `min max abs round`. Hold `if/else`. All additions only widen what validates, so v4 is unchanged.
- Q2. Default: read with `x['k']`, the engine blocks. Explicit: `exists(x)` or `x is None`, only when the policy speaks of absence; same rule for every quiet default. v5 path: non-bool result, None `==`, and a None record passed into a helper (Fable A 7b, confirm by a test first) each give the blocking value.
- Q3. One spec in code (the checker's tables, a hand-kept bad-habit list, limits, the stub outcome) fills `{{EXPR_LANGUAGE}}` and `{{HELPER_RULES}}` and replaces the stale docstring. Test: every prompt example validates and gives True/False on an empty DB; every bad habit is rejected and named in the prompt; every limit is named. Keep Fable A's stub-rate gate on the stand-in run. It is a report, not a fix loop.
- Risk note (cap removal is decided): a huge helper loop hangs the guard, and a hang is not fail closed. A per-call time limit that raises would close it. Not pushed. Still not checked: a bare db_field name whose row is missing.
