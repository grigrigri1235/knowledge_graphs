# G1 amendment requests

Format: `## AR-<module>-<n>`: contract line, the change, the reason, what it blocks.

## AR-splitter-1 (2026-12-19, from the Opus case reviewer)
- Contract line: splitter B5. "A `\d+.`/`\d+)` line is a list item only when the line before is blank, a heading or a list item."
- Problem: it contradicts its own example (`- The fee is` / `25. Refunds ...` keeps `25.` as a continuation), because `- The fee is` is a list item. A1-F20 (F4.9, F4.10) backs the example.
- Proposed text: "A `\d+.` or `\d+)` line is a list item when the line before is blank or a heading, or when the line before is a list item or its continuation whose stripped text ends with `.`, `?`, `!` or `:`. Otherwise it is a continuation (B6). The first line of the policy counts as after a blank line." Cost: an unpunctuated numbered list (`1. First step` / `2. Second step`) joins into one unit.
- Alternative: a numbered line after a numbered item is a new item; after a `-`/`*`/`+` item it is a continuation. Keeps unpunctuated numbered lists, but joins `- Item.` / `3. Next.`.
- Blocks: SPL-48 only (removed until ruled). Effect: which sentence ids exist. No change to what the guard blocks or allows, cost or run shape.

## AR-ontology-1 (2026-12-19, Opus case reviewer, Q5)
- Contract lines: ontology B1 + Files tables (a `broken` key on a helper or layer-0 item is an unknown key, a shape error) vs B64 (`validate` reports a `broken` problem).
- Proposed: "B64: `broken`/`broken_reason` are listed keys on every item kind. `from_dict` accepts them, and `validate` reports a `broken` problem on a helper or layer-0 item. B66 still omits them on save."
- Blocks: nothing. ONT-331/332 pin only what both readings agree on. The O is rejected either way, so no block/allow effect.

## AR-ontology-2 (2026-12-19, Opus case reviewer, optional wording)
- ontology B22: add "Real names reserved by B20 count as taken. 'Earlier keeps the plain name' applies only between safe names that are not real names of other tools." No behavior change; the reviewer found no contradiction (ONT-99 stays).

## AR-stage1-1 (2026-12-19, Opus case reviewer, Q10)
- stage1 B6a / draft_checks `Outcome.warnings`: the same warning can appear twice in `events` (from `Outcome.warnings` and `Applied.warnings`). Nothing says whether stage1 drops the duplicate.
- Blocks: nothing pinned (no case asserts either way).

## AR-stage1-2 (2026-12-19, Opus case reviewer, Q11)
- stage1 Result: add one line "`dropped_rules` ids are global rule ids". Cases pin global ids (reviewer reading of the Result comment). Blocks: nothing.

## AR-draft-1 (2026-12-19, Opus case reviewer, Q1)
- draft B19: `atom_case` cannot be reached. formula B26/B29 send any upper-case word or bad atom to `bad_token`, so the parse fails first and draft reports `condition_parse` (B18).
- Proposed: "draft B19: remove `atom_case`, or say an atom that is not lower case is reported as `condition_parse` (formula B29 `bad_token`)."
- Blocks: nothing (no case written for `atom_case`). No block/allow, cost or run-shape effect.

## AR-stage0-1 (2026-12-19, Opus case reviewer, stage0 Q13)
- A domain tool named `respond` becomes `respond_tool` with original `respond`. The generic tool is also named `respond`. ontology B16 rejects a tool name equal to another tool's original. So validate fails, stage0 B3 raises `Stage0Error`, build exits 2.
- Options: (a) keep: such a domain cannot build (exit 2, clear message); (b) exempt the generic `respond` from the B16 original-name check; (c) rename the domain tool's original-name check scope.
- Lead recommends (b): B16 exists to stop two real tools mapping to one name; the generic `respond` has no real name.
- Blocks: ST0-152 only. Airline and retail have no tool named `respond` (not checked against tool lists by the lead; reviewer said so only for the fixture). Run shape for an odd domain only: listed in user_questions.md.

## AR-ontology-3 (2026-12-19, Opus code reviewer, ontology r1)
- B8 (save/load round trip) breaks for an invalid O. `save` drops keys per B43 and AR-ontology-1 (`broken` on helper/layer-0 items; effect/target_* on read tools). So the problem that `validate` reported is gone after reload.
- Risk: an invalid O saved and reloaded passes validate (fail-open), only if some caller saves an O that failed validate.
- Proposed: B8 holds for a valid O only; add "callers save an O only after `validate` returns no problem" (build/stage0 side), or make `save` refuse an O with problems.
- Blocks: nothing in G1 tests.

## AR-ontology-4 (2026-12-19, wording)
- B59: name the subtype-test edge kind `subtype_test` (the builder's choice; the contract names no kind). Blocks nothing.

## AR-stage0-2 (2026-12-19, Opus code reviewer, stage0 r1)
- stage0 B6: pin the field order for a table with several records. Built (8423b33): depth-first over the union of record keys in first-seen order; a child field sits right after its container. Blocks nothing.

## AR-draft-2 (2026-12-19, draft r1 item 7)
- draft Errors row for `merge`: `merge` raises `ontology.OntologyFormatError` when a part's name, parent or a field type cannot form an O record. Callers validate first or catch it. `apply_draft` catches it and raises DraftError. Blocks nothing.
