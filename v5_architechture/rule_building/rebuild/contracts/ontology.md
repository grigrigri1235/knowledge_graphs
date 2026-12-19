# ontology

Holds O, the type tree of one domain: model, load, save, structure validation, lookups, and every naming rule.
It has no dependencies. Files under `predicate_correctness/v5/`: `ontology/__init__.py`, `ontology/names.py`.

## Interface

```python
# v5/ontology/__init__.py
class OntologyFormatError(Exception):
    problems: list[str]                         # shape problems, one line each

@dataclass(frozen=True)
class OProblem:                                 # [S11] one meaning problem
    record: str | None; field: str | None; code: str; text: str
    # str(p) == "<record>.<field>: <text>"; a None `record` or `field` is left out of the string [A1-X26]
    # code values: see B70 [A1-X23]

class O:                                        # one parsed O file (plain dataclasses, no I/O)
    schema_version: int; domain: str; about: str | None
    types: list[Type]; subtypes: list[Subtype]; tools: list[Tool]; items: list[Item]
    def tool(self, name: str) -> Tool | None            # by safe name
    def tool_by_real(self, real: str) -> Tool | None    # by `original`, else `name`
    def item(self, name: str) -> Item | None
    def type(self, name: str) -> Type | None
    def subtype(self, name: str) -> Subtype | None
    def kind(self, name: str) -> str | None             # "type"|"subtype"|"db_field"|"call_arg"|"target_id"|"log_event"|"code"|"non_code"|"helper"|None; tools are not in the namespace [A1-X29]
    def edges(self) -> list[tuple[str, str, str]]       # (edge kind, from, to)
    def value_type(self, name: str) -> str | None       # None for a helper or unknown name
    def actions(self) -> list[Tool]                     # every tool, read and write, plus respond
    def unknown_effect_tools(self) -> list[str]         # [S13] real names (`original`, else `name`) of write tools with effect null, in `tools` order
    def to_dict(self) -> dict                           # fixed key order, nulls kept for kind keys; from_dict accepts any key order [S14]

def from_dict(d: dict) -> O                     # strict shape; raises OntologyFormatError
def load(path: str | Path) -> O                 # read JSON, then from_dict
def save(o: O, path: str | Path) -> None        # stable text: indent 2, trailing newline
def validate(o: O, *, content_check: Callable[[O], list[OProblem]] | None) -> list[OProblem]   # [S11]
def validate_dict(d: dict, *, content_check) -> list[OProblem]   # shape + meaning on parsed JSON; never raises [S11]
def wording_warnings(o: O) -> list[OProblem]    # `second` equal to or not shorter than `question`; field="second" [S11]

# v5/ontology/names.py
RESERVED: frozenset[str]
def is_name(s: str) -> bool                     # ^[a-z][a-z0-9_]*$ and not reserved
def safe_name(s: str) -> str
def singular(s: str) -> str
def tool_names(real_names: list[str]) -> dict[str, str]           # real -> safe, schema order
def type_name(raw: str, taken: set[str], *, parent: str | None = None) -> str
def item_name(prefix: str, path: str, taken: set[str]) -> str
```

`Type`, `Subtype`, `Tool`, `Arg`, `Field`, `Item` are dataclasses with exactly the keys in Files. `Item` keeps its kind-specific keys (Item table, e.g. helper `params`, `docstring`, `python`) in `extra` and exposes each as a read-only attribute (`item.params`). A key that is not there raises `AttributeError`. Consumers read the attribute. [AR-G2-1] `content_check` has no default [A1-X27]: callers pass `formula.content_problems`, or `None` on purpose (stage0 only). It is the seam for the expression, question-wording and helper checks that live in `formula` and `helpers`.

## Behavior

### Shape and load

B1. `from_dict` on a dict with a key outside the listed keys of any object (top, type, field, tool, arg, subtype, item of its kind) → `OntologyFormatError`; every unknown key is one problem. (F3.2)
B2. `from_dict` with a missing required key → `OntologyFormatError` naming the key and its path. (F3.2)
B3. `schema_version` not the int 1 (a bool or `1.0` is not 1) → `OntologyFormatError`. (F3.2)
B4. `types`, `subtypes`, `tools`, `items` must be lists; `domain` text; `about` text or null/absent. A wrong JSON type → `OntologyFormatError`. (F3.2)
B5. `load` returns one O per file; one file holds one domain. A file that is not valid JSON or not an object → `OntologyFormatError` with one problem. (F3.1, F2.9)
B6. `OntologyFormatError.problems` lists every shape problem found, not only the first. (F3.10)
### Save

B7. `save` writes keys in the fixed order of the Files tables, `indent=2`, no key sorting, one trailing newline. Saving the same O twice gives identical bytes. (F3.10)
B8. `load(save(o))` equals `o` for any O that `from_dict` accepts and `validate` passes. For an O with problems, `save` may drop keys (B43, B64, B66), so the reloaded O can lose a problem. No caller uses a reloaded O as checked: build validates the final O in memory (build B37). `save` of a loaded file written by `save` is byte-identical. [AR-ontology-3] (F3.10)
B9. `save` does not call `validate`; it saves a broken-record or invalid-content O too. A write to a missing parent directory raises `OSError`, not `OntologyFormatError`. (F3.10)
### Validate results

B10. `validate` returns `[]` when fine, else one `OProblem` per problem. [S11] It never raises, even on an O built by hand with wrong types. (F3.10)
B11. `validate_dict(d)` = `from_dict` then `validate`; a shape error comes back as `OProblem`s (record and field None, `code` `shape`, `text` the shape line), not an exception. [S11] (F3.10)
B12. Unused items are never a problem; they stay in O and in the file. (F3.5, F2.9)

### Name checks

B13. Every type, subtype and item name matches `^[a-z][a-z0-9_]*$` (lower case, letter first). Upper case or other characters → problem. (F3.8, F2.9, C3.1)
B14. Reserved names are `args today db db_all shown shown_all events date hours_since len sum any all min max abs round exists item get self this`, every Python keyword, and `AND OR NOT`. This set is `names.RESERVED`. A type, subtype or item with a reserved name → problem. So every formula FUNCTIONS name (formula B5) is reserved, `hours_since` included. [AR-C3-R8, part 4 R1] (F3.23)
B15. Types, subtypes and items share one namespace; a repeated name → problem naming both kinds. (F3.9)
B16. Tools are not in the item namespace and are not usable in expressions. Four name checks apply to tools. (1) Each tool `name` is lower case. (2) Each tool `name` is unique among tools. (3) Real names (`original`, else `name`) are unique among tools; a repeat → problem ("real name 'X' used by tools a and b"). (4) A tool `name` equal to another tool's `original` → problem. The generic `respond` tool (`kind == "respond"` and `original` is None) is exempt from checks 3 and 4 only. A tool named `respond` of any other kind, or with an `original`, gets all four checks. [A1-X26, AR-stage0-1, UQ-G1-1, AR-C2-R1, O4-3] (F3.9, F3.7)
### Making names

B17. `safe_name(s)`: camelCase → camel_case, every other non-alphanumeric character → `_`, lower case, `n_` in front when the result does not start with a letter; ASCII only [A1-X24]. `getUserDetails` → `get_user_details`. (F3.32)
B18. `safe_name` of an all-upper run does not split it letter by letter: the camel split goes between a lower-case or digit and a following upper-case letter, and between an upper-case run and an upper-case letter followed by lower case (`getURLNow` → `get_url_now`). [lead] [A1-X24]
B19. `tool_names(real_names)` returns real → safe for every real name, in schema order. (F3.32, G3.7)
B20. In `tool_names`, every real name is reserved before any safe name is given out, so a safe name never equals the real name of another tool. (F3.35, G3.18)
B21. In `tool_names`, a safe name that is a Python keyword, a reserved expression word, or `respond` gets `_tool` after it. A tool whose safe name is `respond` becomes `respond_tool`. (F3.33, F3.26, G3.18)
B22. In `tool_names`, a clash after B17–B21 gets `_2`, then `_3`. Real names reserved by B20 count as taken. The tool earlier in schema order keeps the plain name; this applies only between safe names that are not real names of other tools. [AR-ontology-2] (F3.34, G3.8, G3.18)
B23. `type_name(raw, taken, parent=None)`: apply `safe_name` first (n_ rule included), then `singular`, then the clash rule. (F3.22, G3.11)
B24. `singular`: `ies`→`y`; `sses`→`ss`; `xes|ches|shes`→ drop `es`; ends `ss|us|is` unchanged; else drop one trailing `s`. A word with no match is unchanged. (F3.22, G3.2)
B25. `type_name` when the singular name is reserved or taken: nested type (`parent` given) → `<parent>_<name>`; top-level → `t_<name>`. If that is still taken → `_2`, then `_3`. (F3.22, G3.10, C3.8)
B26. `item_name(prefix, path, taken)` makes `<prefix>__<parts>`: each path part goes through `safe_name`, `.` becomes `__`, `[]` is dropped. `("reservation", "passengers[].first_name")` → `reservation__passengers__first_name`; `("book_loan", "dueDate")` → `book_loan__due_date`. (F3.90, F3.36, G3.11)
B27. `item_name` result already in `taken` → `_2`, then `_3`. (F3.91)
B28. `names.is_name(s)` is the single test used by `validate` for B13 and B14; no other module re-implements it. (F3.8, F3.23)
B29. Field and arg `path`s are never changed by any naming function: they are the real keys. (F3.36)

### Naming rules at a glance

Summary of B13–B29. The rows above are the rule; this table only collects them.

| function (`names.py`) | rule | example | rows |
|---|---|---|---|
| `is_name(s)` | matches `^[a-z][a-z0-9_]*$` and is not in `RESERVED` | `booking` passes; `Booking` and `sum` fail | B13, B14, B28 |
| `safe_name(s)` | every non-alphanumeric character → `_`; split camelCase (lower or digit before upper; upper run before upper + lower); lower case; `n_` in front when the result does not start with a letter; ASCII only | `getUserDetails` → `get_user_details`; `getURLNow` → `get_url_now`; `2fa` → `n_2fa` | B17, B18 |
| `singular(s)` | `ies` → `y`; `sses` → `ss`; `xes`, `ches`, `shes` drop `es`; ends `ss`, `us`, `is` unchanged; else drop one trailing `s` | `reservations` → `reservation`; `status` unchanged | B24 |
| `tool_names(real_names)` | every real name is taken first; then `safe_name`; a reserved word or `respond` gets `_tool`; a clash gets `_2`, then `_3`; the earlier tool in schema order keeps the plain name | domain tool `respond` → `respond_tool` | B19–B22 |
| `type_name(raw, taken, parent=None)` | `safe_name`, then `singular`; reserved or taken → `<parent>_<name>` when nested, `t_<name>` when top-level; still taken → `_2`, then `_3` | `reservations` → `reservation`; top-level `sums` → `t_sum` | B23, B25 |
| `item_name(prefix, path, taken)` | `<prefix>__<parts>`; each part through `safe_name`; `.` → `__`; `[]` dropped; taken → `_2`, then `_3` | `("reservation", "passengers[].first_name")` → `reservation__passengers__first_name` | B26, B27 |
| none | field and arg `path`s are never renamed | `dueDate` stays the arg path | B29 |

### Types and fields

B30. A field `value_type` is one of `string integer number boolean object list any`; any other value → problem. (F3.20)
B31. A field or arg `enum` is a non-empty list of scalars (string, number, bool); an empty list or a nested value → problem. (F3.20)
B32. Field paths in one type are valid and unique. A valid path is dotted parts, each part a non-empty name, a part may end in `[]`. (F3.20)
B33. `id_field` is one of the type's field paths; each `foreign_keys` key is a field path and each value an existing type. (F3.2, F3.1)
B34. `nested_in.type` exists, is not the type itself, and `nested_in.path` is a field path of that type. (F3.1)
B35. `original` on a type holds the source name when it differs from `name`; it is optional text and has no other check. (F3.21)

### Tool kinds and real names

B36. Tool `kind` is `read`, `write` or `respond`. `writes` is true exactly when `kind` is `write`; otherwise → problem. (F3.28)
B37. On load, a tool with no `kind` gets `write` if `writes` is true, else `read`. `save` always writes `kind`. (F3.28)
B38. At most one tool has kind `respond`; its args are exactly `[text: string]`. (F1.2, F3.28)
B39. `original` on a tool holds the real name the agent calls when it differs from `name`. [S12] The returned `Tool` carries `name`, `kind`, `effect`, `target_type`, `target_arg`, `args` (each with `path`, `refers_to`, `owner`). `tool_by_real(real)` finds a tool whose `original` equals `real`, else whose `name` equals `real` when it has no `original`. A miss returns None. So `tool_by_real("respond")` returns the generic respond tool when no real tool has the real name `respond`. That tool is the reply action, not a callable tool: a caller that resolves a call step treats a hit of kind `respond` as a miss (guard decision table). [AR-C2-R1] (F3.30)
### O methods and the naming seam

B67. `unknown_effect_tools()` returns the real names (`original`, else `name`) of write tools whose `effect` is null, in `tools` order. [S13]
B68. `from_dict` accepts keys in any order; `to_dict` and `save` always write the fixed order. `draft.merge` grows O through `to_dict` then `from_dict`; there is no `O.with_added`. [S14]
B69. Naming rules live in `names` only; `stage0` calls `names.safe_name`, `names.singular`, `names.type_name`, `names.item_name`, and `names.tool_names` once with the whole list. [S15]
### Tool lookup, args and effects

B40. `tool(name)` matches `name` only, never `original`. (F3.30)
B41. Arg keys are `path`, `value_type`, optional `enum`, optional `refers_to`, optional `owner` (bool, default false). (F3.40)
B42. Arg paths in one tool are valid and unique; `refers_to` names a type; `owner` is true only when `refers_to` is set; at most one arg per tool has `owner` true. A violation → problem. (F3.46)
B43. A read tool and `respond` carry no `effect`, `target_type`, `target_arg`, `target_source`; on `save` those keys are left out. A read tool keeps its args, with `refers_to` where it has one. (F3.29)
B44. A write tool has `effect` in `create`, `update`; cancel and delete count as `update`. `target_type` is a type. Exception: the unknown-effect form, where `effect`, `target_type`, `target_arg`, `target_source` are all null, is valid. Partly null is a problem. `specs/O_format.md` allows the same form (its "Unknown-effect form" paragraph and validation rule 3). [S9, A1; edits_FMT OF-3, OF-7] (F3.61)
B45. `effect: update`: `target_arg` is an arg whose `refers_to` equals `target_type`; `target_source` is `foreign_key` or `tagged`. A null `target_source` on an update → problem (outside the all-null form, B44). [S9] (F3.62)
B46. `effect: create`: `target_arg` and `target_source` are null. A non-null → problem. In the all-null form the four fields are null together; any one null with another set → problem. [S9] (F3.61, F3.62)
B47. `actions()` returns every tool of every kind, in `tools` order. (F1.2)

### Subtypes and items

B48. A subtype `parent` is a type or another subtype; rules on the parent reach the subtype through edge `subtype_of`. (F3.95)
B49. A subtype `test` has exactly one of `expr` or `item`. Both or none → problem. `item` names an existing `non_code` item. (F3.96, C3.2)
B50. Every added record (added item, helper, subtype with provenance `added`) has `sentences` with at least one id matching `S<n>`; a `layer0` subtype has `sentences` empty. (F3.1)
B51. `derived_from` names exist, no self name, no repeats. A helper has no `derived_from`; no `derived_from` names a helper. Layer-0 items have no `sentences` and no `derived_from`. (F3.97)
B52. Item `provenance` is fixed by kind: `db_field`, `call_arg`, `target_id`, `log_event` are `layer0`; `code`, `non_code`, `helper` are `added`. A mismatch → problem. (F3.7, F3.1)
B53. Kind references hold: `db_field.type` is a type and `path` one of its fields; `call_arg.tool` is any action and `path` one of its args; `target_id.tool` is a write tool with `effect: update`; `log_event.tool` is a tool and `arg` null or one of its args; `ok` is true, false or null. (F3.1)
B54. `non_code` items: `question` and `second` non-empty, `quote_from` in `user agent either`, `key_args` has at most 2 distinct names, each a `call_arg` or `target_id` item, all of one action, `on_unclear` in `block allow` (a missing one reads as `block`). `skip` set → `skip_value` is a bool. `skip` null with `skip_value` a bool is valid and means "cleared skip" (the value stays on the item); there is no `cleared_skip_value` key. `skip` null and `skip_value` null is valid. `skip` set with `skip_value` null → problem. `specs/O_format.md` states the same skip rule (its `non_code` keys and validation rule 5). [S10, A2; edits_FMT OF-6, OF-8] (F3.1, F4.151)
B55. `code` items: `value_type` valid. (F3.1)
### Content check seam

B56. `derived_from` of a `code` item equals exactly the O names its `expr` uses; helpers called and `key_args` are not listed. This is computed with `content_check`; with `content_check=None`, `validate` does not run it. [A1-X27] (F3.97)
B57. `validate(o, content_check=f)` appends the `OProblem`s of `f(o)` to its own, after the structure problems. [A1-X28] `validate` passes the whole O to `f` and appends its result unfiltered; `f` skips broken records. [A1-X28] There is no default for `content_check`; callers pass `formula.content_problems`, or `None` on purpose (stage0 only). [A1-X27, L5] Expression syntax, helper calls, helper static check, and the `derived_from` = names-used test are `f`'s job. (F3.97, F7.11)
### References and lookups

B58. A reference cycle over `subtype_of`, `derived_from` and subtype-test references → problem naming the cycle. (F3.95)
B59. `edges()` returns `(edge kind, from, to)` with edge kind `subtype_of`, `derived_from` or `subtype_test` (a subtype whose test is `{"item": name}`), in file order. [AR-ontology-4] (F3.95)
B60. `value_type(name)` is the field type for a `db_field`, the arg type for `call_arg` and `target_id`, `boolean` for `log_event`, `non_code` and subtypes, the item's own `value_type` for `code`, and None for a helper or an unknown name. A name in an item's `derived_from` is not looked up here. (F3.1)
B61. `wording_warnings(o)` returns one `OProblem` (`field="second"`) per `non_code` item whose `second` equals `question` (case and spacing ignored) or is not shorter. These are warnings only; `validate` does not list them. [S11] (F3.1)

### The 9 kinds at a glance

`O.kind(name)` returns one of 9 kinds. All 9 share one namespace (B15). Tools are not a kind and are not in the namespace (B16). The rows below are the rule; this table only collects them.

| kind | made by | provenance | own keys | `value_type(name)` | layer-0 name | may be broken |
|---|---|---|---|---|---|---|
| `type` | stage0 | no key | Type keys (Files) | None (B60 does not list types; the code returns None) | stage0 `names.type_name` | no |
| `subtype` | Stage 1 | `layer0` or `added` (B50) | Subtype keys (Files) | `boolean` | not made by stage0 | yes (B62) |
| `db_field` | stage0 | `layer0` | `type`, `path` | the field's `value_type` | `{type}__{path}` | no (B64) |
| `call_arg` | stage0 | `layer0` | `tool`, `path` | the arg's `value_type` | `{tool}__{path}` | no (B64) |
| `target_id` | stage0 | `layer0` | `tool` | the `value_type` of the tool's `target_arg` | `{tool}__target` | no (B64) |
| `log_event` | stage0 | `layer0` | `tool`, `arg`, `ok` | `boolean` | `{tool}__ok_call` or `{tool}__{arg}_ok_call` | no (B64) |
| `code` | Stage 1 | `added` | `expr`, `value_type`, `broken`, `broken_reason` | its own `value_type` | none | yes (B62) |
| `non_code` | Stage 1 | `added` | `question`, `second`, `quote_from`, `key_args`, `skip`, `skip_value`, `on_unclear`, `broken`, `broken_reason` | `boolean` | none | yes (B62) |
| `helper` | Stage 1 | `added` | `params`, `docstring`, `python` | None | none | no (B64) |

### Broken records

B62. A `code` item, a `non_code` item or a subtype may carry `broken: true` and a non-empty `broken_reason` (text; null otherwise). Broken without a reason → problem. (F7.10)
B63. On a broken record `expr`, `value_type`, `question`, `second`, `quote_from`, `test` may be missing or null; `from_dict` accepts that. (F7.10)
B64. `broken` and `broken_reason` are listed keys on every item kind. `from_dict` accepts them on any item. `validate` reports a `broken` problem on a helper or a layer-0 item with `broken: true`. `save` still omits them there (B66). [AR-ontology-1] (F7.10)
B65. `validate` skips content checks of a broken record: expression, question, `second`, `quote_from`, helper calls, `derived_from` = names used, `value_type`, `test`. It still checks name, provenance, sentences, parent, that `derived_from` names exist, and cycles. (F7.11)
### Problem codes

B70. [A1-X23] `OProblem.code` map: `shape`: B11. `name`: B13, B14. `namespace`: B15, B16 (including the tool `name` = other tool's `original` check). `type`: B30, B31, B32. `reference`: B33, B34, B48, B53. `tool`: B36, B38, B42–B46. `item`: B49–B52, B54, B55. `cycle`: B58. `broken`: B62, B64. Codes from `content_check` are set by formula B45 (`Problem.kind`, `helper_static`, `derived_from`, or `bad_record`) [L2].
### Broken records: defaults on save

B66. `broken` is false and `broken_reason` null when absent. `save` writes both on subtypes, `code` and `non_code` items, and omits them elsewhere. (F7.10)

## Files

One file: `<run>/O.json` (written by `build`/`stage0`, read by every later module). Top-level keys in this order:

| key | type | required |
|---|---|---|
| `schema_version` | int, 1 | yes |
| `domain` | text | yes |
| `about` | text or null | optional |
| `types` | list of Type | yes |
| `subtypes` | list of Subtype | yes |
| `tools` | list of Tool | yes |
| `items` | list of Item | yes |

**Type**: `name`, `id_field`, `fields` (list of `{path, value_type, enum?}`), `foreign_keys` ({field path: type name}), `nested_in` (optional `{type, path}`), `about` (optional), `original` (optional).

**Tool**: `name`, `writes`, `kind`, `original?`, `args` (list of `{path, value_type, enum?, refers_to?, owner}`), then for write tools only `effect`, `target_type`, `target_arg`, `target_source`, then `about?`. A write tool may carry all four as null (unknown effect). [S9] `save` writes `owner` on every arg.

**Subtype**: `name`, `parent`, `test` (`{"expr": text}` or `{"item": name}`), `provenance` (`layer0`/`added`), `sentences`, `about?`, `broken`, `broken_reason`.

**Item** common keys, in order: `name`, `kind`, `provenance`, `sentences`, `derived_from`, `about?`, then the kind's own keys:

| kind | own keys, in order |
|---|---|
| `db_field` | `type`, `path` |
| `call_arg` | `tool`, `path` |
| `target_id` | `tool` |
| `log_event` | `tool`, `arg`, `ok` |
| `code` | `expr`, `value_type`, `broken`, `broken_reason` |
| `non_code` | `question`, `second`, `quote_from`, `key_args`, `skip`, `skip_value`, `on_unclear`, `broken`, `broken_reason` |
| `helper` | `params`, `docstring`, `python` |

`skip` null with `skip_value` a bool is valid (cleared skip). [S10]
Every kind also accepts `broken` and `broken_reason` (B64); only `code` and `non_code` list them as own keys and save them. [AR-ontology-1]

Layer-0 item names (made by `stage0` through `names.item_name`): `db_field` `{type}__{path}`, `call_arg` `{tool}__{path}`, `target_id` `{tool}__target`, `log_event` `{tool}__ok_call` or `{tool}__{arg}_ok_call`. (F3.90)

Example (shape only; more in `specs/O_format.md`):
```json
{"schema_version": 1, "domain": "toy", "about": null,
 "types": [{"name": "booking", "id_field": "booking_id",
   "fields": [{"path": "booking_id", "value_type": "string"}, {"path": "fare", "value_type": "number"}],
   "foreign_keys": {}}],
 "subtypes": [],
 "tools": [{"name": "respond", "writes": false, "kind": "respond",
   "args": [{"path": "text", "value_type": "string", "owner": false}]}],
 "items": [{"name": "booking__fare", "kind": "db_field", "provenance": "layer0",
   "sentences": [], "derived_from": [], "type": "booking", "path": "fare"}]}
```

No other file is read or written. `ontology` never reads `data/`, tag files or policy text.

## Errors and exit codes

| class | raised by | when |
|---|---|---|
| `OntologyFormatError` | `from_dict`, `load` | wrong shape, unknown or missing key, bad JSON; carries `.problems` |
| `OSError` | `load`, `save` | file missing or not writable (not wrapped) |
| none | `validate`, `validate_dict`, `wording_warnings` | never raise; return `list[OProblem]` |

`ontology` has no exit codes; `build` maps `OntologyFormatError` and a non-empty `validate` result to its own exit codes.

## Not in scope

| behavior | module |
|---|---|
| Building types, FKs, tools, layer-0 items from DB data; deciding what to name (it calls `names.*`) | `stage0` |
| Expression check, names used by an expression, `derived_from` = names used | `formula` (through `content_check`) |
| Helper static check | `helpers` (through `content_check`) |
| Applying a Stage 1 draft, rendering a question | `draft` |
| Binding a bare name to a DB row at a pending action | `stage2` (P8 compile) |
| Reading tool schemas, reading tag files | `envload`, `tagger` |
| Writing `O.json` into the run folder and clearing old files | `build` |

## Seam requests: settled by S9–S15, S22

- `content_problems(o) -> list[OProblem]` lives in `formula` (S22). `build`, `draft_checks` and `stage2` pass it as `content_check`. It covers B56 and the expression, `skip`, helper and subtype-test checks, and skips broken records itself. `ontology` cannot import `formula`. [S11, S22]
- `stage0` uses `names.*` only and calls `names.tool_names` once for all tools. [S15]

covers: F3.1, F3.2, F3.5, F3.7, F3.8, F3.9, F3.10, F3.20, F3.21, F3.22, F3.23, F3.26, F3.28, F3.29, F3.30, F3.32, F3.33, F3.34, F3.35, F3.36, F3.40, F3.46, F3.61, F3.62, F3.90, F3.91, F3.95, F3.96, F3.97, F7.10, F7.11, F1.2, F2.9
