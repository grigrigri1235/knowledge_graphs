# Phase 1, Fable B (2026-12-18)

## Answers
- Q1. Keep v4's expression language as it is. Fix the prompt. Add at most `exists(x)` as sugar. No reshape, no full Python for code items.
- Q2. Missing is `None`. Reading into it stops the part, and the part takes the fact's blocking side. That path fails closed. An explicit test is `x is None` / `x is not None`, which already works.
- Q3. Both: the prompt's language section is generated from the checker's own tables, and a test runs the prompt's examples and a list of known bad habits through the checker.

## Reasons, Q1
- Layer 2 already is what the user asked for: logic, comparisons and arithmetic over O items. Read in expr.py (docstring, `_Validator`).
- The failure was a prompt gap, not a language gap. stage1.md line 49 says "literals" and `x.get(k)`. It never says "not Python", never bans `{}`, never says missing is handled.
- 14 of the 18 airline stubs compile once `or {}` is removed (5a, taken from the report). 2 need a table, which a helper can hold.
- Full Python for code items loses the access rewrite (`x[k]` -> `__sub`, `x.get` -> `__get`, fact_eval.py 365-395). That rewrite is what tells a missing argument, a missing object and a missing field apart. Without it, fail closed is gone.
- A reshape means a new parser, a new evaluator and new tests, for no new power. expr.py is shared with v4, so any change must only add.
- No fix loop means every rejected item is an always-block stub. So the reject rate matters as much as the meaning. The prompt fix is the cheapest cut in rejects.
- Limit of the evidence: the stand-in is Sonnet, not the real Stage 1 model. Do not design around `or {}` alone. State the whole allowed list.

## Reasons, Q2
- Is `{}` a "not"? No. `{}` means "pretend an empty record exists". Then `(db(..) or {}).get('m') != 'gold'` is true for a user that does not exist. If true is the allowing side, that fails open.
- The engine's way is safer. `_get` / `_sub` on None raise MissingObject. The whole part stops, whatever NOTs are inside it. `set_if_nonexistent` (stage2_facts.py 427-440) then gives the value that blocks, with the sign flipped for a negated part. Read in code.
- Run by me, both validators: `db('user', args['user_id']) is None`, `... is not None`, `db(..).get('k') is None` all pass. `or {}` and `.get(k, {})` fail with "Dict is not allowed".
- So the coordinator's "possible gap" is not a gap. `exists(x)` would be sugar for `x is not None`. Add it only because a model may reach for it. It must be additive and v5-only in the prompt.
- Residual holes, same kind as `{}`: `x is None or ...`, `(x or [])` (passes the checker, run by me), `.get(k, <constant>)`. Each lets the writer pick the value for missing. Prompt rule: use them only when the policy sentence itself says what happens when the thing is missing.
- Not checked: what a bare O name (a db_field item) gives when its row is missing on the v5 path. Not checked: whether `None == 'x'` is False or a type_error in the engine.

## Reasons, Q3
- The checker has the facts as tables: `FUNCTIONS`, `_CMP_OPS`, `_ARITH_BIN`, the helper builtins and limits in helpers.py. The prompt is a template with placeholders. Add `{{EXPR_LANGUAGE}}` and `{{HELPER_RULES}}`, filled from those tables.
- Tables cannot say everything (for example "no dict display" is a fall-through, not a table row). So keep a short hand-written "not allowed" list next to the tables in code, and generate from it too.
- The test: (a) every example expression in the prompt validates; (b) each listed bad habit is rejected, and its text is in the prompt; (c) each helper limit in helpers.py is named in the prompt. A new limit without prompt text then fails the test. That would have caught both wave 5 causes.

## Where I differ from the coordinator's plan
- `exists(...)` is optional sugar, not a missing feature.
- The prompt must also name the list-shaped holes (`or []`, `.get(k, default)`, `is None or`), not only `{}`.
- Generated section plus test, not a test alone.

## Risk note on the number cap (decided, not debated)
- With no cap and `**` allowed, a helper such as `10 ** 10 ** 8` or `range(10 ** 12)` can hang the guard. A run-time limit per helper call would cover it. Not checked whether one exists.
