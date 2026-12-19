VERDICT: ACCEPT

Module `stage0`, commit 8423b33 (diff: `predicate_correctness/v5/stage0.py` only; no test edits, no other module touched).
Tests: `tests/v5/test_stage0_*.py` 160 passed, $0 guard 0 refused calls. ST0-152 is held on AR-stage0-1, not a code issue.
Imports: `re`, `typing`, `v5.ontology`. No vendor, third_party, client or network import. No domain names in code (B44).

## Fail-open sweep (focus of this round)
Checked each path where a tag or schema problem could end as a wrong O without a log line or error:
- Tag to effect (B29–B34): `read` is exact match only (stage0.py:342). Every non-read path goes through `_effect` (266–293), and every `None` result writes all four effect fields as None plus one `effect_unknown` line (347–350). The 5 update checks run in contract order with the table's exact detail texts. `target_type`/`target_arg` are copied, never guessed. `tags.source == "none"` forces `tag missing` (335). No silent path found.
- Required check 5 (B30): `req` is built per path in `_args`; nested object children are `required and k in rl` (222); list children are always False (230, 232). Missing `required` gives `[]`, so check 5 fails. Matches.
- Owner (B35): only on accepted create, only when exactly one non-list arg refers to a type that the created type has a non-list FK to (353–357). Zero or several gives no owner. Matches.
- refers_to (B26, B27): only `string`/`integer`; a trial name that maps to two or more types is skipped (257). Names only, no values. Matches.
- Bad tables or schemas: non-dict table or non-object record raises (128–129). Missing or duplicate tool name raises (310–313). `from_dict` and `validate` problems become `Stage0Error` (410–416). `content_check=None` only skips the optional content hook; all structural checks still run.

## Fixes
1. should. stage0.py:195, B25. `_enum` keeps an enum only if every member is str/int/float/bool. A nullable enum like `["a", "b", null]` loses its whole `enum` with no log line. Later rules then see an unconstrained arg. Right: drop `None` members and keep the rest (or treat null as a scalar), or ask the lead which reading of "list of scalars" is meant.
2. should. stage0.py:305, Errors table. `inputs.tool_schemas or []` turns a `None` (or other falsy non-list) into zero tools. The build then goes on with only `respond`. envload should never send that, but a `Stage0Error` for a non-list is cheaper than a silent empty tool list.
3. should (contract note, not code). stage0.py:72–114, B6. Field order is depth-first over the union of keys. So a child key first seen in record 2 (`a.y`) comes before a top key first seen in record 1 after `a` (`b`). B6 says "first-seen source order", which does not settle this. The choice is deterministic, so B2 holds. Lead should write the rule into B6 so the cases pin it.

## Notes (no fix asked)
- `_args` `leaf` flag (232): a list-of-lists arg gives `p[]` of type `list` with no children. This matches B16 as applied to args by B24.
- Nested-type ids for FK (152) use the map keys, not the `id_field` values. These are equal by construction: B19 needs a field equal to the key in every entry, and B20 picks the first such string field.
- A map of lists past the 20-key rule (105) gives `p[]` of type `list` with no children. The contract does not cover this case. It is harmless.

## Test doubts
None.
