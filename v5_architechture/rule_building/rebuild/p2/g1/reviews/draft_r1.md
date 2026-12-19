VERDICT: FIX

Module `draft`, code `predicate_correctness/v5/draft.py` (695 lines). Tests: `test_draft_{a..f}.py` 314/314 pass.
Probes were run through pytest from a temp file outside the repo (deleted after). P1-P4 below are confirmed by those runs.

## Fix list

1. **must**: `draft.py:684` (contract Errors row "DraftError: any problem of B37"; B37 step 4).
   What is wrong: `apply_draft` calls `merge` unguarded. A broken part that passed `validate_draft` can make `ontology.from_dict` raise `OntologyFormatError`. That error escapes `apply_draft`. `draft_checks/__init__.py:600` catches only `DraftError`, so the build crashes instead of failing the chunk.
   Confirmed: P1 is a broken subtype with `parent: null` → `OntologyFormatError: subtypes[..].parent: must be text`. P2 is a broken code item with `name: null` → `OntologyFormatError: items[..].name: must be text`.
   What right looks like: wrap line 684 in `try: ... except ontology.OntologyFormatError as e: raise DraftError(str(e), [DraftProblem("top", "o_format", str(e), False)]) from e`. Use `structural=False`, because B56 says False for every kind not listed.

2. **must**: `draft.py:324-327` (B15, B27, B28, B32, B33 required keys; B46 "every *content* key may be missing").
   What is wrong: a broken part skips the whole `field_missing` loop, so a broken part with no `name` gets no problem at all. A broken subtype with no `parent` gets none either: `parent_unknown` at 476 skips `None`. These are the parts that cause item 1. Name and parent are structure, not content.
   What right looks like: for a broken part, still require `name`. For a broken subtype, also require `parent`. Both give `field_missing`. Keep skipping the other required keys. Item 1 is still needed as a safety net.

3. **must**: `draft.py:565` (B35 "never raises"; B42).
   What is wrong: `set(old)` raises `TypeError` when `derived_from` holds an unhashable value, for example `[{"a": 1}]`. `normalize_draft` runs before `validate_draft` in `apply_draft`, so the shape check never gets to report it. Confirmed by P3: `TypeError: unhashable type: 'dict'`.
   What right looks like: `set(x for x in old if isinstance(x, str)) if isinstance(old, list) else set()`. Then log `derived_from_replaced` when that set differs from `set(used)`, or when `old` held any non-text entry.

4. **must**: `draft.py:473` (B32 "exactly one of test_expr and test_item ... the other is null").
   What is wrong: the code counts only non-empty texts. So `test_expr: "member__role == 'staff'"` with `test_item: "  "` passes. `merge` (649-652) then writes the expr and drops the model's `test_item` silently. This is fail-open. Confirmed by P4: the draft applied.
   What right looks like: `set_keys = [k for k in ("test_expr", "test_item") if p.get(k) is not None]`. Report `test_count` unless `len(set_keys) == 1 and _text(p.get(set_keys[0]))`.

5. **must**: `draft.py:677` (B56).
   What is wrong: the invented kind `chunk_id_missing` has `structural=True`. B56 lists the structural kinds exactly. Every other kind is False.
   What right looks like: `DraftProblem("top", "chunk_id_missing", "chunk_id is missing", False)`. Keeping the invented kind name is fine. The contract leaves the kind open.

6. **must**: `draft.py:608-609` and `647-648` (B46 [A2-X14] "a content key whose value has the wrong JSON type is written as null").
   What is wrong: `merge` copies `about` as given. A stub with `about: 5` makes `ontology.from_dict` raise. `merge` is called directly by `draft_checks.tmp_merge` before validation removes such parts. Lines 641 (`docstring`, `python`) are helpers, which cannot be broken, so they are fine.
   What right looks like: when the part is broken, write `about` only if `_text(p.get("about"))`, so a wrong-typed value is dropped. Leave non-broken parts as they are.

7. **should**: Errors row "`merge`: none, never raises on a draft that `from_dict` accepted" vs `draft.py:658`.
   What is wrong: `merge` can raise `OntologyFormatError` when a part's name or parent is not text, or a non-broken field has the wrong type. The code cannot meet this row without silently dropping parts, and that would be worse (fail-open). `draft_checks/__init__.py:191` already catches it.
   What right looks like: no code change. The builder files an amendment in `amendment_requests.md`: "`merge` raises `ontology.OntologyFormatError` when a part's name, parent or a field type cannot form an O record. Callers validate first or catch it."

8. **should**: `draft.py:693` (contract DraftProblem part format).
   What is wrong: an `OProblem` whose `record` is not a draft part name (a base-O record, or `None`) becomes `part=<raw record>` or `"top"`. A raw record name is not one of the listed part forms. A `draft_checks` lookup by part can miss it. The `"top"` case is fine, because only `top/no_rule_reason` loses a chunk.
   What right looks like: use `"top"` for any record not in `by_name`. Put the record name in `detail`, for example `f"{p.record}.{p.field}: {p.text}"`.

9. **should**: `draft.py:535-537`, `541-546` (B9 vs B40/B41).
   What is wrong: a non-text `speaker` or `on_unclear` (a list, a number) is rewritten to `user`/`block` before `validate_draft` sees it. So a JSON type fault becomes a warning, not a shape problem. B40 allows it word for word, so this is not a contract break. Just note it.

## Builder notes checked
- `merge` raising on a garbage name: real. It reaches `apply_draft` uncaught (items 1, 2, 7).
- `normalize_draft` leaves broken parts alone for B40-B43: correct per B42/B43. For B40/B41 the contract says nothing about broken parts. Skipping them is the safer choice, so it is accepted.
- `chunk_id_missing` kind: accepted, but structural must be False (item 5).
- `OProblem` → `DraftProblem` with `structural=False`: matches B56. Part mapping: item 8.

## Rows checked with no finding
B1-B8, B10-B26, B27 (value_type), B29-B31, B33, B37 order, B38, B39, B42-B45, B47-B51, B54, B55. B17: ontology only allows read/write/respond tool kinds, so `o.tool(action)` is enough. No paid path: imports are stdlib plus `v5.formula`, `v5.helpers`, `v5.ontology`. No test edits.

## Test doubts
None.
