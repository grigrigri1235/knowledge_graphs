# Phase 3, Fable A: the meeting (2026-12-18)
## Agreements (all three)
1. Keep v4's expression language. No reshape, no full Python in code items, no dict. It already is "layer 1 plus comparisons and arithmetic". The run failed on a silent prompt.
2. Default for missing: read the field with `x['k']`. The engine gives the blocking value. Tables go in helpers.
3. Non-True/False result: on the v5 path the part takes the blocking value by design, with a problem logged. Today it blocks only through the guard's catch-all, and the whole fact is lost (Fable B, read in code, not run).
4. Q3: generate the prompt's language and helper sections from the checker's tables. Never from the stale docstring. Add a test.
## Where I changed my mind
5. I drop `if/else`, `min max abs round`, `% //`. Opus and Fable B are right. No stub in the run needed them: 14 of 18 only needed `or {}` removed, and 2 needed a table. Each piece adds evaluator surface that needs its own None rules. `if/else` also lets the writer pick both sides (Fable B). A helper covers all of them. Add one later only if the rerun's reject log asks for it.
6. `None == 'x'` is a plain False (Fable B, grep, not run). I no longer want to change `==`: that would touch v4. Teaching `x['k']` closes the common case. Pin the behaviour with a test.
## Where I push back
7. Opus says `exists(x)` is not needed. I keep it, with Fable B. It adds no power, it is an alias for `is not None`. But a model that is given a name for the test stops writing `x and x[k]`, which is the habit that replaces `or {}`. Cost: one row in FUNCTIONS, additive, v4 untouched. If Opus holds, `is not None` alone is acceptable, since the prompt rule is what matters.
8. Quiet defaults (`.get(k)`, `.get(k, d)`, `x and ...`, `x or []`, `x is None or ...`): no ban in the checker, since v4 uses `.get(k, d)`. No rewrite, since it silently changes what the author wrote (Opus). Allow only when the policy sentence speaks of absence. This rule is not enforced, so the build report counts each use per domain.
9. None record passed into a helper: still open, nobody checked it. I ask for a v5-path rule: the part takes the blocking value before the helper runs. A policy about absence tests `exists(x)` outside the helper.
## Final recommendation
- Q1. Keep v4's language. Fix the prompt: not Python; the full allowed list; banned habits with reasons (`or {}`, `.get(k, {})`, dict table, `x and x[k]`, `if/else`); a failed item becomes an always-block stub. Add `exists(x)`. No other new syntax. v5 path only: non-True/False gives the blocking value.
- Q2. Missing is None. Implicit read blocks, and that is the default. Explicit test: `exists(x)` or `x is None`, only when the policy speaks of absence. Same rule for every default form. None into a helper blocks. All fail closed toward the blocking value, never a fixed False.
- Q3. One source: checker tables plus a hand-kept bad-habit list in code. The prompt sections are generated from it. Test: each good example validates and gives True/False on an empty DB; each bad habit is rejected and named in the prompt; each helper limit is named in the prompt. Report the stub rate per domain, and fail the stand-in run above a threshold.
- Risk note (cap removal is decided): a huge helper loop can freeze the guard, and a freeze is not fail closed. A per-call time limit that ends in the blocking value would close it. It counts no numbers. User's call.
