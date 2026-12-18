# Subsystem: draft format and validator

Category: Subsystems. Related: [Stage 1](sub-stage1.md), [exceptions in O](method-o-type-tree.md), [helpers](sub-helpers.md).

- Path: committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/extract/draft.py and `draft_schema.json`. Spec: `v5_architechture/rule_building/specs/draft_format.md`. Tests: `test_extract_draft.py` (read the spec's JSON examples).
- Purpose: the JSON one Stage 1 call returns for one chunk. Top keys: `no_rule_reason`, `rules`, `code_items`, `question_items`, `subtypes`, `helper_items`. `validate_draft` and `apply_draft` (grows O and the rule list, never mutates inputs).
- Logged 2026-12-18 (P6, F1b): conditions use v4 rule logic over boolean O names; added names are lower case; exceptions need `exception_of` plus `exception_subtype`, same action, no chains; a rule action may be any tool of O; `second` is required.

## Session 2 changes (2026-12-18)
- Commit 9365db7: `validate_draft` stubs an item whose bad skip has a `skip_value` equal to the blocking value (R2-2); `strip_runner_keys` removes runner-only keys from model answers; a rule action may be given by the tool's original name (R1-7).
- Working tree, 2026-12-18 (log D1): derived_from is stored as computed by code; a mismatch is a field warning, not a stub.
