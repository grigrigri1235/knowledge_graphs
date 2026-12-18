# Subsystem: language spec generator

Category: Subsystems. Related: [prompt drift problem](prob-prompt-checker-drift.md), [formula decision](dec-formula-language.md), [stage 1](sub-stage1.md), [facts expr](sub-facts-expr.md).

- Path: commit cbd4385, repo code_projects, branch v5-extract: `predicate_correctness/tracker/extract/language_spec.py`. Tests: `tests/test_language_spec.py` (19 in cbd4385; one more added after, 20 reported in working tree 2026-12-18).
- Built 2026-12-18 (log B3): `generate()` and `block()` render the code-item language section and the helper limits of the Stage 1 prompt from the checker's own tables: `FUNCTIONS`, `VALUES`, comparison and boolean operators, arithmetic symbols (`expr.py`) and the helper allow and deny lists and size limits (`helpers.py`).
- In `prompts/stage1.md` the old "Code items" and "Helper items" sections became the block between `<!-- language-spec:begin ... -->` and `<!-- language-spec:end -->`. The markers are sent to the model. Hand lines for `derived_from` and `value_type` stay outside the block.
- The text says: not Python, one expression, the full allowed list, read a missing record with `x['k']` (engine gives the blocking value), `exists` or `is None` only when the policy speaks about absence, a failing definition becomes an always-block stub, bigger things go in a helper.
- The test fails when the block in `stage1.md` differs from the generator, when a good example stops validating, when a banned habit is accepted, or when a checker limit is missing from the text. A limit change shows up (a test patches `MAX_LINES`).
- Changed 2026-12-18 (log B5): a paragraph "Field names must be real" replaced the None-compare sentence. It says a missing field is plain None, a field name that is not on the O type makes the item a stub, `<` and arithmetic on None fail.
