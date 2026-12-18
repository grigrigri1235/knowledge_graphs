# Phase 1, Fable A (2026-12-18)

## Answers
- Q1. Keep v4's expression language as the core. Add a few total, safe pieces (`exists(x)`, `min max abs round`, `a if c else b`). Do not allow `{}` and do not make code items full Python. Fix the prompt.
- Q2. "Does not exist" stays implicit by default: reading into a missing record gives the part its `if_nonexistent` value, which is already the blocking side. An explicit test is `exists(x)` (same as `x is not None`, which works today). `or {}` must stay banned, because it fails open.
- Q3. One spec table in code drives both the checker and a generated prompt section. A test runs the prompt's own examples through the checker.

## Reasons
Q1
1. The language already is "layer 1 plus arithmetic and comparisons over O items". The user's shape is what we have. The run failed on what the prompt left out, not on what the language cannot say. 5a expects 14 of 18 airline stubs to compile once `or {}` is removed (not run).
2. Full Python for code items loses the main safety feature. fact_eval rewrites every `x[k]` and `x.get(k)` so it can tell three cases apart: missing argument, nonexistent object, missing field. Each has its own fail-closed value. Free Python cannot be rewritten that way. Helpers are different: they cannot call `db(...)`. But see reason 7b.
3. Real gaps, checked by running `expr.validate`: no `min/max/abs/round`, no `a if c else b`, no lookup table. The 2 nonfree_baggages items wanted a table. A table belongs in a helper (dict is allowed there), or an if-chain once `if/else` exists. These additions are general, not domain tuning.
4. v4 is safe: additions only widen what validates. v4 fact files use none of them. Same pattern as the `+ - * /` added for v5.

Q2
5. `{}` is not "not". It is a default value. `(db('user', id) or {}).get('membership') == 'gold'` turns a missing user into `None == 'gold'`, which is False. That False is a real answer, not the blocking value. If the rule uses the item under NOT, or False is the allowing side, the guard lets the step through. So the ban is a fail-closed feature. Allowing `{}` to be kind to the model would reopen this hole. Checked by reading: `set_if_nonexistent` (stage2_facts.py:427) picks the value per part and per polarity; `or {}` skips it.
6. Explicit existence already works: `db('user', id) is not None` and `x.get(k) is None` validate today (ran `validate` only, not the evaluator). The doc says "an expression may also test None itself". So `exists(x)` is only a clearer name. Worth adding because a model that is told "use exists(x)" stops inventing `or {}`.
7. Fail-closed direction: implicit missing -> blocking value (never a fixed False). Explicit `exists(x)` -> a real True/False the policy asked for. Catch (likely, from reading the rewriter; not run: comparisons are not rewritten, only `[]`, `.get` and arithmetic are): `None < 5` is a type_error -> blocking value, but `None == 'x'` is plain False. So a None compared with `==` likely gives a real False, not the blocking value. Not checked how a bare O name resolves when its record is missing. Worth a test.
7b. Second fail-open path, in helpers (read helpers.py:259-263 and fact_eval `_run_part`): a code item may pass `db('user', id)` into a helper. The None reaches the helper body. Dicts are legal there, so `(user or {}).get(...)` returns a real value. A crash is fine (any helper error -> type_error -> blocking value); a quiet default is not. Fix to propose: a None record passed to a helper gives the part its `if_nonexistent` value before the helper runs. Tables in helpers (reason 3) stay fine, since they take plain values.
8. "User has no saved payment method" is usually an empty list on an existing user, `len(...) == 0`. That is not a missing record. The prompt should say so, or models will mix the two.

Q3
9. Today the language lives in three places: the validator code, the expr.py docstring, and one sentence in stage1.md (line 49). The helper rules live in helpers.py and stage1.md lines 50-61. The cap was in one and not the other. Hand-kept copies drift.
10. Fix: one data table per language (names, operators, node kinds, limits, and for each a good example and a banned example with the reason). The validator reads it. `build_prompt()` fills `{{EXPR_LANGUAGE}}` and `{{HELPER_RULES}}` from it. Banned examples must include the Python habits seen in 5a (`or {}`, `.get(k, {})`, dict table, `.items()`).
11. Test: every good example validates; every banned example is rejected with the stated reason; every validator rejection message has a row in the table. A new limit with no table row fails the test.
12. Add a build gate, not a fix loop: report the stub rate per domain and fail the stand-in run above a threshold. The wave-5 run "passed" 5 of 5 criteria while no block came from a real rule alone (5b: 14 stub-only, 1 mixed, 0 real-only). The error text of a dropped item should also name the allowed form, for the logs.

## Risks to note
- Number cap deleted (decided). Then `10**10**8` or `range(10**12)` in a helper can hang the build or the guard. Needs a run-time limit (time or step budget) that ends in the blocking value. grep finds no timeout or step budget in helpers.py.
- Stand-in is Sonnet scripted, not the real Stage 1 model (5a "Not checked"). A real model may write other habits. So the banned-example list should come from the validator's reject log, and grow.
- `if/else` and `min/max` add evaluator surface. Each needs the same None and type rules as `arith()`.
