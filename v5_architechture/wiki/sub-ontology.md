# Subsystem: ontology (O format and validator)

Category: Subsystems. Related: [O type tree](method-o-type-tree.md), [helpers](sub-helpers.md), [draft](sub-draft.md).

- Path: committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/extract/ontology.py. Tests: `predicate_correctness/tests/test_extract_ontology.py`.
- Purpose: one JSON file per domain holding `schema_version`, `domain`, `types`, `subtypes`, `tools`, `items`. Loads, saves (stable order), validates, builds edges, answers `o.tool(name)` by safe name then by `original`.
- Spec: `v5_architechture/rule_building/specs/O_format.md`.
- History, from decisions.md (2026-12-18): P1 set names as one bare-identifier namespace for types, subtypes and items; tools have their own. Layer 0 names follow `{type}__{path}`, `{tool}__target`, `{tool}__ok_call`. F1a added tool `kind`, safe names, non_code fields (`second`, `quote_from`, `key_args`) and the `helper` item kind.

## Session 2 changes (2026-12-18)
- Commit 9365db7 (FU6): `validate` allows a write tool with effect, target_type, target_arg and target_source all None. Setting any one of them without an effect is a problem.
- Commit cbd4385: new `field_problems(expr, o)`: a code item or subtype test that reads a field not on the O type becomes a stub; reads from an untyped value are logged as skipped. Working tree, 2026-12-18: `computed_derived_from(expr, o)`; the validator no longer fails a code item for a `derived_from` mismatch ([formula decision](dec-formula-language.md)).
