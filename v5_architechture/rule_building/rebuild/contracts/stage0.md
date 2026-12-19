# stage0

Pure code, no model call. Turns the DB tables, the tool schemas and the tags into the object map O: types, tools (read and write, plus `respond`), and layer-0 items. `stage0.py` under `predicate_correctness/v5/`.

## Interface

```python
def build_o(inputs: "DomainInputs", tags: "TagResult") -> tuple["O", list[str]]: ...
    """Make O and the Stage 0 log lines (tagger lines first). Deterministic. Raises Stage0Error on bad inputs."""

FALLBACK_EVENTS: frozenset[str]
    """= {"row_ignored", "table_key_ignored", "tool_unclear", "answer_unusable"}. No `effect_unknown`. The line `effect unknown: N of M` is not counted. build B27 counts stage0_fallback_lines with it. [S52][A1-X38]"""

# safe_name and singular are not here: naming rules live in ontology.names only. [S15]

class Stage0Error(ValueError):
    problems: list[str]
```

`inputs` fields used (from `envload.DomainInputs`): `domain: str`; `tables: dict[str, dict[str, Any]]` (top-level data file stem → `{record key: record}`, `tables` key order = stems sorted by name, envload B8) [S6]; `tool_schemas: list[dict]` (shape of `tagger.md`, schema order). `tags` is `tagger.TagResult`. The returned `O` is `ontology.O`; `build_o` builds a dict and calls `O.from_dict`.

## Behavior

### Order and purity
- B1. `build_o` calls no backend and reads no file. It returns O and log lines before any model call of Stage 1. (F3.11, F0.3, F2.6)
- B2. Same inputs → same O and same log, byte for byte after `ontology.save`. (F3.10, F3.7 order below)
- B3. The result passes `O.validate` (`[]`). If not, `Stage0Error` with those problems (internal bug). (F3.10, F3.46)
- B4. O top level: `schema_version` 1, `domain` = `inputs.domain`, `about` None, `types`, `subtypes` = `[]`, `tools`, `items`. No other keys. (F3.1, F3.2, F3.3, G3.17)
- B5. Stage 0 makes no subtype, no `derived_from` entries (`[]` on every item), no `code`/`non_code`/`helper` item, and no item for a policy constant (5 passengers, 24 hours stay literals). Unused items stay. (F3.3, F3.5, F3.6, F2.10, F3.7)
- B6. Lists are in this order: types = top-level stems in `tables` key order [S6], then nested types (parent order, then field order); tools = schema order, `respond` last; fields and args = first-seen source order; for a table with several records, fields go depth-first over the union of the records' keys in first-seen order, and a child field sits right after its container field [AR-stage0-2]; items = per tool in tool order [`target_id`, plain `log_event`, per-arg `log_event`s], then per tool in tool order its `call_arg`s, then `db_field`s by type in type order. (G3.7, F3.92)

### Names

All naming rules are in `ontology.names`. stage0 has no `safe_name` or `singular` of its own. It calls `names.safe_name`, `names.singular`, `names.type_name`, `names.item_name`, and `names.tool_names` once with the whole list. [S15]
- B7. [A1-X39] Safe names use `names.safe_name`; rules in ontology B17–B27. Examples: `getUserDetails` → `get_user_details`; `2fa` → `n_2fa`; `_x` → `n__x`; `getURLNow` → `get_url_now`. (F3.32, G3.11)
- B8. [A1-X39] Reserved words are `names.RESERVED` (ontology B14); stage0 keeps no list. (F3.23)
- B9. [A1-X39] Singular names use `names.singular` (ontology B24). `reservations` → `reservation`, `payment_methods` → `payment_method`, `address` → `address`. (F3.13, F3.22, G3.2)
- B10. [A1-X39] Tool names: `names.tool_names` called once with the whole list of real names (ontology B19–B22). `original` = real name, set only when the final name differs. (F3.26, F3.32, F3.33, F3.34, F3.35, G3.8, G3.18)
- B11. [A1-X39] Type names: `names.type_name(raw, taken, parent=...)` (ontology B23, B25), `raw` = stem or map key. A taken or reserved type name gets the prefix first (`<parent>_` if nested, else `t_`), then `_2`, `_3`. `original` = the stem or key when it differs from the name. (F3.13, F3.21, F3.22, F3.23, G3.10, C3.8)
- B12. Item names use `names.item_name`; parts use `safe_name` per path part. `.` becomes `__`; `[]` is dropped. `passengers[].first_name` of `reservation` → `reservation__passengers__first_name`. Path parts that stay real keys in `path` fields. (F3.36, F3.90, G3.11)
- B13. A name taken by a type, a subtype or an earlier item gets `_2`, then `_3`. Items are named in the order of B6 (target ids and log events before call args), so `<tool>__target` is always the target id; a call arg named `target` becomes `<tool>__target_2`. (F3.91, F3.92)
- B14. Item names are lower case `^[a-z][a-z0-9_]*$` and never reserved words. (F3.8, C3.1)

### Types and fields
- B15. Each top-level table gives one type, `tables` key order [S6]. A table that is not `{key: record}` with every record an object → `Stage0Error`. (F3.12, G3.1)
- B16. Field paths join nested keys with `.`. A list element is `[]` after the list's path. Object containers and lists are fields too (`value_type` `object`/`list`), then their children. List of objects → `p`, then `p[].k`. List of scalars → `p`, then `p[]`. Inner lists below the first list level give `p[]` of type `list` and no children. (F3.15, F3.20) A record-level or list-element key that contains `.` or `[]` raises `Stage0Error("field key with '.'")` [SC-O2-2].
- B17. A map (object) whose key set, over all records at that path, has more than 20 distinct keys (`MAP_KEYS = 20`), or any key not matching `^[A-Za-z_][A-Za-z0-9_]*$`, uses `[]` for its keys: `dates[].status`. Else its keys are dotted fields. (F3.16, G3.3) Objects that are list elements follow the same rule (and B19): the map's own `[]` segment folds into the list's `[]`, so the values of such a map read at `l[]` (and `l[].k` for their fields), never `l[].<key>` for a non-name key [SC-O2-1; wording fixed after FX-S0 38f66a6, ontology path rule rejects `[].[]`].
- B18. `value_type` of a field from its non-null values over all records: all bool → `boolean`; all int → `integer`; all int or float with at least one float → `number`. A bool is never int. [A1-X40] all str → `string`; all dict → `object`; all list → `list`; anything else, or only nulls → `any`. `enum` is never set on DB fields. (F3.20, G3.5)
- B19. Nested type: an object at some path whose values are all objects, and where one field equals its own map key in every entry (over all entries of all records), gives its own type. `nested_in` = `{"type": parent, "path": field path}`; its fields are paths relative to the nested record. The parent keeps only the container field (`payment_methods`, `object`) with no `[]` children. This test runs before the 20-key rule of B17. Nested types may nest further. (F3.14, F3.15, F3.16)
- B20. `id_field`: the first non-list scalar field (no `[]` in path) whose value equals the record's key in every record. For a nested type the key is the map key. If none qualifies, add field `<type>_id` (`string`) and use it. If `<type>_id` is already a field, use `<type>_id_2`. The added field's value is the record key; `state` serves it with each row. [A1-X41, L8] (F3.17, F3.18)
- B21. Foreign key: a field of `value_type` `string` (list elements `p[]` included) that is not the type's own `id_field`, with at least one distinct non-null value, where at least 90% (`FK_OVERLAP = 0.9`) of its distinct values are ids of one type. Ids of a top-level type = its record keys; of a nested type = its `id_field` values over all entries. Two types both at or above 90% → no foreign key. Self references are allowed. Stored in `foreign_keys` as `{field path: type name}`. Non-string values never count. (F3.19, G3.4)

### Tools and args
- B22. Every schema tool becomes an action: kind `read`, or kind `write` (`writes` true) when its tag is not exact `read`. `read` tools and `respond` carry no `effect`/`target_*` keys. `writes` is true exactly when `kind` is `write`. `about` = the schema description when non-empty text. (F3.24, F2.8, F3.28, F3.29, F3.55) [lead: `about`]
- B23. `respond` is appended last, once, to every domain: `{"name":"respond","writes":false,"kind":"respond","args":[{"path":"text","value_type":"string","owner":false}],"about":"Generic action, in every domain: the agent's message to the user (text)."}`. The reply reaches rules under arg name `text` (the guard reads it; nothing here reads `content`). (F3.25, F3.27, F3.26)
- B24. Args come from `function.parameters.properties` in order, with paths built as in B16 (dotted, `[]` for arrays). Object args give the container path then its children. An object with no `properties` has no children. (F3.37, G3.1)
- B25. Arg `value_type`: schema `type` text → `string integer number boolean object`, `array` → `list`; a `type` list → its non-null member; `anyOf`/`oneOf` with exactly one non-null member → that member's type (so array-or-null is `list`); anything else → `any`. `enum` kept when the schema has a non-empty `enum` list of scalars. (F3.38, F3.39, F3.20, C3.5) [lead: a single non-null member of any kind, not only array]
- B26. Arg `refers_to` is set only on args of `value_type` `string` or `integer` (list elements `p[]` included, the list arg itself not). A name points to a type when it is that type's `id_field` name, or the last path segment (without `[]`) of a foreign-key field holding ids of that type. (F3.41, F3.42, G3.15)
- B27. Name trials for an arg: its last path segment without `[]`; its `singular`; then each shorter ending of two or more `_`-words, longest first, each followed by its `singular`. `new_item_ids` tries `new_item_ids`, `new_item_id`, `item_ids`, `item_id`. The first trial name that points to exactly one type decides. A name pointing to two or more types is passed over. Only names are compared, never values. Read tools get `refers_to` the same way. (F3.43, F3.44, F3.45)
- B28. Example: `payment_id` on a tool gets `refers_to: payment_method` when `reservation.payment_history[].payment_id` is a foreign key to `payment_method`. (F3.42)

### Tag to effect

`tag` is `tags.tags[<real name>]`. A missing entry counts as no tag.
- B29. Tag exactly `read` → read tool. No other string counts as read: `Read`, `" read "`, `write`, `unclear`, a bool, `None`. (F3.53, F3.54, F3.55, F7.48)
- B30. Tag exactly `update` is accepted only when all hold: (1) `target_arg` is text equal to the path of one of the tool's args; (2) that arg is not a list (`value_type` not `list`, no `[]` in its path); (3) it has `refers_to`; (4) `refers_to` equals `target_type` as exact text; (5) the arg's first path segment is in the schema `required` list of `parameters`, and each object on its dotted path is `required` in its parent. No `required` key means nothing is required, so (5) fails. A path with `[]` fails (5). `required` is read as given: a nullable arg listed there counts as required, and a nullable type does not change check 5. [A1-X42] Test cases include an optional target arg, a nullable one and a list-of-lists arg. [A1-X42] Result: `writes` true, `effect: update`, `target_arg`, `target_type`, `target_source: "tagged"`. (F3.56, F3.59, C3.6, G3.6, G3.14)
- B31. Tag exactly `create` is accepted when `target_type` is text equal to the name of a type in O. Result: `effect: create`, `target_type`, `target_arg` None, `target_source` None. (F3.57, F3.59, F3.61)
- B32. Cancel and delete tools are `update`; there is no third effect. (F3.61)
- B33. Any other tag, or a failed check above, → write tool with unknown effect: `kind: write`, `writes: true`, `effect`, `target_type`, `target_arg`, `target_source` all None. No `target_id` item. A near miss (`Order` for `order`) is unknown effect. (F3.58, F3.59, F7.48) [seam: ontology]
- B34. `target_type` and `target_arg` of the tag are never changed or guessed by code. (F3.52, F3.59)
- B35. `owner` is set only on accepted creates: on the one non-list arg with `refers_to` = X such that the created `target_type` has a non-list foreign key (path without `[]`) to X. None or several such args → no owner. Updates, reads, unknown effects: never. `owner` is `false` on every other arg. (F3.60, G3.16)
- B36. Every arg dict has keys `path`, `value_type`, `owner`, plus `enum` and `refers_to` only when present. (F3.40, F3.46)

### Layer-0 items

Every layer-0 item has `provenance` `layer0`, `sentences` `[]` and `derived_from` `[]`.
- B37. `target_id`: one per tool with accepted effect `update`. Name `<tool>__target`. Keys `tool`. (F3.87, F3.4)
- B38. `log_event` plain: one per action except `respond`, read tools included. Name `<tool>__ok_call`. `arg` None, `ok` true. (F3.88, G3.9, C3.3)
- B39. `log_event` per arg: one per arg of each such action that has `refers_to`. Name `<tool>__<safe arg path>_ok_call`. `arg` = the arg path, `ok` true. (F3.89)
- B40. `call_arg`: one per arg of every action, `respond__text` included. Name `<tool>__<safe path>`. Keys `tool`, `path`. (F3.86)
- B41. `db_field`: one per field of each type whose `value_type` is not `object` and not `list` (`any` included). Name `<type>__<safe path>`. Keys `type`, `path`. (F3.85, G3.20)
- B42. `<tool>` in item names and `tool` keys is the O action name. (F3.84)
- B43. Worked example (baggage tool `update_reservation_baggages`, args `reservation_id`, `total_baggages`, `nonfree_baggages`, `payment_id`, tagged update on `reservation_id`/`reservation`, both required): 4 `call_arg`, 1 `target_id` `update_reservation_baggages__target`, 3 `log_event` (plain, on `reservation_id`, on `payment_id`). `reservation.passengers` (a list) has no `db_field`; `reservation__passengers__first_name` has. Rules read `reservation.passengers`, `reservation.cabin`, `reservation.user_id`, `user.membership` through these items. (F3.93, F3.94, F2.45, F2.7)
- B44. Types are built from data; no field, type or tool of any domain is written in code. No domain data besides the three inputs. (F9.1, F2.6) 

### Log

These lines are appended after `tags.log`.
- B45. Format `stage0: <event>: <tool>: <detail>`. One `effect_unknown` line per write tool with unknown effect; `<tool>` = real name; `<detail>` = the failed check from the table below. (F3.77, G3.19)
- B46. After those, always one line (not counted in `FALLBACK_EVENTS`) [A1-X38] `stage0: effect unknown: N of M write tools: <real names, ", "-joined, tool order>`. `M` = tools of kind `write` (unknown ones included), `N` = unknown ones. Empty names list when N is 0. (F3.77)
- B47. With `tags.source == "none"` every domain tool is write with unknown effect, detail `tag missing`. (F3.50)
- B48. Return value log = `tags.log` + Stage 0 lines, in that order. (F3.76, F3.79)

| `effect_unknown` detail | when |
|---|---|
| `tag missing` | no entry or `Tag.tag` None |
| `tag unclear` | tag `unclear` |
| `tag '<x>' is not read, update or create` | any other text |
| `update: target_arg is not an arg of the tool` | check 1 |
| `update: target_arg is a list` | check 2 |
| `update: target_arg has no refers_to` | check 3 |
| `update: refers_to differs from target_type` | check 4 |
| `update: target_arg is not required` | check 5 |
| `create: target_type is not a type in O` | B31 |

## Files

Reads: nothing from disk. Inputs come from `envload` and `tagger`.
Writes: nothing from disk. `build` writes `<run>/O.json` (via `ontology.save`) and `<run>/stage0.log` (one line each, trailing newline).

Item and tool shapes (exact keys). Example slice, airline stand-in (`flights`, `users`, `reservations` tables):

```json
{"name": "payment_method", "id_field": "id", "fields": [{"path": "id", "value_type": "string"}, {"path": "source", "value_type": "string"}, {"path": "amount", "value_type": "number"}],
 "foreign_keys": {}, "nested_in": {"type": "user", "path": "payment_methods"}, "original": "payment_methods"}
{"name": "update_reservation_baggages", "writes": true, "kind": "write", "original": "updateReservationBaggages",
 "args": [{"path": "reservation_id", "value_type": "string", "refers_to": "reservation", "owner": false}],
 "effect": "update", "target_type": "reservation", "target_arg": "reservation_id", "target_source": "tagged"}
{"name": "send_certificate", "writes": true, "kind": "write", "args": [], "effect": null, "target_type": null, "target_arg": null, "target_source": null}
{"name": "update_reservation_baggages__target", "kind": "target_id", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "update_reservation_baggages"}
{"name": "update_reservation_baggages__payment_id_ok_call", "kind": "log_event", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "update_reservation_baggages", "arg": "payment_id", "ok": true}
```
(In real data `amount` appears only in some payment methods: its `value_type` is `number`; fields are the union over all entries.)

Log example:
```
stage0: tags_source: -: tagger
stage0: tool_unclear: send_certificate: no row in answer
stage0: effect_unknown: send_certificate: tag missing
stage0: effect unknown: 1 of 6 write tools: send_certificate
```

## Errors and exit codes

| error | raised when | exit |
|---|---|---|
| `Stage0Error` | a table is not `{key: record}` of objects; a tool schema has no usable name or a duplicate real name; O fails `validate` (B3) | build: exit 2, reason `internal error: Stage0Error` [A1-X43, L1] |

Bad tags never raise; they give unknown effect. Backend errors are the tagger's, raised before `build_o`.

## Not in scope

- Reading DB and schemas from disk, the "no package" rule: `envload`.
- Getting tags, parsing the answer, prompt text: `tagger`.
- O load/save/validate, name validators: `ontology`.
- Writing `O.json`, `stage0.log`, `unknown_effect_tools` and `stage0_fallback_lines` in the summary: `build` (it lists write tools whose `effect` is None).
- Real-name → action mapping at check time (`respond` step `content` vs `text`): `guard`.
- Subtypes, derived_from, helpers, code items: `stage1`.

## Seam requests: settled by S6, S7, S9, S14, S15, S52

- `ontology`: unknown-effect write tool (all four fields null) is valid: granted by S9. [S9]
- `ontology`: top-level `about` may be null: already in ontology B4. [S9]
- `ontology`: `O.from_dict` accepts the dict `build_o` makes (key order free): granted by S14. [S14]
- `envload`: `DomainInputs` carries `domain`, `tables` (stem → `{key: record}`, sorted stems) and `tool_schemas`: granted by S7 (rename `tools` → `tool_schemas`). [S7][S6]
- `build`: pass `TagResult` straight in; write `stage0.log` from the returned lines.

covers: F3.3, F3.4, F3.6, F3.11, F3.12, F3.13, F3.14, F3.15, F3.16, F3.17, F3.18, F3.19, F3.24, F3.25, F3.27, F3.37, F3.38, F3.39, F3.41, F3.42, F3.43, F3.44, F3.45, F3.55, F3.56, F3.57, F3.58, F3.59, F3.60, F3.77, F3.84, F3.85, F3.86, F3.87, F3.88, F3.89, F3.92, F3.93, F3.94, F7.48, F0.3, F2.6, F2.7, F2.8, F2.10, F2.45, F9.1. Not in a B line by id: F3.27 is context for the guard (B23 only fixes the `text` name). F3.38 and F3.39 are in B25. F3.94 is the example of B43.
