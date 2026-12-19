# Cases: ontology

Contract: `RB/contracts/ontology.md`. Facts: F3.1 F3.2 F3.5 F3.7-F3.10 F3.20-F3.23 F3.26 F3.28-F3.30 F3.32-F3.36 F3.40 F3.46 F3.61 F3.62 F3.90 F3.91 F3.95-F3.97 F7.10 F7.11 F1.2 F2.9 (plus G3.x, C3.x, F4.151 named by the contract).
Public names: `v5.ontology` (`from_dict load save validate validate_dict wording_warnings O OProblem OntologyFormatError`, methods of `O`), `v5.ontology.names` (`RESERVED is_name safe_name singular tool_names type_name item_name`).
Notation: "BASE with X" = deep copy of fixture `BASE_IN`, then edit X. `V(d)` = `validate(from_dict(d), content_check=None)`. "problem(code)" = at least one `OProblem` with that `code`, and no other code unless stated. `taken` args are plain sets.

## Fixtures

`BASE_IN` (dict, input to `from_dict`; valid, `V(BASE_IN) == []`):
```python
BASE_IN = {
 "schema_version": 1, "domain": "toy",
 "types": [
  {"name": "user", "id_field": "user_id",
   "fields": [{"path": "user_id", "value_type": "string"},
              {"path": "membership", "value_type": "string", "enum": ["regular", "vip"]},
              {"path": "cards[].card_id", "value_type": "string"}],
   "foreign_keys": {}},
  {"name": "booking", "id_field": "booking_id",
   "fields": [{"path": "booking_id", "value_type": "string"},
              {"path": "user_id", "value_type": "string"},
              {"path": "fare", "value_type": "number"},
              {"path": "seats", "value_type": "list"}],
   "foreign_keys": {"user_id": "user"}}],
 "subtypes": [
  {"name": "vip_member", "parent": "user", "test": {"expr": "user__membership == 'vip'"},
   "provenance": "added", "sentences": ["S2"]}],
 "tools": [
  {"name": "get_booking", "writes": False, "kind": "read",
   "args": [{"path": "booking_id", "value_type": "string", "refers_to": "booking", "owner": False}]},
  {"name": "change_booking", "writes": True, "kind": "write",
   "args": [{"path": "booking_id", "value_type": "string", "refers_to": "booking", "owner": False},
            {"path": "new_fare", "value_type": "number", "owner": False}],
   "effect": "update", "target_type": "booking", "target_arg": "booking_id", "target_source": "foreign_key"},
  {"name": "open_booking", "writes": True, "kind": "write",
   "args": [{"path": "user_id", "value_type": "string", "refers_to": "user", "owner": True},
            {"path": "fare", "value_type": "number", "owner": False}],
   "effect": "create", "target_type": "booking", "target_arg": None, "target_source": None},
  {"name": "respond", "writes": False, "kind": "respond",
   "args": [{"path": "text", "value_type": "string", "owner": False}],
   "about": "Generic action: the agent's message to the user."}],
 "items": [
  {"name": "user__membership", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "user", "path": "membership"},
  {"name": "booking__fare", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "booking", "path": "fare"},
  {"name": "change_booking__booking_id", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "change_booking", "path": "booking_id"},
  {"name": "change_booking__new_fare", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "change_booking", "path": "new_fare"},
  {"name": "change_booking__target", "kind": "target_id", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "change_booking"},
  {"name": "get_booking__booking_id_ok_call", "kind": "log_event", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "get_booking", "arg": "booking_id", "ok": True},
  {"name": "fare_goes_up", "kind": "code", "provenance": "added", "sentences": ["S3"], "derived_from": ["change_booking__new_fare", "booking__fare"],
   "expr": "change_booking__new_fare > booking__fare", "value_type": "boolean"},
  {"name": "user_approved_fare_increase", "kind": "non_code", "provenance": "added", "sentences": ["S3", "S4"], "derived_from": ["fare_goes_up"],
   "question": "Did the user approve paying the higher fare?", "second": "Did the user OK the higher fare?",
   "quote_from": "user", "key_args": ["change_booking__new_fare"], "skip": "not fare_goes_up", "skip_value": True, "on_unclear": "block"},
  {"name": "hours_between", "kind": "helper", "provenance": "added", "sentences": ["S5"], "derived_from": [],
   "params": ["start", "end"], "docstring": "Hours from start to end (ISO 8601 texts).",
   "python": "from datetime import datetime\n\n\ndef hours_between(start, end):\n    a = datetime.fromisoformat(start)\n    b = datetime.fromisoformat(end)\n    return (b - a).total_seconds() / 3600\n"},
  {"name": "booked_long_ago", "kind": "code", "provenance": "added", "sentences": ["S5"], "derived_from": [],
   "expr": "hours_between(args['booked_at'], today) > 24", "value_type": "boolean"}]}
```
`BASE_CANON` = `BASE_IN` as `to_dict` writes it: top-level `"about": None` added after `domain`; on `vip_member`, `fare_goes_up`, `booked_long_ago`, `user_approved_fare_increase` add `"broken": False, "broken_reason": None` as the last keys; nothing else changes. Key order = the Files tables of the contract (top: schema_version, domain, about, types, subtypes, tools, items).
`NOOP_CC = lambda o: []`. `SPY_CC` = records its argument and returns `[OProblem(None, None, "derived_from", "cc problem")]`.
`BROKEN_CODE` = `{"name":"bad_code","kind":"code","provenance":"added","sentences":["S9"],"derived_from":[],"broken":True,"broken_reason":"draft failed"}` (no `expr`, no `value_type`).

## Cases

### Shape, load, save
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ONT-1 | B1 | `from_dict(BASE_IN)` | returns `O`; `o.domain == "toy"`; `len(o.types)==2`, `len(o.tools)==4`, `len(o.items)==10`, `o.schema_version == 1`, `o.about is None` | F3.2 |
| ONT-2 | B1 | BASE with extra top key `"extra": 1` | `OntologyFormatError`; `.problems` has a line containing `extra` | F3.2 |
| ONT-3 | B1 | BASE with unknown key `"zzz"` on `types[0]` | `OntologyFormatError`; a problem names `zzz` | F3.2 |
| ONT-4 | B1 | BASE with unknown key `"zzz"` on `types[0].fields[0]` | `OntologyFormatError`; a problem names `zzz` | F3.2 |
| ONT-5 | B1 | BASE with unknown key `"zzz"` on `tools[0]` | `OntologyFormatError`; a problem names `zzz` | F3.2 |
| ONT-6 | B1 | BASE with unknown key `"zzz"` on `tools[0].args[0]` | `OntologyFormatError`; a problem names `zzz` | F3.2 |
| ONT-7 | B1 | BASE with unknown key `"zzz"` on `subtypes[0]` | `OntologyFormatError`; a problem names `zzz` | F3.2 |
| ONT-8 | B1 | BASE with unknown key `"zzz"` on a `db_field` item | `OntologyFormatError`; a problem names `zzz` | F3.2 |
| ONT-9 | B1 | BASE with key `"expr"` added on a `db_field` item (a key of another kind) | `OntologyFormatError`; a problem names `expr` | F3.2 |
| ONT-10 | B1 | BASE with two unknown keys `"a1"` and `"a2"` on `types[0]` | `.problems` has one line for `a1` and one for `a2` (at least 2 lines) | F3.2 |
| ONT-11 | B2 | BASE without top key `types` | `OntologyFormatError`; a problem line contains `types` | F3.2 |
| ONT-12 | B2 | BASE without `types[1].id_field` | `OntologyFormatError`; a problem line contains `id_field` and `types` | F3.2 |
| ONT-13 | B2 | BASE without `tools[1].args[0].path` | `OntologyFormatError`; a problem line contains `path` and `args` | F3.2 |
| ONT-14 | B2 | BASE without `items[6].expr` (a non-broken `code` item) | `OntologyFormatError`; a problem line contains `expr` | F3.2 |
| ONT-15 | B2 | BASE without `domain` | `OntologyFormatError`; a problem line contains `domain` | F3.2 |
| ONT-16 | B2 | BASE without top `about` | no error; `o.about is None` | F3.2 |
| ONT-17 | B3 | BASE with `schema_version` = 2 | `OntologyFormatError` | F3.2 |
| ONT-18 | B3 | BASE with `schema_version` = `True` | `OntologyFormatError` | F3.2 |
| ONT-19 | B3 | BASE with `schema_version` = `1.0` | `OntologyFormatError` | F3.2 |
| ONT-20 | B3 | BASE with `schema_version` = `"1"` | `OntologyFormatError` | F3.2 |
| ONT-21 | B4 | BASE with `types` = `{}` (a dict) | `OntologyFormatError` | F3.2 |
| ONT-22 | B4 | BASE with `items` = `None` | `OntologyFormatError` | F3.2 |
| ONT-23 | B4 | BASE with `domain` = 5 | `OntologyFormatError` | F3.2 |
| ONT-24 | B4 | BASE with `about` = 5 | `OntologyFormatError` | F3.2 |
| ONT-25 | B4 | BASE with `about` = `"a note"` | no error; `o.about == "a note"` | F3.2 |
| ONT-26 | B4 | BASE with `about` = `None` | no error; `o.about is None` | F3.2 |
| ONT-27 | B5 | file `O.json` containing `{not json` → `load(path)` | `OntologyFormatError`; `len(.problems) == 1` | F3.1, F2.9 |
| ONT-28 | B5 | file containing `[]` | `OntologyFormatError`; `len(.problems) == 1` | F3.1, F2.9 |
| ONT-29 | B5 | file containing `json.dumps(BASE_IN)` | returns an `O`; `o.to_dict()` equals `BASE_CANON` | F3.1 |
| ONT-30 | error table | `load(tmp/"missing.json")` | `OSError` (not `OntologyFormatError`) | F3.1 |
| ONT-31 | B5 | `load` accepts a `str` path and a `Path` | both give equal `to_dict()` | F3.1 |
| ONT-32 | B6 | BASE with unknown key `"zzz"` on `types[0]`, and without `domain`, and `schema_version` = 2 | `OntologyFormatError`; `len(.problems) >= 3` | F3.10 |
| ONT-33 | B7 | `save(from_dict(BASE_IN), p)`; read text | `text.endswith("}\n")` and not `endswith("\n\n")`; `text.startswith('{\n  "schema_version": 1,\n  "domain": "toy",\n  "about": null,')` | F3.10 |
| ONT-34 | B7 | same file, `json.loads` | `list(d)` == `["schema_version","domain","about","types","subtypes","tools","items"]`; `d == BASE_CANON` | F3.10 |
| ONT-35 | B7 | BASE with top key order reversed in the input dict → save | saved top key order is still the fixed order | F3.10 |
| ONT-36 | B7 | saved Type keys | `list(types[0])` == `["name","id_field","fields","foreign_keys"]`; with `about` and `original` set, the keys end `..., "foreign_keys", "about", "original"` (`nested_in`, when set, comes right after `foreign_keys`) | F3.10 |
| ONT-37 | B7 | save twice to two files | the two files are byte-identical | F3.10 |
| ONT-38 | B7 | saved Tool key order for `change_booking` | `["name","writes","kind","args","effect","target_type","target_arg","target_source"]`; with `original` set it comes after `kind` and before `args`; with `about` set it is last | F3.10 |
| ONT-39 | B7 | saved item keys, `fare_goes_up` and `user_approved_fare_increase` | code: `["name","kind","provenance","sentences","derived_from","expr","value_type","broken","broken_reason"]`; non_code: `["name","kind","provenance","sentences","derived_from","question","second","quote_from","key_args","skip","skip_value","on_unclear","broken","broken_reason"]` | F3.10, F7.10 |
| ONT-40 | B7 | saved keys of the other kinds | db_field `[... "type","path"]`; call_arg `[... "tool","path"]`; target_id `[... "tool"]`; log_event `[... "tool","arg","ok"]`; helper `[... "params","docstring","python"]` (common keys first) | F3.10 |
| ONT-41 | B7 | `save` writes `owner` on every arg | each arg dict in saved `tools` has key `owner` (bool) | F3.10, F3.40 |
| ONT-42 | B8 | `o = from_dict(BASE_IN)`; `save`; `load` | `load(p).to_dict() == o.to_dict()` | F3.10 |
| ONT-43 | B8 | `load(p)` then `save(.., p2)` | bytes of p2 == bytes of p | F3.10 |
| ONT-44 | B68 | `from_dict` of BASE with every dict's keys in reverse order (types, tools, args, items, top) | no error; `to_dict()` equals `BASE_CANON` | F3.10 |
| ONT-45 | B9 | `save` of an O from BASE with `items[0].name` = `"BAD NAME"` (`from_dict` accepts, `validate` would not) | file written; no exception | F3.10 |
| ONT-46 | B9 | `save` of an O with a broken code item `BROKEN_CODE` added | file written; `load` of it keeps `broken` true | F3.10, F7.10 |
| ONT-47 | B9 | `save(o, tmp/"nodir"/"O.json")` where `nodir` does not exist | `OSError`; not `OntologyFormatError` | F3.10 |
| ONT-48 | B10 | `V(BASE_IN)` | `[]` | F3.10 |
| ONT-49 | B10 | `o = from_dict(BASE_IN)`; `t = dataclasses.replace(o.types[0], fields=None, name=5)`; `o2 = dataclasses.replace(o, types=[t] + o.types[1:])` | `validate(o2, content_check=None)` returns a `list` of `OProblem`; does not raise | F3.10 |
| ONT-50 | B10 | `validate` returns `OProblem` instances | for BASE with `types[0].name` = `"User"`: every element is an `OProblem`; each has `code` a `str`, `text` a non-empty `str` | F3.10 |
| ONT-51 | B11 | `validate_dict(BASE_IN, content_check=None)` | `[]` | F3.10 |
| ONT-52 | B11 | `validate_dict` of BASE with unknown key `"zzz"` on top | exactly the problems with `record is None`, `field is None`, `code == "shape"`; the `text`s equal `OntologyFormatError.problems` that `from_dict` gives for the same dict; no exception | F3.10 |
| ONT-53 | B11 | `validate_dict` of a dict with a meaning error (type name `"User"`) | `code == "name"` (a meaning problem, not `shape`) | F3.10 |
| ONT-54 | B11 | `validate_dict({}, content_check=None)` | non-empty list, all `code == "shape"`; no exception | F3.10 |
| ONT-55 | B12 | BASE; `hours_between` and `booked_long_ago` and `user__membership` are never used by any other record | `V(BASE_IN) == []`; `from_dict(BASE_IN).items` still has all 10 items | F3.5, F2.9 |
| ONT-56 | B12 | BASE with one more unused `db_field` item `user__user_id` | `V(...) == []`; saved file still has the item | F3.5 |

### Names (validate)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ONT-57 | B13 | BASE with type `user` renamed `User` (and `foreign_keys`/refs left unchanged) | has an `OProblem` with `code == "name"` and `record == "User"` (other codes may appear: the old refs to `user` now dangle) | F3.8, F2.9 |
| ONT-58 | B13 | BASE with item `booking__fare` renamed `Booking__fare` | has an `OProblem` with `code == "name"`, `record == "Booking__fare"` | F3.8 |
| ONT-59 | B13 | BASE with subtype `vip_member` renamed `vip-member` | has `code == "name"` | F3.8, C3.1 |
| ONT-60 | B13 | BASE with item renamed `_fare` (starts with `_`) | has `code == "name"` | F3.8 |
| ONT-61 | B13 | BASE with item renamed `1fare` | has `code == "name"` | F3.8 |
| ONT-62 | B13 | BASE with item renamed `fare2` (digit inside) | no `name` problem | F3.8 |
| ONT-63 | B14 | BASE with `booked_long_ago` renamed `args` | has `code == "name"`, `record == "args"` | F3.23 |
| ONT-64 | B14 | BASE with subtype `vip_member` renamed `date` | has `code == "name"` | F3.23 |
| ONT-65 | B14 | BASE with item `booked_long_ago` renamed `class` | has `code == "name"` | F3.23 |
| ONT-66 | B14 | each of `today db db_all shown shown_all events date len sum any all item get self this` as an item name (one O each) | each has a `name` problem | F3.23 |
| ONT-67 | B14 | item named `AND`, `OR`, `NOT` (one O each) | each has a `name` problem | F3.23 |
| ONT-68 | B14 | item named `none`, then item named `true` (one O each, lower case, not keywords) | no `name` problem for either | F3.23 |
| ONT-69 | B15 | BASE with a type named `fare_goes_up` (same as a code item) | has `code == "namespace"`; `text` contains both `type` and `code` | F3.9 |
| ONT-70 | B15 | BASE with two items named `booking__fare` | has `code == "namespace"` | F3.9 |
| ONT-71 | B15 | BASE with subtype named `user` (same as a type) | has `code == "namespace"` | F3.9 |
| ONT-72 | B16 | BASE with two tools named `get_booking` | has `code == "namespace"` | F3.9 |
| ONT-73 | B16 | BASE with tool `get_booking` renamed `GetBooking` | has an `OProblem` with `code == "namespace"` | F3.9 |
| ONT-74 | B16 | BASE with tool `get_booking` given `original: "x"` and tool `open_booking` renamed `x` | has `code == "namespace"` (a tool `name` equals another tool's `original`) | F3.9, F3.7 |
| ONT-75 | B16 | BASE with two read tools appended: `{"name": "booking", "writes": False, "kind": "read", "args": []}` and the same with name `fare_goes_up` | no problem for these (tools are not in the item namespace); `V == []` | F3.9 |
| ONT-76 | B28 | `names.is_name` on `"fare"`, `"a1_b"`, `"x"` | `True` for each | F3.8 |
| ONT-77 | B28 | `names.is_name` on `""`, `"Fare"`, `"1a"`, `"_a"`, `"a-b"`, `"a b"`, `"é"` | `False` for each | F3.8 |
| ONT-78 | B28 | `names.is_name` on every word of `names.RESERVED`, on `"class"`, `"if"`, `"None"`, `"AND"` | `False` for each | F3.23 |
| ONT-79 | B14 | `names.RESERVED` | is a `frozenset`; contains `args today db db_all shown shown_all events date len sum any all item get self this AND OR NOT class def import` | F3.23 |
| ONT-80 | B29 | `from_dict` then `save` of a type with field path `dueDate` and `cards[].CardId`, tool arg path `newFare` | the saved paths are unchanged (`dueDate`, `cards[].CardId`, `newFare`) | F3.36 |

### Naming functions
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ONT-81 | B17 | `safe_name("getUserDetails")` | `"get_user_details"` | F3.32 |
| ONT-82 | B17 | `safe_name("get-user.details")` | `"get_user_details"` | F3.32 |
| ONT-83 | B17 | `safe_name("already_safe")` | `"already_safe"` | F3.32 |
| ONT-84 | B17 | `safe_name("9lives")` | `"n_9lives"` | F3.32 |
| ONT-85 | B17 | `safe_name("_x")` | `"n__x"` (`_` stays `_`; the result does not start with a letter, so `n_` goes in front) | F3.32 |
| ONT-86 | B17 | `safe_name("UPPER")` | `"upper"` | F3.32 |
| ONT-87 | B17 | `safe_name("User Name")` | `"user_name"` | F3.32 |
| ONT-88 | B17 | `safe_name("dueDate")` | `"due_date"` | F3.32, F3.36 |
| ONT-89 | B17 | `safe_name("café")` (non-ASCII) | result matches `^[a-z0-9_]+$` (ASCII only) | F3.32 |
| ONT-90 | B18 | `safe_name("getURLNow")` | `"get_url_now"` | F3.32 |
| ONT-91 | B18 | `safe_name("HTMLParser")` | `"html_parser"` | F3.32 |
| ONT-92 | B18 | `safe_name("userID")` | `"user_id"` | F3.32 |
| ONT-93 | B18 | `safe_name("item2Name")` | `"item2_name"` (split between a digit and a following upper-case letter) | F3.32 |
| ONT-94 | B18 | `safe_name("URL")` | `"url"` | F3.32 |
| ONT-95 | B19 | `tool_names(["getUserDetails", "searchFlights"])` | `{"getUserDetails": "get_user_details", "searchFlights": "search_flights"}`; `list(result)` in that order | F3.32, G3.7 |
| ONT-96 | B19 | `tool_names([])` | `{}` | F3.32 |
| ONT-97 | B19 | `tool_names(["z_last", "a_first"])` | keys in schema order `["z_last","a_first"]` (not sorted) | F3.32 |
| ONT-98 | B19 | `tool_names(["a"])` | `{"a": "a"}` | G3.7 |
| ONT-99 | B20 | `tool_names(["get-user", "get_user"])` | `{"get-user": "get_user_2", "get_user": "get_user"}` (a safe name never equals another tool's real name) — see Q1 | F3.35, G3.18 |
| ONT-100 | B20 | `tool_names(["Foo", "foo"])` | `"foo"` maps to `"foo"`; `"Foo"` maps to a name that is not `"foo"` (`"foo_2"`) | F3.35 |
| ONT-101 | B20 | `tool_names(["searchX", "search_x_2", "search-x"])` | all three values distinct; no value equals a real name of another tool; `"search_x_2"` → `"search_x_2"` | F3.35, G3.18 |
| ONT-102 | B21 | `tool_names(["class"])` | `{"class": "class_tool"}` | F3.33 |
| ONT-103 | B21 | `tool_names(["args", "db", "len"])` | `args_tool`, `db_tool`, `len_tool` | F3.33 |
| ONT-104 | B21 | `tool_names(["respond"])` | `{"respond": "respond_tool"}` | F3.26, G3.18 |
| ONT-105 | B21 | `tool_names(["Respond"])` | `{"Respond": "respond_tool"}` | F3.26 |
| ONT-106 | B21 | `tool_names(["AND"])` | `{"AND": "and_tool"}` | F3.33 |
| ONT-107 | B21 | `tool_names(["class", "class_tool"])` | `"class"` → `"class_tool_2"`; `"class_tool"` → `"class_tool"` | F3.33, F3.35 |
| ONT-108 | B22 | `tool_names(["get-user", "get.user"])` | `{"get-user": "get_user", "get.user": "get_user_2"}` | F3.34, G3.8 |
| ONT-109 | B22 | `tool_names(["a-b", "a.b", "a b"])` | values `["a_b", "a_b_2", "a_b_3"]` in order | F3.34, G3.8 |
| ONT-110 | B22 | `tool_names(["pass", "Pass"])` | `{"pass": "pass_tool", "Pass": "pass_tool_2"}` | F3.34 |
| ONT-111 | B24 | `singular("categories")` | `"category"` | F3.22, G3.2 |
| ONT-112 | B24 | `singular("classes")` | `"class"` | F3.22 |
| ONT-113 | B24 | `singular("boxes")`, `singular("churches")`, `singular("dishes")` | `"box"`, `"church"`, `"dish"` | F3.22 |
| ONT-114 | B24 | `singular("status")`, `singular("analysis")`, `singular("class")`, `singular("bus")` | each unchanged | F3.22 |
| ONT-115 | B24 | `singular("bookings")`, `singular("cards")`, `singular("users")` | `"booking"`, `"card"`, `"user"` | F3.22, G3.2 |
| ONT-116 | B24 | `singular("user")`, `singular("data")`, `singular("staff")` | each unchanged | F3.22 |
| ONT-117 | B23 | `type_name("Bookings", set())` | `"booking"` | F3.22, G3.11 |
| ONT-118 | B23 | `type_name("cardHolders", set())` | `"card_holder"` | F3.22 |
| ONT-119 | B23 | `type_name("2fas", set())` | `"n_2fa"` | F3.22 |
| ONT-120 | B23 | `type_name("categories", set())` | `"category"` | F3.22 |
| ONT-121 | B25 | `type_name("books", {"book"})` | `"t_book"` | F3.22, C3.8 |
| ONT-122 | B25 | `type_name("books", {"book"}, parent=None)` | `"t_book"` (same as above) | F3.22 |
| ONT-123 | B25 | `type_name("passengers", {"passenger"}, parent="reservation")` | `"reservation_passenger"` | F3.22, G3.10 |
| ONT-124 | B25 | `type_name("Items", set())` (singular `item` is reserved) | `"t_item"` | F3.22 |
| ONT-125 | B25 | `type_name("dates", set(), parent="booking")` | `"booking_date"` | F3.22, G3.10 |
| ONT-126 | B25 | `type_name("books", {"book", "t_book"})` | `"t_book_2"` | F3.22 |
| ONT-127 | B25 | `type_name("books", {"book", "t_book", "t_book_2"})` | `"t_book_3"` | F3.22 |
| ONT-128 | B25 | `type_name("passengers", {"passenger", "reservation_passenger"}, parent="reservation")` | `"reservation_passenger_2"` | F3.22 |
| ONT-129 | B25 | `type_name("books", set())` does not modify `taken` | `taken == set()` after the call | F3.22 |
| ONT-130 | B26 | `item_name("reservation", "passengers[].first_name", set())` | `"reservation__passengers__first_name"` | F3.90, G3.11 |
| ONT-131 | B26 | `item_name("book_loan", "dueDate", set())` | `"book_loan__due_date"` | F3.90, F3.36 |
| ONT-132 | B26 | `item_name("user", "cards[].card_id", set())` | `"user__cards__card_id"` | F3.90 |
| ONT-133 | B26 | `item_name("booking", "fare", set())` | `"booking__fare"` | F3.90 |
| ONT-134 | B26 | `item_name("a", "b.c.dEf", set())` | `"a__b__c__d_ef"` | F3.90 |
| ONT-135 | B26 | `item_name("t", "items[]", set())` | `"t__items"` (`[]` dropped, nothing left over) | F3.90 |
| ONT-136 | B27 | `item_name("x", "a", {"x__a"})` | `"x__a_2"` | F3.91 |
| ONT-137 | B27 | `item_name("x", "a", {"x__a", "x__a_2"})` | `"x__a_3"` | F3.91 |
| ONT-138 | B27 | `item_name("x", "a", {"other"})` | `"x__a"` | F3.91 |
| ONT-139 | B69 | `names` exports `RESERVED, is_name, safe_name, singular, tool_names, type_name, item_name` | all attributes exist and are callable (RESERVED a frozenset) | F3.32 |

### Types and fields
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ONT-140 | B30 | BASE with `types[1].fields[2].value_type` = `"date"` | problem(code `type`); `record == "booking"` | F3.20 |
| ONT-141 | B30 | BASE with each of `string integer number boolean object list any` as value_type of a field (one O each) | `V == []` for each | F3.20 |
| ONT-142 | B30 | BASE with `change_booking.args[1].value_type` = `"float"` | has a problem with `code` in `{"type", "tool"}` (B30 names fields only; B41 is not in the B70 map) — see Q2 | F3.20 |
| ONT-143 | B31 | BASE with `types[0].fields[1].enum = []` | problem(code `type`) | F3.20 |
| ONT-144 | B31 | BASE with `types[0].fields[1].enum = [["a"]]` | has `code == "type"` | F3.20 |
| ONT-145 | B31 | BASE with `types[0].fields[1].enum = [{"a": 1}]` | has `code == "type"` | F3.20 |
| ONT-146 | B31 | BASE with `types[0].fields[1].enum = ["a", 1, 2.5, True]` | `V == []` | F3.20 |
| ONT-147 | B31 | BASE with `change_booking.args[1].enum = []` | has `code == "type"` (B31 names field and arg enums; B70 maps B31 to `type`) | F3.20 |
| ONT-148 | B32 | BASE with two fields of `booking` both with path `fare` | has `code == "type"` | F3.20 |
| ONT-149 | B32 | BASE with a field path `""` | has `code == "type"` | F3.20 |
| ONT-150 | B32 | BASE with a field path `"a..b"` | has `code == "type"` | F3.20 |
| ONT-151 | B32 | BASE with a field path `"a."` | has `code == "type"` | F3.20 |
| ONT-152 | B32 | BASE with a field path `"[]"` | has `code == "type"` (a part is a non-empty name) | F3.20 |
| ONT-153 | B32 | BASE with field paths `"a.b[].c"` and `"x[]"` added to `booking` | `V == []` | F3.20 |
| ONT-154 | B33 | BASE with `types[0].id_field = "nope"` | problem(code `reference`); `record == "user"` | F3.2, F3.1 |
| ONT-155 | B33 | BASE with `types[1].foreign_keys = {"ghost": "user"}` | problem(code `reference`) | F3.2 |
| ONT-156 | B33 | BASE with `types[1].foreign_keys = {"user_id": "nobody"}` | problem(code `reference`) | F3.2 |
| ONT-157 | B33 | BASE with `types[1].foreign_keys = {"user_id": "booking"}` (own type) | `V == []` (FK to itself is allowed) | F3.1 |
| ONT-158 | B33 | BASE with `types[0].id_field = "cards[].card_id"` | `V == []` (a field path) | F3.1 |
| ONT-159 | B34 | BASE with a third type `seat` (`id_field` `seat_id`, field `seat_id`) and `nested_in = {"type": "booking", "path": "seats"}` | `V == []` | F3.1 |
| ONT-160 | B34 | same, `nested_in.type = "nobody"` | problem(code `reference`) | F3.1 |
| ONT-161 | B34 | same, `nested_in.type = "seat"` (itself) | problem(code `reference`) | F3.1 |
| ONT-162 | B34 | same, `nested_in.path = "nope"` | problem(code `reference`) | F3.1 |
| ONT-163 | B35 | BASE with `types[0].original = "Users"` | `V == []`; after `save` then `load`, `to_dict()["types"][0]["original"] == "Users"` | F3.21 |
| ONT-164 | B35 | BASE with `types[0].original = ""` | `V == []` (no other check) | F3.21 |
| ONT-165 | B35 | `nested_in` round trip | the `seat` type of ONT-159 survives `save` then `load` (the `seat` entry of `load(p).to_dict()["types"]` has `"nested_in": {"type": "booking", "path": "seats"}`) | F3.1 |

### Tools
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ONT-166 | B36 | BASE with `tools[0].kind = "delete"` | problem(code `tool`) | F3.28 |
| ONT-167 | B36 | BASE with `tools[0]` (read) `writes = True` | has `code == "tool"` | F3.28 |
| ONT-168 | B36 | BASE with `tools[1]` (write) `writes = False` | has `code == "tool"` | F3.28 |
| ONT-169 | B36 | BASE with `tools[3]` (respond) `writes = True` | has `code == "tool"` | F3.28 |
| ONT-170 | B37 | BASE with `kind` removed from `tools[0]` (writes False) and `tools[1]` (writes True) | `from_dict` ok; `o.tools[0].kind == "read"`, `o.tools[1].kind == "write"` | F3.28 |
| ONT-171 | B37 | same O, `save` then read the JSON | every tool dict has `kind` | F3.28 |
| ONT-172 | B38 | BASE with a second tool `respond2` of kind `respond` with args `[text]` | has `code == "tool"` | F1.2, F3.28 |
| ONT-173 | B38 | BASE with `respond.args = []` | has `code == "tool"` | F1.2 |
| ONT-174 | B38 | BASE with `respond.args[0].value_type = "integer"` | has `code == "tool"` | F1.2 |
| ONT-175 | B38 | BASE with `respond.args[0].path = "message"` | has `code == "tool"` | F1.2 |
| ONT-176 | B38 | BASE with an extra arg `x` on `respond` | has `code == "tool"` | F1.2 |
| ONT-177 | B38 | BASE with the `respond` tool removed (and no item uses it) | `V == []` (zero respond tools is allowed by the O file) | F1.2 |
| ONT-178 | B39 | `o.tool_by_real("getBooking")` where BASE `tools[0]` has `original: "getBooking"` and name `get_booking` | the tool with `name == "get_booking"` | F3.30 |
| ONT-179 | B39 | `o.tool_by_real("open_booking")` (no `original`) | the tool named `open_booking` | F3.30 |
| ONT-180 | B39 | `o.tool_by_real("get_booking")` where that tool has `original: "getBooking"` | `None` | F3.30 |
| ONT-181 | B39 | `o.tool_by_real("nothing")` | `None` | F3.30 |
| ONT-182 | B39 | returned `Tool` for `change_booking` | `.name == "change_booking"`, `.kind == "write"`, `.effect == "update"`, `.target_type == "booking"`, `.target_arg == "booking_id"`, `args[0].path == "booking_id"`, `args[0].refers_to == "booking"`, `args[0].owner is False` | F3.30 |
| ONT-183 | B40 | `o.tool("getBooking")` with `original: "getBooking"`; and `o.tool("get_booking")` | `None`; then the tool | F3.30 |
| ONT-184 | B40 | `o.tool("respond")`; `o.tool("missing")` | the respond tool; `None` | F3.30 |
| ONT-185 | B67 | BASE: `o.unknown_effect_tools()` | `[]` | F3.61 |
| ONT-186 | B67 | BASE with `open_booking` and `change_booking` both in the all-null form, `change_booking.original = "changeBooking"` | `["changeBooking", "open_booking"]` (in `tools` order, real names) | F3.61 |
| ONT-187 | B67 | BASE with a read tool (effect absent) | the read tool is not listed | F3.61 |
| ONT-188 | B41 | BASE with `owner` removed from every arg | `from_dict` ok; every `Arg.owner is False` | F3.40 |
| ONT-189 | B41 | arg dict with `enum: ["a","b"]`, `refers_to: "booking"` | `Arg.enum == ["a","b"]`, `Arg.refers_to == "booking"` | F3.40 |
| ONT-190 | B42 | BASE with a third arg `{path: new_fare, value_type: number, owner: False}` appended to `change_booking` (changed per D-ontology-1 ruling) | problem(code `tool`) | F3.46 |
| ONT-191 | B42 | BASE with a bad arg path `"a..b"` | has `code == "tool"` | F3.46 |
| ONT-192 | B42 | BASE with `get_booking.args[0].refers_to = "nobody"` | has `code == "tool"` | F3.46 |
| ONT-193 | B42 | BASE with `owner: True` on an arg that has no `refers_to` (`new_fare`) | has `code == "tool"` | F3.46 |
| ONT-194 | B42 | BASE with `open_booking` having two args with `owner: True` (both with `refers_to`) | has `code == "tool"` | F3.46 |
| ONT-195 | B42 | BASE with one owner arg on each of two different tools | `V == []` (at most one per tool) | F3.46 |
| ONT-196 | B43 | BASE with `get_booking.effect = "update"` | has `code == "tool"` | F3.29 |
| ONT-197 | B43 | BASE with `respond.target_type = "booking"` | has `code == "tool"` | F3.29 |
| ONT-198 | B43 | `from_dict(BASE_IN).to_dict()["tools"][0]` and `[3]` | keys: no `effect`, `target_type`, `target_arg`, `target_source`; read tool keeps its args incl. `refers_to` | F3.29 |
| ONT-200 | B44 | BASE with `change_booking.effect = "delete"` | has `code == "tool"` | F3.61 |
| ONT-201 | B44 | BASE with `change_booking.target_type = "nobody"` | has `code == "tool"` | F3.61 |
| ONT-202 | B44 | BASE with `change_booking` effect, target_type, target_arg, target_source all `None`, and item `change_booking__target` removed (else B53 fires, see ONT-256), and `key_args` unchanged | `V == []`; `to_dict()` tool has all four keys with value `None` | F3.61 |
| ONT-203 | B44 | same all-null form on `open_booking` | `V == []` | F3.61 |
| ONT-204 | B44 | `change_booking.effect = None`, others kept | has `code == "tool"` (partly null) | F3.61 |
| ONT-205 | B44 | `change_booking.target_type = None`, others kept | has `code == "tool"` | F3.61 |
| ONT-206 | B44 | `open_booking.target_type = None`, `effect` still `create` | has `code == "tool"` | F3.61 |
| ONT-207 | B45 | BASE with `change_booking.target_arg = "ghost"` | has `code == "tool"` | F3.62 |
| ONT-208 | B45 | BASE with `change_booking.target_arg = "new_fare"` (no `refers_to`) | has `code == "tool"` | F3.62 |
| ONT-209 | B45 | BASE with `change_booking.target_type = "user"`, `target_arg` still `booking_id` (refers to booking) | has `code == "tool"` | F3.62 |
| ONT-210 | B45 | BASE with `change_booking.target_source = None`, rest set | has `code == "tool"` | F3.62 |
| ONT-211 | B45 | BASE with `change_booking.target_source = "guess"` | has `code == "tool"` | F3.62 |
| ONT-212 | B45 | BASE with `change_booking.target_source = "tagged"` | `V == []` | F3.62 |
| ONT-213 | B45 | BASE with `change_booking.target_arg = None`, `target_source = "foreign_key"`, effect update | has `code == "tool"` | F3.62 |
| ONT-214 | B46 | BASE with `open_booking.target_arg = "user_id"` | has `code == "tool"` | F3.62 |
| ONT-215 | B46 | BASE with `open_booking.target_source = "tagged"` | has `code == "tool"` | F3.62 |
| ONT-217 | B47 | BASE: `[t.name for t in o.actions()]` | `["get_booking","change_booking","open_booking","respond"]` | F1.2 |
| ONT-218 | B47 | BASE with the `respond` tool first in `tools` | `actions()` keeps `tools` order, respond first | F1.2 |
| ONT-219 | B47 | BASE with `tools = []` | `actions() == []` | F1.2 |

### Subtypes, items, references
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ONT-220 | B48 | BASE with `vip_member.parent = "nobody"` | problem(code `reference`) | F3.95 |
| ONT-221 | B48 | BASE with a second subtype `gold_member`, parent `vip_member`, `test: {"expr": "user__membership == 'vip'"}`, `provenance` `added`, `sentences` `["S6"]` | `V == []` | F3.95 |
| ONT-222 | B48 | BASE with `vip_member.parent = "user__membership"` (an item, not type/subtype) | has `code == "reference"` | F3.95 |
| ONT-223 | B49 | BASE with `vip_member.test = {"expr": "x", "item": "user_approved_fare_increase"}` | problem(code `item`) | F3.96, C3.2 |
| ONT-224 | B49 | BASE with `vip_member.test = {}` | has `code == "item"` | F3.96 |
| ONT-225 | B49 | BASE with `vip_member.test = {"item": "user_approved_fare_increase"}` | `V == []`; `to_dict()["subtypes"][0]["test"] == {"item": "user_approved_fare_increase"}` | F3.96 |
| ONT-226 | B49 | BASE with `vip_member.test = {"item": "fare_goes_up"}` (a `code` item) | has `code == "item"` (B70 maps B49 to `item`) | F3.96 |
| ONT-227 | B49 | BASE with `vip_member.test = {"item": "ghost"}` | has `code == "item"` (B49) | F3.96 |
| ONT-228 | B49 | BASE with `vip_member.test = {"expr": "len(x) > 0"}` and `content_check=None` | `[]` (expression text is `formula`'s job) | F3.96, F7.11 |
| ONT-229 | B50 | BASE with `fare_goes_up.sentences = []` | problem(code `item`) | F3.1 |
| ONT-230 | B50 | BASE with `vip_member.sentences = []` (provenance `added`) | has `code == "item"` | F3.1 |
| ONT-231 | B50 | BASE with `hours_between.sentences = []` | has `code == "item"` | F3.1 |
| ONT-232 | B50 | BASE with `fare_goes_up.sentences = ["s3"]` | has `code == "item"` | F3.1 |
| ONT-233 | B50 | BASE with `fare_goes_up.sentences = ["S"]`, and another O with `["3"]`, and another with `["S3x"]` | each has `code == "item"` | F3.1 |
| ONT-234 | B50 | BASE with `fare_goes_up.sentences = ["S3", "S12"]` | `V == []` | F3.1 |
| ONT-235 | B50 | BASE with `vip_member.provenance = "layer0"` and `sentences = []` | `V == []` | F3.1 |
| ONT-236 | B50 | BASE with `vip_member.provenance = "layer0"` and `sentences = ["S2"]` | has `code == "item"` | F3.1 |
| ONT-237 | B51 | BASE with `fare_goes_up.derived_from = ["ghost"]` | problem(code `item`) (B70 maps B51 to `item`) | F3.97 |
| ONT-238 | B51 | BASE with `fare_goes_up.derived_from = ["fare_goes_up"]` (self) | has `code == "item"` (a `cycle` problem may also appear) | F3.97 |
| ONT-239 | B51 | BASE with `fare_goes_up.derived_from = ["booking__fare", "booking__fare"]` | has `code == "item"` | F3.97 |
| ONT-240 | B51 | BASE with `hours_between.derived_from = ["booking__fare"]` | has `code == "item"` | F3.97 |
| ONT-241 | B51 | BASE with `fare_goes_up.derived_from = ["change_booking__new_fare", "booking__fare", "hours_between"]` | has `code == "item"` | F3.97 |
| ONT-242 | B51 | BASE with `booking__fare.sentences = ["S1"]` (layer 0) | has `code == "item"` | F3.97 |
| ONT-243 | B51 | BASE with `booking__fare.derived_from = ["user__membership"]` | has `code == "item"` | F3.97 |
| ONT-244 | B51 | BASE with `fare_goes_up.derived_from = ["vip_member"]` (a subtype name) | no name-exists problem (`V == []` with `content_check=None`) | F3.97 |
| ONT-245 | B52 | BASE with `booking__fare.provenance = "added"` | has `code == "item"` | F3.7, F3.1 |
| ONT-246 | B52 | BASE with `fare_goes_up.provenance = "layer0"` | has `code == "item"` | F3.7 |
| ONT-247 | B52 | BASE with `hours_between.provenance = "layer0"` | has `code == "item"` | F3.7 |
| ONT-248 | B52 | BASE with `change_booking__target.provenance = "added"` and `get_booking__booking_id_ok_call.provenance = "added"` | has `code == "item"` (two problems or more) | F3.7 |
| ONT-249 | B53 | BASE with `booking__fare.type = "nobody"` | problem(code `reference`) | F3.1 |
| ONT-250 | B53 | BASE with `booking__fare.path = "nope"` | has `code == "reference"` | F3.1 |
| ONT-251 | B53 | BASE with `change_booking__new_fare.tool = "ghost"` | has `code == "reference"` | F3.1 |
| ONT-252 | B53 | BASE with `change_booking__new_fare.path = "nope"` | has `code == "reference"` | F3.1 |
| ONT-253 | B53 | a `call_arg` item for the read tool `get_booking` path `booking_id` and one for `respond` path `text` | `V == []` (any action) | F3.1 |
| ONT-254 | B53 | BASE with `change_booking__target.tool = "get_booking"` (read tool) | has `code == "reference"` | F3.1 |
| ONT-255 | B53 | BASE with `change_booking__target.tool = "open_booking"` (effect create) | has `code == "reference"` | F3.1 |
| ONT-256 | B53 | BASE with `change_booking` in the all-null form, item `change_booking__target` kept | has `code == "reference"` (effect is not update) | F3.1, F3.61 |
| ONT-257 | B53 | BASE with `get_booking__booking_id_ok_call.tool = "ghost"` | has `code == "reference"` | F3.1 |
| ONT-258 | B53 | BASE with that item's `arg = None` | `V == []` | F3.1 |
| ONT-259 | B53 | BASE with that item's `arg = "nope"` | has `code == "reference"` | F3.1 |
| ONT-260 | B53 | that item with `ok = False`, then `ok = None` (one O each) | `V == []` each | F3.1 |
| ONT-261 | B53 | that item with `ok = "yes"` | has `code == "reference"` (B70 maps B53 to `reference`) | F3.1 |
| ONT-262 | B53 | a `log_event` item for `respond` | `V == []` (the validator allows it; stage0 does not make it) | F3.1 |
| ONT-263 | B54 | BASE with `question = ""` | problem(code `item`) | F3.1 |
| ONT-264 | B54 | BASE with `second = ""` | has `code == "item"` | F3.1 |
| ONT-265 | B54 | BASE with `quote_from = "me"` | has `code == "item"` | F3.1 |
| ONT-266 | B54 | BASE with `quote_from` each of `user agent either` | `V == []` for each | F3.1 |
| ONT-267 | B54 | BASE with `key_args = []` | `V == []` | F3.1 |
| ONT-268 | B54 | BASE with `key_args = ["change_booking__new_fare", "change_booking__target"]` | `V == []` (two names, one action) | F3.1 |
| ONT-269 | B54 | BASE with `key_args` of 3 names `change_booking__booking_id`, `change_booking__new_fare`, `change_booking__target` | has `code == "item"` | F3.1 |
| ONT-270 | B54 | BASE with `key_args = ["change_booking__new_fare", "change_booking__new_fare"]` | has `code == "item"` | F3.1 |
| ONT-271 | B54 | BASE with `key_args = ["fare_goes_up"]` (a code item) | has `code == "item"` | F3.1 |
| ONT-272 | B54 | BASE with `key_args = ["booking__fare"]` (a db_field item) | has `code == "item"` | F3.1 |
| ONT-273 | B54 | BASE with `key_args = ["ghost"]` | has `code == "item"` (B70 maps B54 to `item`) | F3.1 |
| ONT-274 | B54 | BASE with `key_args = ["change_booking__new_fare", "get_booking__booking_id_ok_call"]` | has `code == "item"` | F3.1 |
| ONT-275 | B54 | BASE with two call_arg items of different tools in `key_args` (add call_arg `get_booking__booking_id`) | has `code == "item"` (not one action) | F3.1 |
| ONT-276 | B54 | BASE with `on_unclear = "maybe"` | has `code == "item"` | F3.1 |
| ONT-277 | B54 | BASE with `on_unclear = "allow"` | `V == []` | F3.1 |
| ONT-278 | B54 | BASE with `on_unclear` key removed | `from_dict` ok; `V == []` | F3.1 |
| ONT-279 | B54 | BASE with `skip = "not fare_goes_up"`, `skip_value = None` | has `code == "item"` (skip set, value null) | F4.151 |
| ONT-280 | B54 | BASE with `skip = "not fare_goes_up"`, `skip_value = "yes"` | has `code == "item"` | F4.151 |
| ONT-281 | B54 | BASE with `skip = None`, `skip_value = True` (cleared skip) | `V == []`; after `save`+`load`, `skip_value` is still `True` | F4.151 |
| ONT-282 | B54 | BASE with `skip = None`, `skip_value = None` | `V == []` | F4.151 |
| ONT-283 | B54 | BASE with `skip = None`, `skip_value = "yes"` | has `code == "item"` | F4.151 |
| ONT-284 | B55 | BASE with `fare_goes_up.value_type = "date"` | problem(code `item`) | F3.1 |
| ONT-285 | B55 | BASE with `fare_goes_up.value_type = "boolean"`, `"string"`, `"any"` (one O each) | `V == []` | F3.1 |
| ONT-286 | B56 | BASE with `fare_goes_up.derived_from = []` and `content_check=None` | `[]` (not checked) | F3.97 |
| ONT-287 | B56 | BASE with `hours_between.python` = garbage text and `content_check=None` | `[]` (helper static check is `content_check`'s job) | F3.97 |
| ONT-288 | B57 | `validate(o, content_check=SPY_CC)` on BASE | result `== [OProblem(None, None, "derived_from", "cc problem")]`; `SPY_CC` got an `O` object that `is o` | F3.97, F7.11 |
| ONT-289 | B57 | BASE with `types[0].name = "User"` and `SPY_CC` | the structure problem comes first, the `SPY_CC` problem is last | F7.11 |
| ONT-290 | B57 | BASE with a `BROKEN_CODE` item, `SPY_CC` returns a problem for it | that problem is in the result unfiltered | F7.11 |
| ONT-291 | B57 | `validate(o, content_check=NOOP_CC)` on BASE | `[]` | F7.11 |
| ONT-292 | B57 | `validate(o)` (no `content_check` given) | `TypeError` (the argument has no default) | F7.11 |
| ONT-293 | B57 | `validate_dict(BASE_IN, content_check=SPY_CC)` | `[OProblem(None, None, "derived_from", "cc problem")]` | F7.11 |
| ONT-294 | B58 | BASE with subtypes `a_sub` (parent `b_sub`) and `b_sub` (parent `a_sub`), both added with sentence `S1` and `expr` tests | problem(code `cycle`) | F3.95 |
| ONT-295 | B58 | BASE with `vip_member.parent = "vip_member"` | has `code == "cycle"` | F3.95 |
| ONT-296 | B58 | BASE with code items `c1` (derived_from `["c2"]`) and `c2` (derived_from `["c1"]`), both `expr: "True"`, `value_type: "boolean"`, sentence `S1` | has `code == "cycle"`; `text` contains `c1` and `c2` | F3.95 |
| ONT-297 | B58 | BASE with `vip_member.test = {"item": "user_approved_fare_increase"}` and that item's `derived_from = ["vip_member"]` | has `code == "cycle"` | F3.95 |
| ONT-298 | B58 | BASE plus code items `d1` (`derived_from` `["booking__fare"]`), `d2` (`["booking__fare"]`), `d3` (`["d1", "d2"]`); each `provenance` `added`, `sentences` `["S1"]`, `expr` `"x"`, `value_type` `"boolean"` (a diamond, no cycle) | `V == []` | F3.95 |
| ONT-299 | B59 | `from_dict(BASE_IN).edges()` | as a set: `("derived_from", "fare_goes_up", "change_booking__new_fare")`, `("derived_from", "fare_goes_up", "booking__fare")`, `("derived_from", "user_approved_fare_increase", "fare_goes_up")`, `("subtype_of", "vip_member", "user")`; exactly 4 tuples (`vip_member` uses `expr`, so no test-item edge) | F3.95 |
| ONT-300 | B59 | BASE with `vip_member.test = {"item": "user_approved_fare_increase"}` | `edges()` has one more tuple whose second and third elements are `("vip_member", "user_approved_fare_increase")` — kind name not asserted; see Q4 | F3.95 |
| ONT-301 | B59 | tuples are in file order | in BASE the `derived_from` edges of `fare_goes_up` come before those of `user_approved_fare_increase` | F3.95 |
| ONT-302 | B59 | O with no subtypes and no derived_from | `edges() == []` | F3.95 |
| ONT-303 | B60 | `o.value_type("booking__fare")` | `"number"` | F3.1 |
| ONT-304 | B60 | `o.value_type("change_booking__new_fare")`, `("change_booking__target")` | `"number"`; `"string"` (the target arg `booking_id`) | F3.1 |
| ONT-305 | B60 | `o.value_type("get_booking__booking_id_ok_call")`, `("user_approved_fare_increase")`, `("vip_member")` | `"boolean"` each | F3.1 |
| ONT-306 | B60 | `o.value_type("fare_goes_up")` | `"boolean"`; with `value_type` `"number"` on the item: `"number"` | F3.1 |
| ONT-307 | B60 | `o.value_type("hours_between")`, `("ghost")` | `None` each | F3.1 |
| ONT-308 | B60 | `o.value_type("user__cards__card_id")` for a `db_field` with `path: "cards[].card_id"` | `"string"` (the field's type) | F3.1 |
| ONT-309 | B1 | `o.item("fare_goes_up")`, `o.item("vip_member")`, `o.item("ghost")` | the item; `None`; `None` | F3.1 |
| ONT-310 | B1 | `o.type("user")`, `o.type("vip_member")`, `o.type("ghost")` | the type; `None`; `None` | F3.1 |
| ONT-311 | B1 | `o.subtype("vip_member")`, `o.subtype("user")` | the subtype; `None` | F3.1 |
| ONT-312 | B1 | `o.kind(...)` on `"user"`, `"vip_member"`, `"user__membership"`, `"change_booking__new_fare"`, `"change_booking__target"`, `"get_booking__booking_id_ok_call"`, `"fare_goes_up"`, `"user_approved_fare_increase"`, `"hours_between"` | `"type"`, `"subtype"`, `"db_field"`, `"call_arg"`, `"target_id"`, `"log_event"`, `"code"`, `"non_code"`, `"helper"` | F3.1 |
| ONT-313 | B1 | `o.kind("get_booking")`, `o.kind("respond")` (tools), `o.kind("ghost")` | `None` each | F3.1 |
| ONT-314 | B61 | BASE: `wording_warnings(o)` | `[]` | F3.1 |
| ONT-315 | B61 | BASE with `second` equal to `question` | one `OProblem`, `field == "second"`, `record == "user_approved_fare_increase"` | F3.1 |
| ONT-316 | B61 | BASE with `second = "  DID the user   APPROVE paying the higher fare? "` | one warning (case and spacing ignored) | F3.1 |
| ONT-317 | B61 | BASE with `second` longer than `question` | one warning | F3.1 |
| ONT-318 | B61 | BASE with `second` the same length as `question` but different text | one warning (not shorter) | F3.1 |
| ONT-319 | B61 | BASE with `second` equal to `question` | `V(...) == []` (validate does not list the warning); `wording_warnings` has 1 | F3.1 |
| ONT-320 | B61 | BASE with a broken non_code item without `question`/`second` | `wording_warnings(o)` does not raise | F7.10 |

### Broken records
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ONT-321 | B62 | BASE with `BROKEN_CODE` but `broken_reason = None` | problem(code `broken`) | F7.10 |
| ONT-322 | B62 | BASE with `BROKEN_CODE`, `broken_reason = ""` | has `code == "broken"` | F7.10 |
| ONT-323 | B62 | BASE with `BROKEN_CODE` (reason `"draft failed"`) | `V == []` | F7.10 |
| ONT-324 | B62 | BASE with `vip_member` `broken: True` and no reason | has `code == "broken"` | F7.10 |
| ONT-325 | B62 | BASE with a broken `non_code` item and no reason | has `code == "broken"` | F7.10 |
| ONT-326 | B62 | BASE with `broken_reason = 5` | has a problem or `OntologyFormatError` — assert one of the two | F7.10 |
| ONT-327 | B63 | broken non_code with only `name, kind, provenance, sentences, derived_from, broken, broken_reason` | `from_dict` ok; `V == []` | F7.10 |
| ONT-328 | B63 | broken subtype with `name, parent, provenance, sentences, broken, broken_reason`, no `test` | `from_dict` ok; `V == []` | F7.10 |
| ONT-329 | B63 | broken code item with `expr: None`, `value_type: None` | `from_dict` ok; `V == []` | F7.10 |
| ONT-330 | B63 | BASE without `items[6].value_type` (non-broken code item) | `OntologyFormatError` naming `value_type` (B2; B63 lets only a broken record miss it; same reading as ONT-14) | F7.10, F3.1 |
| ONT-331 | B64 | BASE with `hours_between` carrying `broken: True`, `broken_reason: "x"` | `validate_dict(...)` returns at least one problem; every code in `{"shape","broken"}`; no exception — see Q5 | F7.10 |
| ONT-332 | B64 | BASE with `booking__fare` (layer 0) carrying `broken: True`, `broken_reason: "x"` | same as above | F7.10 |
| ONT-333 | B65 | BASE with a broken code item `value_type: "date"`, `expr: "((("` | `V == []` | F7.11 |
| ONT-334 | B65 | BASE with a broken non_code item `quote_from: "me"`, `question: ""` | `V == []` | F7.11 |
| ONT-335 | B65 | BASE with a broken subtype `test: {"expr": "x", "item": "y"}` | `V == []` | F7.11 |
| ONT-336 | B65 | `BROKEN_CODE` with `derived_from = ["ghost"]` | has `code == "item"` (names must exist, B51) | F7.11 |
| ONT-337 | B65 | `BROKEN_CODE` with `sentences = []` | has `code == "item"` | F7.11 |
| ONT-338 | B65 | `BROKEN_CODE` with `provenance = "layer0"` | has `code == "item"` | F7.11 |
| ONT-339 | B65 | broken subtype with `parent = "ghost"` | has `code == "reference"` | F7.11 |
| ONT-340 | B65 | two broken code items `c1` / `c2` each `derived_from` the other | has `code == "cycle"` | F7.11 |
| ONT-341 | B65 | broken item named `Bad Name` | has `code == "name"` | F7.11 |
| ONT-342 | B66 | `o = from_dict(BASE_IN)` | `o.subtype("vip_member").broken is False` and `.broken_reason is None`; in `o.to_dict()`, `vip_member`, `fare_goes_up`, `user_approved_fare_increase` each have `"broken": False`, `"broken_reason": None` | F7.10 |
| ONT-343 | B66 | `to_dict()` of `user__membership` (db_field), `change_booking__target`, `hours_between` (helper) | no `broken` and no `broken_reason` key | F7.10 |
| ONT-344 | B66 | `to_dict()` of a tool and of a type | no `broken` key | F7.10 |
| ONT-345 | B66 | `BROKEN_CODE` round trip: `save` then `load` | `to_dict()` of the item has `broken: True`, `broken_reason: "draft failed"`; `expr` and `value_type` are `None` | F7.10 |

### O.to_dict, types/subtypes classes
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ONT-346 | B68 | `o.to_dict()` is a plain `dict` of JSON types | `json.dumps(o.to_dict())` works | F3.10 |
| ONT-347 | B68 | `from_dict(o.to_dict()).to_dict() == o.to_dict()` | true | F3.10 |
| ONT-348 | B68 | mutate the returned dict | `o.to_dict()` is unchanged afterwards (no shared references) | F3.10 |
| ONT-349 | B68 | `to_dict` of a `db_field` item | `{"name":"user__membership", "kind":"db_field","provenance":"layer0","sentences":[],"derived_from":[],"type":"user","path":"membership"}` (no `about` when absent) | F3.10 |
| ONT-350 | B68 | item with `about: "note"` | `to_dict` places `about` after `derived_from` and before the kind keys | F3.10 |
| ONT-351 | B41 | `to_dict` of `respond` | `{"name":"respond","writes":False,"kind":"respond","args":[{"path":"text","value_type":"string","owner":False}],"about":"Generic action: the agent's message to the user."}` (equal dict, same key order) | F3.40 |
| ONT-352 | OProblem | `str(OProblem("booking", "fare", "type", "bad"))` | `"booking.fare: bad"` | S11, A1-X26 |
| ONT-353 | OProblem | `p = OProblem("booking", "fare", "type", "bad")`; `p.code = "x"` | raises `dataclasses.FrozenInstanceError` | S11 |
| ONT-354 | OProblem | `str(OProblem("booking", None, "type", "bad"))` and `str(OProblem(None, None, "shape", "bad"))` | each ends with `"bad"` and does not contain `"None"`; the first contains `"booking"` (exact form waits on Q7) | A1-X26 |
| ONT-355 | B54 | BASE with `on_unclear` removed from `user_approved_fare_increase`; `from_dict(...).to_dict()` | that item has `"on_unclear": "block"` (a missing one reads as `block`) | F3.1 |
| ONT-356 | B16 | BASE with tool `open_booking` renamed `respond_tool` with `original: "respond"`; the generic tool `respond` (kind respond) stays | `V` has no `namespace` problem (generic `respond` is exempt; ruled by UQ-G1-1) | F3.33 |

## Trace
F3.1 -> ONT-27, ONT-28, ONT-29, ONT-30, ONT-31, ONT-154, ONT-157, ONT-158 (+64 more), ONT-355
S11 / A1-X26 (contract, no fact) -> ONT-352, ONT-353, ONT-354
F3.2 -> ONT-1, ONT-2, ONT-3, ONT-4, ONT-5, ONT-6, ONT-7, ONT-8 (+21 more)
F3.5 -> ONT-55, ONT-56
F3.7 -> ONT-74, ONT-245, ONT-246, ONT-247, ONT-248
F3.8 -> ONT-57, ONT-58, ONT-59, ONT-60, ONT-61, ONT-62, ONT-76, ONT-77
F3.9 -> ONT-69, ONT-70, ONT-71, ONT-72, ONT-73, ONT-74, ONT-75
F3.10 -> ONT-32, ONT-33, ONT-34, ONT-35, ONT-36, ONT-37, ONT-38, ONT-39 (+20 more)
F3.20 -> ONT-140, ONT-141, ONT-142, ONT-143, ONT-144, ONT-145, ONT-146, ONT-147 (+6 more)
F3.21 -> ONT-163, ONT-164
F3.22 -> ONT-111, ONT-112, ONT-113, ONT-114, ONT-115, ONT-116, ONT-117, ONT-118 (+11 more)
F3.23 -> ONT-63, ONT-64, ONT-65, ONT-66, ONT-67, ONT-68, ONT-78, ONT-79
F3.26 -> ONT-104, ONT-105
F3.28 -> ONT-166, ONT-167, ONT-168, ONT-169, ONT-170, ONT-171, ONT-172
F3.29 -> ONT-196, ONT-197, ONT-198
F3.30 -> ONT-178, ONT-179, ONT-180, ONT-181, ONT-182, ONT-183, ONT-184
F3.32 -> ONT-81, ONT-82, ONT-83, ONT-84, ONT-85, ONT-86, ONT-87, ONT-88 (+10 more)
F3.33 -> ONT-102, ONT-103, ONT-106, ONT-107
F3.34 -> ONT-108, ONT-109, ONT-110
F3.35 -> ONT-99, ONT-100, ONT-101, ONT-107
F3.36 -> ONT-80, ONT-88, ONT-131
F3.40 -> ONT-41, ONT-188, ONT-189, ONT-351
F3.46 -> ONT-190, ONT-191, ONT-192, ONT-193, ONT-194, ONT-195
F3.61 -> ONT-185, ONT-186, ONT-187, ONT-200, ONT-201, ONT-202, ONT-203, ONT-204 (+3 more)
F3.62 -> ONT-207, ONT-208, ONT-209, ONT-210, ONT-211, ONT-212, ONT-213, ONT-214 (+1 more)
F3.90 -> ONT-130, ONT-131, ONT-132, ONT-133, ONT-134, ONT-135
F3.91 -> ONT-136, ONT-137, ONT-138
F3.95 -> ONT-220, ONT-221, ONT-222, ONT-294, ONT-295, ONT-296, ONT-297, ONT-298 (+4 more)
F3.96 -> ONT-223, ONT-224, ONT-225, ONT-226, ONT-227, ONT-228
F3.97 -> ONT-237, ONT-238, ONT-239, ONT-240, ONT-241, ONT-242, ONT-243, ONT-244 (+3 more)
F7.10 -> ONT-39, ONT-46, ONT-320, ONT-321, ONT-322, ONT-323, ONT-324, ONT-325 (+11 more)
F7.11 -> ONT-228, ONT-288, ONT-289, ONT-290, ONT-291, ONT-292, ONT-293, ONT-333 (+8 more)
F1.2 -> ONT-172, ONT-173, ONT-174, ONT-175, ONT-176, ONT-177, ONT-217, ONT-218 (+1 more)
F2.9 -> ONT-27, ONT-28, ONT-55, ONT-57
C3.1 -> ONT-59
C3.2 -> ONT-223
C3.8 -> ONT-121
F4.151 -> ONT-279, ONT-280, ONT-281, ONT-282, ONT-283
G3.10 -> ONT-123, ONT-125
G3.11 -> ONT-117, ONT-130
G3.18 -> ONT-99, ONT-101, ONT-104
G3.2 -> ONT-111, ONT-115
G3.7 -> ONT-95, ONT-98
G3.8 -> ONT-108, ONT-109

## Questions
Q1. Settled by reviewer (no contradiction). B22 says "a clash after B17–B21", and B20 is inside B17–B21: every real name is taken first, so `get-user` cannot get `get_user` (taken by the real name `get_user`) and gets `get_user_2`. The B22 "earlier keeps plain" rule applies only between names that are not real names. The other reading also fails B16: `get_user_2` with `original` `get_user` next to a tool named `get_user`. ONT-99, ONT-100, ONT-101, ONT-107 follow this. Amendment request drafted (clarifying sentence only).
Q2. Open: the code for a bad arg `value_type` (B30 names fields only; B41 is not in the B70 map). ONT-142 accepts `type` or `tool`. Does not change block/allow, cost or run shape (O is rejected either way). Arg `enum` is B31, so `type` (ONT-147).
Q3. Settled by reviewer: B70 maps B51 and B54 and B49 to `item`, B53 to `reference`. So a missing `derived_from` name, a missing `key_args` name and a bad `test.item` give `item`; a bad `log_event.ok` gives `reference` (ONT-226, 227, 237-241, 261, 273, 336).
Q4. Open: B59 does not name the edge kind for a subtype-test reference. ONT-300 asserts only `(from, to)`. Does not change block/allow, cost or run shape. Edge direction assumed (subtype, parent), (item, source name), (subtype, test item).
Q5. Open, contract contradicts itself: B1 + Files (helper and layer-0 own keys have no `broken`) make `broken` on them an unknown key, a shape error. B64 says `validate` gives a problem (code `broken`), which needs `from_dict` to accept the key. ONT-331/332 assert only what both agree on: `validate_dict` gives at least one problem, every code in `{shape, broken}`, no exception. Does not change block/allow (O rejected either way). Amendment request drafted. (blocks: none; ONT-331, ONT-332 stay loose)
Q6. Settled: a non-broken record missing `expr`/`value_type` is a shape error (B2, B63). ONT-14, ONT-330.
Q7. Open: `str(OProblem)` with a None part: "left out" does not fix the separators (`"booking: bad"` vs `"booking.: bad"`, `"bad"` vs `": bad"`). ONT-354 asserts only the common part. No block/allow effect.
Q8. B17: empty string and repeated or edge `_` (`a--b`) are not fixed. No case.
Q9. B24: `buses`, `movies`, `ties` give odd results under the rule (`buse`, `movy`, `ty`). Not tested; confirm intended.
Q10. B43: a read tool dict with `effect: null` written explicitly: shape error, problem, or accepted? No case.
Q11. Settled: B54 "a missing one reads as `block`" (ONT-355 checks `to_dict`).
Q12. B16: an upper-case tool name gets `namespace` per the B70 map, though B13 `name` would fit (ONT-73 follows B70).
Q13. B62: `broken: false` with a non-null `broken_reason` is not fixed. No case.

## Not yet covered
- `safe_name("")`, `safe_name("a--b")` (Q8); read tool with explicit `effect: null` (Q10); `broken: false` with a reason (Q13).

## Review (Opus)
Counts: 29 fixed, 4 added (ONT-352..355), 0 removed. 353 cases.
- ONT-49: hand-built O made exact with `dataclasses.replace` (no guessing of constructor args).
- ONT-57: renaming `user` also leaves dangling refs; changed from "only `name`" to "has `name`".
- ONT-75: the two extra tools are now exact dicts.
- ONT-85: exact `"n__x"` (B17 keeps `_`, adds `n_`).
- ONT-142: exact arg named; still `type` or `tool` (Q2).
- ONT-143..146: exact field named.
- ONT-147: arg `enum` is B31, so `type` only.
- ONT-163, ONT-165, ONT-225: check through `to_dict()`; the contract does not fix the Python form of `original`, `nested_in`, `test`.
- ONT-202: expected `V == []` was wrong: `change_booking__target` fails B53 once the tool loses `effect: update`. The item is now removed in the input.
- ONT-226, 227, 237, 238, 239, 240, 241, 273, 336: code fixed to `item` per B70 (B49, B51, B54).
- ONT-241: exact `derived_from` list.
- ONT-261: code fixed to `reference` per B70 (B53).
- ONT-298: diamond fixture made exact.
- ONT-330: fixed to `OntologyFormatError` (B2 + B63), same as ONT-14.
- ONT-342: rewritten to two exact checks.
- ONT-349, ONT-351: placeholders replaced with exact values.
- ONT-352, 353, 354: `OProblem` string and frozen (contract interface, A1-X26).
- ONT-355: missing `on_unclear` reads as `block` (B54).
Open gaps: Q5 (B1 vs B64 contradiction), Q2 (arg `value_type` code), Q4 (test edge kind), Q7 (`str` with None parts). None changes block/allow, cost or run shape.
Writer slices (all share `BASE_IN`, `BASE_CANON`, `NOOP_CC`, `SPY_CC`, `BROKEN_CODE`): W1 ONT-1..110 (shape, load/save, names in validate, `is_name`, `safe_name`, `tool_names`; 110 cases); W2 ONT-111..236 (`singular`, `type_name`, `item_name`, types, tools, subtypes, sentences; 124 cases); W3 ONT-237..355 (`derived_from`, provenance, kind refs, non_code, content_check seam, cycles, edges, lookups, wording, broken, `to_dict`, `OProblem`; 119 cases).

## Session C additions (tests in `test_ontology_sc_ar.py`)
| id | rule | input | expected | fact |
|---|---|---|---|---|
| ONT-sc-T2 | B64 | BASE with `broken: true` on helper `hours_between`, or on layer-0 `booking__fare` | `from_dict` does not raise; `validate_dict` has no `shape` problem and exactly one `broken` problem | F7.10 |
| ONT-sc-T3 | B8 | BASE, read tool `get_booking` with `effect: "update"` + target_* set | `validate` gives a `tool` problem; after `save`/`load`, no `tool` problem | F3.10 |
| ONT-sc-T4 | B59 | BASE, subtype `vip_member` with `test: {"item": "user_approved_fare_increase"}` | `edges()` contains `("subtype_test", "vip_member", "user_approved_fare_increase")` | F3.95 |
