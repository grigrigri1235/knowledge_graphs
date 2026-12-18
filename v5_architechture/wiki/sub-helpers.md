# Subsystem: helpers (safety check and scoped loader)

Category: Subsystems. Related: [model-written helpers](dec-model-helpers.md), [arithmetic](dec-arithmetic.md), [facts expr](sub-facts-expr.md).

- Path: working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/extract/helpers.py. Tests: `test_extract_helpers.py`.
- Purpose: statically check LLM-written Python helpers, compile them once, and make them usable by v4's evaluator inside a scope (`helpers.bound(o)`) per thread and per check.
- Behaviour logged 2026-12-18: allow-list of names and builtins, deny list for attributes and frames, no clock or random, size limits, wrapper deep-copies args and turns any exception into TypeError (the blocking value).
