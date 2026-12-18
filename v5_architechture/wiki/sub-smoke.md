# Subsystem: smoke tests (fake LLM, $0)

Category: Subsystems. Related: [pipeline](method-pipeline-stages.md), [Stage 1](sub-stage1.md).

- Paths: working tree, uncommitted, 2026-12-18: predicate_correctness/scripts/v5_smoke.py; fixtures working tree, uncommitted, 2026-12-18: predicate_correctness/tests/fixtures/v5_smoke/<domain>/ (canned drafts); test `test_v5_smoke.py`.
- Result logged 2026-12-18 (P10a): airline 5 rules, 7 facts, 3 questions, 1 helper, 0 drops; retail 6 rules, 7 facts, 2 questions, 0 drops. v4 validators pass. No bug found in `tracker/extract/`.
- Not covered: skip/skip_value, `on_unclear=allow`, subtype with `test_item`, chains of exceptions.
- Contract points a runner must supply: tool list per name for `compile_facts`, and `policy` sentences for layer 0 names.
