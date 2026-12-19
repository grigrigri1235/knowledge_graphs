# G1 amendment rulings (Session C, 2026-12-19)

Source: `RB/p2/g1/amendment_requests.md`, seams from `next_time_g1.md`.
Batch rule (`briefs/phase2_common.md` §2): only items that change what the guard blocks or allows, the cost, or the run shape go to the user.
Code was read only at the lines named. "Code: none" means the code already does what the new text says.

## Summary table

| id | ruling | contract edit (file) | code change | blind test | user batch |
|---|---|---|---|---|---|
| AR-splitter-1 | ADOPT-MODIFIED (both options joined) | splitter.md B5, see E1 | none (`splitter.py:74-80` already does E1) | restore SPL-48; add SPL-130..132 (T1) | no: changes sentence ids only |
| AR-ontology-1 | ADOPT | ontology.md B64 + kind table note, see E2 | none (`ontology/__init__.py:467` allows `_BROKEN_KEYS` on every kind; `:672` gives the `broken` problem) | tighten ONT-331/332 (T2) | no: the O is rejected either way |
| AR-ontology-2 | ADOPT | ontology.md B22, see E3 | none | none (ONT-99 covers it) | no: wording |
| AR-ontology-3 | ADOPT-MODIFIED (scope B8; `save` keeps saving any O per B9) | ontology.md B8, see E4 | none | new case T3 | no: guard loads only a passed build, and build B37 validates the final O in memory |
| AR-ontology-4 | ADOPT | ontology.md B59, see E5 | none (`ontology/__init__.py:191` emits `subtype_test`) | new case T4 | no: wording |
| AR-stage0-1 | ADOPT (option b), ruled by UQ-G1-1 | ontology.md B16, see E6 | done (log 2026-12-19: B16 exemption, ontology 365 / stage0 161 green) | ST0-152, ONT-356 (exist) | already batched: UQ-G1-1 = yes |
| AR-stage0-2 | ADOPT | stage0.md B6, see E7 | none (built in 8423b33) | new case T5 | no: field order only |
| AR-stage1-1 | ADOPT-MODIFIED (no dedupe) | stage1.md B6a, see E8 | none (`stage1/__init__.py:126-129` copies both lists) | none | no: log lines only |
| AR-stage1-2 | ADOPT | stage1.md Result, see E9 | none (`stage1/__init__.py:136` uses `d.global_id`) | none (cases pin it) | no: wording |
| AR-draft-1 | ADOPT-MODIFIED (remove `atom_case`, say where an upper-case atom goes) | draft.md B19, see E10 | optional: delete the dead `atom_case` branch in `draft.py` if one exists (not checked) | new case T6 | no: same reject, other kind name |
| AR-draft-2 | ADOPT | draft.md Errors row `merge`, see E11 | none (`draft.py:693` and `draft_checks/__init__.py:192` catch it) | new case T7 | no: error path only |
| Seam envload `_tools` | REJECT (no public tools field) + contract note | envload.md seam list, see E12 | none | none | no: test plumbing |
| Seam tagger non-text `TagResult.answer` | ADOPT current code as contract | tagger.md Result + B28, build.md files row, see E13 | none (`tagger.py:121`, `build.py:309`) | new case T8 | no: run folder content only |

Counts: ADOPT 8 (incl. AR-stage0-1 and the tagger seam), ADOPT-MODIFIED 4, REJECT 1.
Not ruled here: the conftest `_llmcache` flake (a test-infra item, not a contract item).

## Contract edits (exact old → new)

### E1. `RB/contracts/splitter.md` B5
Old: "A `\d+.` or `\d+)` line is a list item only when the line before is blank, a heading or a list item. Otherwise it is a continuation (B6)."
New: "A `\d+.` or `\d+)` line is a list item when the line before is blank or a heading, or is a numbered item or its continuation, or is a `-`/`*`/`+` item or its continuation whose stripped text ends with `.`, `?`, `!` or `:`. Otherwise it is a continuation (B6). The first line of a chunk body counts as after a blank line. [AR-splitter-1]"
Keep the rest of B5 and its test line.
Reason: the example `- The fee is` / `25. Refunds` (A1-X35, F4.9, F4.10) holds. Unpunctuated numbered lists (`1. First step` / `2. Second step`) stay two items. `- Item.` / `3. Next.` stays two items. This keeps the good half of each option in the AR.
Known cost: `1. The fee is` / `25. Refunds ...` splits into two items. A wrapped numbered item that lands on `<digits>. ` is rare. It costs one sentence boundary, no lost words.
Code: `splitter.py:74-80` already does this (`numitem` → item; `item` → item only with `_TERMINAL`; prev kind stays the same over a continuation line). No switch needed.

### E2. `RB/contracts/ontology.md` B64 and the kind table
B64 old: "B64. A helper or a layer-0 item with `broken: true` → problem. (F7.10)"
B64 new: "B64. `broken` and `broken_reason` are listed keys on every item kind. `from_dict` accepts them on any item. `validate` reports a `broken` problem on a helper or a layer-0 item with `broken: true`. `save` still omits them there (B66). [AR-ontology-1] (F7.10)"
Add one line under the kind table (after "`skip` null with `skip_value` a bool is valid"): "Every kind also accepts `broken` and `broken_reason` (B64); only `code` and `non_code` list them as own keys and save them. [AR-ontology-1]"
Reason: B1 rejects an unknown key, so B64 could never fire without this.

### E3. `RB/contracts/ontology.md` B22
Old: "B22. In `tool_names`, a clash after B17–B21 gets `_2`, then `_3`. The tool earlier in schema order keeps the plain name. (F3.34, G3.8, G3.18)"
New: "B22. In `tool_names`, a clash after B17–B21 gets `_2`, then `_3`. Real names reserved by B20 count as taken. The tool earlier in schema order keeps the plain name; this applies only between safe names that are not real names of other tools. [AR-ontology-2] (F3.34, G3.8, G3.18)"

### E4. `RB/contracts/ontology.md` B8
Old: "B8. `load(save(o))` equals `o` for any O that `from_dict` accepts. `save` of a loaded file written by `save` is byte-identical. (F3.10)"
New: "B8. `load(save(o))` equals `o` for any O that `from_dict` accepts and `validate` passes. For an O with problems, `save` may drop keys (B43, B64, B66), so the reloaded O can lose a problem. No caller uses a reloaded O as checked: build validates the final O in memory (build B37). `save` of a loaded file written by `save` is byte-identical. [AR-ontology-3] (F3.10)"
Not adopted: "`save` refuses an O with problems". It breaks B9 and build B12 (a failed build still writes every file).

### E5. `RB/contracts/ontology.md` B59
Old: "B59. `edges()` returns `(edge kind, from, to)` for `subtype_of`, `derived_from` and subtype-test references, in file order. (F3.95)"
New: "B59. `edges()` returns `(edge kind, from, to)` with edge kind `subtype_of`, `derived_from` or `subtype_test` (a subtype whose test is `{\"item\": name}`), in file order. [AR-ontology-4] (F3.95)"

### E6. `RB/contracts/ontology.md` B16 (records UQ-G1-1)
Old: "A tool `name` equal to another tool's `original` → problem. [A1-X26] (F3.9, F3.7)"
New: "A tool `name` equal to another tool's `original` → problem. [A1-X26] The generic `respond` tool (kind respond, no real name) is exempt from this check. [AR-stage0-1, UQ-G1-1] (F3.9, F3.7)"

### E7. `RB/contracts/stage0.md` B6
Old: "fields and args = first-seen source order;"
New: "fields and args = first-seen source order; for a table with several records, fields go depth-first over the union of the records' keys in first-seen order, and a child field sits right after its container field [AR-stage0-2];"

### E8. `RB/contracts/stage1.md` B6a
Old: "| B6a | Stage 1 turns events into dicts: `Outcome.warnings` and `Outcome.applied.warnings` through `.to_dict(chunk)`; drops are read from `DropRecord.part.kind`. [S28, S38] |"
New: "| B6a | Stage 1 turns events into dicts: `Outcome.warnings` and `Outcome.applied.warnings` through `.to_dict(chunk)`; drops are read from `DropRecord.part.kind`. Both lists are copied in that order with no dedupe, so the same warning may appear twice in `events` (B35 makes this rare). [S28, S38, AR-stage1-1] |"
Reason: `events` only feeds `warnings.jsonl`. A dedupe adds code and a test for a log line.

### E9. `RB/contracts/stage1.md` Result
Old: "    dropped_rules: list[dict]    # {id, action, sentences, reason, problems}, all chunks incl. lost ones (build B23) [S34]"
New: "    dropped_rules: list[dict]    # {id, action, sentences, reason, problems}, `id` = global rule id; all chunks incl. lost ones (build B23) [S34, AR-stage1-2]"

### E10. `RB/contracts/draft.md` B19
Old: "Every atom of the condition (from `formula.atoms`) is lower case (`atom_case`), names an O item or subtype or an item of this draft (`atom_unknown`), and has value type boolean (`atom_not_boolean`):"
New: "Every atom of the condition (from `formula.atoms`) names an O item or subtype or an item of this draft (`atom_unknown`), and has value type boolean (`atom_not_boolean`). An atom that is not lower case never reaches this check: formula B29 gives `bad_token`, reported as `condition_parse` (B18). [AR-draft-1] Boolean means:"
Then keep "a subtype, a question item, ..." unchanged. Remove `atom_case` from any kind list in draft.md (grep found only B19).

### E11. `RB/contracts/draft.md` Errors table
Old: "| none | `merge` | never raises on a draft that `from_dict` accepted `[S30]` |"
New: "| `ontology.OntologyFormatError` | `merge` | when a part's name, parent or a field type cannot form an O record (B54 goes through `ontology.from_dict`). Otherwise never raises on a draft that `from_dict` accepted. `apply_draft` catches it and raises `DraftError`; `draft_checks` rounds catch it too. Other callers validate first or catch it `[S30, AR-draft-2]` |"

### E12. `RB/contracts/envload.md` "Seam requests" list
Add after the S7 line: "- Tests in other modules fake `DomainInputs` by duck typing: any object with `domain`, `policy_text`, `has_package`, `tables`, `tool_schemas`, `fresh_db()` and `run_tool(db, real_name, args)`. The `_tools` field is private and not part of this contract. A real `DomainInputs` built with 5 fields answers `Unknown action <name>` for every tool (B12). [Session C seam]"
Reason: state tests already do this (`tests/v5/test_state_{a,b,c,d}.py` define their own `run_tool`). A public tools field would widen the frozen interface for test needs only.

### E13. `RB/contracts/tagger.md` and `RB/contracts/build.md`
tagger.md Result, old: "    answer: str | None     # raw model answer (tagger path only), for the run folder"
New: "    answer: str | None     # raw model answer (tagger path only), for the run folder; None when the backend returned a non-text value (B28)"
tagger.md B28, old: "- B28. If `backend.complete` returns something that is not text, it counts as `answer unusable` (B16). (lead)"
New: "- B28. If `backend.complete` returns something that is not text, it counts as `answer unusable` (B16), and `TagResult.answer` is None. (lead, Session C seam)"
build.md files table `tagger/` row, old: "Build also writes `request.json` (the S1 dict) and `answer.txt` from `TagResult` [S53]"
New: "Build also writes `request.json` (the S1 dict) when `TagResult.request` is not None and `answer.txt` when `TagResult.answer` is not None [S53, Session C seam]"

## Blind test cases (for case designers; contract-only)

- T1 (splitter, B5):
  - SPL-48 restored: `split("# T\n- The fee is\n25. Refunds are allowed.")` → sentences `["The fee is 25.", "Refunds are allowed."]`; digits `25` kept. F4.6, F4.10.
  - SPL-130: `split("# T\n1. First step\n2. Second step")` → sentences `["First step", "Second step"]` (numbered after numbered is an item, no end mark needed).
  - SPL-131: `split("# T\n- Item.\n3. Next.")` → sentences `["Item.", "Next."]`.
  - SPL-132: `split("# T\n- You may refund\nat most\n4. Fees apply.")` → sentences `["You may refund at most 4.", "Fees apply."]` (continuation text `at most` has no end mark, so `4.` continues).
- T2 (ontology, B64): ONT-331/332 now pin: `validate_dict(...)` has no `shape` problem and has exactly one `broken` problem on that record. Plus `from_dict` does not raise.
- T3 (ontology, B8): BASE with a read tool carrying `effect: "update"` (and target_* set): `validate` gives a `tool` problem; `validate(load(save(o)))` has no `tool` problem for that tool. Pins the scoped B8.
- T4 (ontology, B59): BASE plus subtype `s` with `test: {"item": "x"}` → `edges()` contains `("subtype_test", "s", "x")`.
- T5 (stage0, B6): table `{"a": {"id": 1, "addr": {"city": "x"}}, "b": {"id": 2, "zip": "y", "addr": {"city": "x", "street": "z"}}}` → field order `id, addr, addr.city, addr.street, zip` (exact path spelling per stage0 field naming).
- T6 (draft, B19): draft rule with `condition: "Is_member"` → one `condition_parse` problem; no `atom_case` kind anywhere.
- T7 (draft, Errors): `merge` on a draft (accepted by `from_dict`) with a subtype whose `parent` is a list → raises `ontology.OntologyFormatError`; `apply_draft` on the same draft raises `DraftError`.
- T8 (tagger, B28): backend `complete` returns `{"tools": []}` (a dict, not text) → every tool `Tag("unclear", None, None, "answer unusable")`, and `TagResult.answer is None`.

## User batch
None. No item changes what the guard blocks or allows, the cost, or the run shape. AR-stage0-1 was already batched (UQ-G1-1 = yes).
