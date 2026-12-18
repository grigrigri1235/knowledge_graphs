# Subsystem: helpers (safety check and scoped loader)

Category: Subsystems. Related: [model-written helpers](dec-model-helpers.md), [arithmetic](dec-arithmetic.md), [facts expr](sub-facts-expr.md).

- Path: committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/extract/helpers.py. Tests: `test_extract_helpers.py`.
- Purpose: statically check LLM-written Python helpers, compile them once, and make them usable by v4's evaluator inside a scope (`helpers.bound(o)`) per thread and per check.
- Behaviour logged 2026-12-18: allow-list of names and builtins, deny list for attributes and frames, no clock or random, size limits, wrapper deep-copies args and turns any exception into TypeError (the blocking value).

## Session 2 changes (2026-12-18)
- Working at commit 9365db7: the check also capped int literals at 10**6, capped `range()` bounds and banned `**` (added in session 1, p11a F4).
- SUPERSEDED on 2026-12-18 by the user ("ridiculous"), built at commit cbd4385 (log L2): no cap on int literals or `range()` bounds, and `**` allowed. Imports, name and attribute rules, no `while`, size limits (4000 characters, 600 nodes) stay. The user accepted that a helper with a huge loop can freeze the guard. Review R2-9 (run time of a helper) stays not fixed. Details: [formula decision](dec-formula-language.md).
- The limits are now listed in the prompt from the checker ([language spec](sub-language-spec.md)).
