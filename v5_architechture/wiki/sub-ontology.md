# Subsystem: ontology (O format and validator)

Category: Subsystems. Related: [O type tree](method-o-type-tree.md), [helpers](sub-helpers.md), [draft](sub-draft.md).

- Path: working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/extract/ontology.py. Tests: `predicate_correctness/tests/test_extract_ontology.py`.
- Purpose: one JSON file per domain holding `schema_version`, `domain`, `types`, `subtypes`, `tools`, `items`. Loads, saves (stable order), validates, builds edges, answers `o.tool(name)` by safe name then by `original`.
- Spec: `v5_architechture/rule_building/specs/O_format.md`.
- History, from decisions.md (2026-12-18): P1 set names as one bare-identifier namespace for types, subtypes and items; tools have their own. Layer 0 names follow `{type}__{path}`, `{tool}__target`, `{tool}__ok_call`. F1a added tool `kind`, safe names, non_code fields (`second`, `quote_from`, `key_args`) and the `helper` item kind.
