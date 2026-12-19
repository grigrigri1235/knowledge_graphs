# O format (schema_version 1)

O is the type tree. One JSON file per domain. Code: `predicate_correctness/tracker/extract/ontology.py`.
Tests (with the example below): `predicate_correctness/tests/test_extract_ontology.py`.

```python
from tracker.extract import ontology as O
o = O.load(path)            # raises O.OntologyFormatError (.problems) when the shape is wrong
problems = O.validate(o)    # [] when fine; never raises
O.save(o, path)             # stable: fixed key order, indent 2, trailing newline
O.validate_dict(d)          # shape + meaning on parsed JSON; never raises
o.edges()                   # [(edge kind, from, to)]; kind: subtype_of, derived_from, subtype_test
o.value_type(name)          # value type of an item or subtype (None for a helper)
o.actions()                 # every possible rule action: all tools (read, write) and respond
O.expr_names(expr, o)       # {"names": O names used, "kinds": types used, "helpers": O helpers called}; raises on a bad expression

from tracker.extract import helpers as H
H.check(name, params, python)   # static safety problems of one helper, [] when fine (validate() runs it)
with H.bound(o):                # O's helpers usable by v4's evaluator, in this thread / context only
    fact_eval.evaluate(...)
```

## Top level
| key | type | meaning |
|---|---|---|
| `schema_version` | int | must be 1 |
| `domain` | text | domain name |
| `about` | text, optional | free note |
| `types` | list of Type | DB kinds |
| `subtypes` | list of Subtype | nodes under a type or subtype |
| `tools` | list of Tool | every possible rule action: each domain tool (read or write) and the generic `respond` |
| `items` | list of Item | everything an expression can name |

No other keys anywhere. A missing required key or an unknown key is a shape error.

## Type
| key | type | meaning |
|---|---|---|
| `name` | identifier | the DB kind; also the kind used in `db(kind, id)` |
| `id_field` | path | field holding the object's id; must be one of `fields` |
| `fields` | list of Field | |
| `foreign_keys` | {field path: type name} | field holds the id of that type |
| `nested_in` | optional {`type`, `path`} | the object lives inside another type, at that field path |
| `about` | optional text | |
| `original` | optional text | the source name (data file stem or map key) when it differs from `name` |

Field: `path` (dotted path; `[]` = each element of a list or map, e.g. `cards[].card_id`), `value_type`, optional `enum` (non-empty list of scalars).

`value_type` is one of `string integer number boolean object list any`.

## Tool
| key | type | meaning |
|---|---|---|
| `name` | lower-case identifier | action name (own namespace, not usable in expressions; an atom of the rule logic) |
| `writes` | bool | true = changes the DB (true exactly when `kind` is `write`) |
| `kind` | `read` / `write` / `respond` | what the action does. Missing on load: `write` if `writes`, else `read`. `save` always writes it. |
| `original` | optional text | the tool's real name (what the agent calls) when it differs from `name` |
| `args` | list of Arg | |
| `effect` | `create` / `update` or null | write tools only. Cancel and delete count as `update`. Null only in the unknown-effect form (below). |
| `target_type` | type name or null | write tools only: the type of the row written. Null only in the unknown-effect form. |
| `target_arg` | arg path or null | `update`: the arg holding the target id. `create`: null. |
| `target_source` | `foreign_key` / `tagged` or null | `update`: how the target arg was found (schema foreign key, or tagged by the schema LLM). `create`: null. |
| `about` | optional text | |

Read tools and `respond` have no `effect`, `target_*` keys (save leaves them out).
Unknown-effect form: a write tool may have `effect`, `target_type`, `target_arg` and `target_source` all null.
This is valid. Stage 0 writes it when the effect tag fails its checks (stage0 B33). Such a tool gets no `target_id` item.
Partly null is a problem: the four are null together, or they follow the create and update rules.
`o.unknown_effect_tools()` lists the real names of these tools, in `tools` order.
`save` keeps the four keys, as nulls. (ontology B44, B46, B67; seam S9; amendment A1)
Read tools keep their args; an arg holding the id of a type has `refers_to` (from the foreign-key names, as for writes).

### Actions
Every tool is a possible rule action (the guard checks every agent step before it happens), plus one generic action
`respond` (kind `respond`): the agent's message to the user, with one arg `text` (string). Stage 0 adds it to every
domain. At most one tool has kind `respond`; its args are exactly `[text: string]`. A domain tool whose safe name
would be `respond` is renamed `respond_tool`. P9 maps a step to an action: a tool call by `original` (or `name`), a
plain message to `respond`.

### Safe names
The rule logic needs lower-case names. Stage 0 maps every tool and type name with `safe_name`: camelCase -> camel_case,
any other character -> `_`, lower case, `n_` before a leading digit (`getUserDetails` -> `get_user_details`). Type names
are then made singular as before. Every real tool name is reserved before any safe name is given out.
So a safe name never equals the real name of another tool (ontology B20).
A clash after that gets `_2`, `_3`. The tool earlier in schema order keeps the plain name (ontology B22).
A reserved word gets `_tool` (tools) or a prefix (types).
The source name stays in `original`. Field and arg `path`s stay the real keys: they read the DB rows and the call's
arguments. Item names use the safe form of each path part (`dueDate` -> `book_loan__due_date`).
`validate` requires lower-case tool names; type, subtype and item names must be identifiers (Stage 0 makes them lower case).
Arg: `path`, `value_type`, optional `enum`, optional `refers_to` (type whose id it holds), optional `owner` (bool, default false: the id of the owner of the written row; the window rule skips it as a key for creates).

## Subtype
| key | type | meaning |
|---|---|---|
| `name` | identifier | |
| `parent` | name | a type or another subtype (edge `subtype_of`) |
| `test` | `{"expr": code}` or `{"item": name}` | exactly one. `item` names a `non_code` item. That link is the edge `subtype_test` (subtype to item). |
| `provenance` | `layer0` / `added` | |
| `sentences` | list of `S<n>` | required non-empty when `added`; empty when `layer0` |
| `about` | optional text | |

A subtype name used in an expression is a boolean: the test holds for the parent object in context.

`broken` (optional bool, default false) and `broken_reason` (text, required when `broken` is true; null otherwise) also appear on subtypes. See "Broken records".

## Item
Common keys: `name` (identifier), `kind`, `provenance`, optional `about`, `sentences` (default []), `derived_from` (default [], O names; edges `derived_from`).

| kind | provenance | own keys | value type | meaning |
|---|---|---|---|---|
| `db_field` | layer0 | `type`, `path` (a field of that type) | the field's | a field of the object of that type in context |
| `call_arg` | layer0 | `tool` (any action), `path` (one of its args) | the arg's | an argument of the pending call (read, write or respond) |
| `target_id` | layer0 | `tool` (write tool, `effect` update) | the target arg's | the id of the row the pending call writes; arg = `tool.target_arg` |
| `log_event` | layer0 | `tool`, `arg` (arg path or null), `ok` (true / false / null = both) | boolean | template: an executed call of `tool` exists (with `args[arg]` equal to the value in context, when `arg` is set) |
| `code` | added | `expr`, `value_type` | `value_type` | an expression over O |
| `non_code` | added | `question`, `second`, `quote_from`, `key_args`, `skip`, `skip_value`, `on_unclear` | boolean | a yes/no question to the judge |
| `helper` | added | `params`, `docstring`, `python` | none (a function) | a pure Python function expressions may call |

`non_code` keys: `question` (non-empty text). `second` (required): the second, shorter wording used by the retry
(lessons/reask_proposal.md); non-empty, should differ from `question` (case and spacing ignored) and be shorter; if not, that is a warning only.
`quote_from` (required): whose message the judge's quote must come from: `user`, `agent` or `either`. `key_args`
(default []): 0-2 item names of `call_arg` / `target_id` items, all of one action: the arguments the question names.
They are item names (`renew_loan__new_due_date`), not arg paths (`new_due_date`).
A bare arg path from the Stage 1 model is mapped to its item name before O sees it (draft B43b). O does no such fix-up.
They do not need to be in `derived_from`.
`skip` (code expression or null): when it is true, the question is not asked and the item takes `skip_value`.
`skip_value` is a bool or null. It is required when `skip` is set.
`skip` null with a bool `skip_value` is valid. It means "cleared skip": the kept value stays on the item. There is no `cleared_skip_value` key.
`skip` null with `skip_value` null is valid too. (ontology B54; seam S10; amendment A2)
`on_unclear`: `block` (default when missing) or `allow`. The question window is not stored: it comes from the general window rule.

`helper` keys: `params` (list of argument names), `docstring` (non-empty text), `python` (source of ONE function
named `name` whose arguments are exactly `params`). No `derived_from` (a helper is a pure function, not data). Needs
sentence ids like every added record. See "Helper items".

Layer 0 names (P2 convention; the validator only checks identifier + unique): `db_field` `{type}__{path}`, `call_arg` `{tool}__{path}`, `target_id` `{tool}__target`, `log_event` `{tool}__ok_call` (or `{tool}__{arg}_ok_call` when `arg` is set). In paths, `.` and `[]` become `__` and nothing: `cards[].card_id` -> `cards__card_id`; each part is made safe (`dueDate` -> `due_date`).
Stage 0 makes `call_arg` items for every arg of every action (read, write, respond: `respond__text`), `target_id` for
update tools, and `log_event` items for every tool except `respond` (a message is not a tool call).

## Broken records
A `code` item, a `non_code` item or a subtype may carry `broken: true` and `broken_reason` (non-empty text). It is a stub for a draft part that failed (council_drops/agreed.md). Everything else on the record may be missing or null: `expr`, `value_type`, `question`, `second`, `quote_from`, `test`. Helpers and layer 0 items cannot be broken.
- `validate` skips the content checks of a broken record: expression, question, helper calls, `derived_from` = names used, `value_type`, `test`. Structure stays checked: name, provenance, sentences, parent, `derived_from` names exist, cycles.
- Stage 2 compiles a broken record to a fact that always takes its blocking value: one part `v5_broken('<name>')` (source `structure`) that raises UseBlockingValue, problem kind `broken_item`. Any fact whose closure reaches a broken name (inside an expression, a `skip`, `key_args`, a parent subtype) is compiled the same way, whole, so the outer fact fails closed. A stub asks no question.
- Wording faults are warnings, not problems: `second` equal to or not shorter than `question` (`ontology.wording_warnings(o)`; `compile_facts(..., warnings=list)`). A non-empty `second` is still required.

## Binding ("the object in context")
O stores no binding. The compiler (P8) binds bare names per rule, at the pending action `T`. `T` is any agent step: a write call, a read call, or `respond(text)`. Rule, in order:
1. A `db_field` or subtype of type `X`: the `X` row whose id is in the one non-list arg of `T` with `refers_to == X`.
2. Else, one foreign-key hop from `T`'s target row (update: the row named by `target_arg`) to `X`. Only a write `T` of effect update has a target row; for a read, take the row from rule 1 as the start.
3. Zero or several candidates: the bare name cannot be bound. The expression must use `db('X', id)` explicitly. P8 reports it as a problem.
- `respond` has one arg, `text`, which holds no id. Nothing binds through it by rule 1 or 2: a bare name in a `respond` rule needs `db('X', id)`, or P9 must supply the id from the reply text.
- A `log_event` with `arg` set: the value matched is the id of `arg`'s `refers_to` type, bound by the same rule.
- A path with `[]` (field or arg) gives the list of element values.
- `call_arg` and `target_id` items always mean the pending action `T` (only its own tool's items bind).
`validate()` does not check binding (it needs the rule's tool). This is a P1 proposal; the coordinator may change it.

## Expressions
v4's restricted language (`tracker/facts/expr.py`): comparisons, arithmetic `+ - * /` and unary minus on numbers, `and or not`, `len sum any all`, comprehensions, `x[k]`, `x.get(k)`, literals, plus `args`, `today`, `db`, `db_all`, `shown`, `shown_all`, `events`, `date`. On top of that, O item and subtype names may be used as bare values, and O type names as the kind in `db()`, `shown()`.
- No v4 helpers (`user_typed`, `looked_up`, ...): they are rejected as unknown names.
- O helper items may be called by name with exactly `len(params)` positional arguments (no keywords). A helper name
  used as a bare value is rejected. Helpers are not O values: they are not listed in `derived_from`.
- Arithmetic is allowed: `+ - * /` and unary minus, numbers only (`refund = price - fee`: `a - b > 100`). A None, text, list or bool operand, or division by zero, is a type_error: the fact takes its blocking value. No `%`, `//`, `**`, and no `+` on text or lists. See `expr.py` docstring.
- Policy constants are literals (`> 100`, `'vip'`).

## Helper items
When the Stage 1 model needs a function the expression language lacks (hours between two ISO datetimes, say), it
writes one as a helper item. Later chunks may reuse it. No example-based checks: the docstring is the documentation.

Static check (`helpers.check`, AST only, nothing runs; `validate` reports every problem):
- top level: only `import` / `from ... import` of `datetime` and `math`, and exactly one function definition;
- the function: named `name`, arguments exactly `params` (plain names: no defaults, `*args`, `**kwargs`, keyword-only),
  no decorators;
- not allowed anywhere: `open eval exec compile __import__ globals locals vars getattr setattr delattr input
  breakpoint type object super dir id print os sys subprocess ...`; any `__x__` name; any name or attribute starting
  with `_`; attributes `os sys subprocess format format_map` (`.format` can read attributes from a text); `while`
  loops (for loops only); nested `def`, `lambda`, `class`; `with`, `global`, `nonlocal`, `yield`, `async`/`await`;
  calling itself;
- every name it reads is an argument, a local, an import, or an allowed builtin (`abs all any bool dict divmod
  enumerate filter float int isinstance len list map max min range reversed round set sorted str sum tuple zip` and a
  few exception classes);
- size: at most 4000 characters, 80 lines, 600 syntax nodes.

Run time (`helpers.scope_for(o)` / `helpers.bound(o)`): the source runs once, in a namespace with only the allowed
builtins and an import hook that serves `datetime` and `math` only. The wrapper drops v4's `ctx`, passes deep copies
of the arguments (a helper cannot change a DB row), and turns ANY exception into `TypeError`, so v4's evaluator takes
its usual path: problem `type_error`, then the fact's blocking value. Never a crash.

Scoping: nothing goes into v4's global registry. `fact_eval.scoped(HelperScope)` is a ContextVar overlay read by
`validate_expr`, `compile_expr` (the scope id is in the cache key) and the part runner. `helpers.bound(o)` enters it
for O's helpers, compiled once per O object. Only code inside the with-block, in the same thread / context, sees them
(a new thread starts without it, so the guard enters it per check, inside the worker thread). v4 arms never do. A
helper name that is also a registered v4 helper is refused (`validate` and `scoped`).

## Validation rules (`validate`)
1. Names: identifier (`^[A-Za-z][A-Za-z0-9_]*$`), not reserved (`args today db db_all shown shown_all events date len sum any all item get self this`, Python keywords, `AND OR NOT`). Types, subtypes and items share one namespace and are unique in it. Tool names are unique among tools.
2. Types: field paths valid and unique; `value_type` valid; `id_field` is a field; each foreign key is a field and points to an existing type; `nested_in.type` exists, is not itself, and `nested_in.path` is a field of it.
3. Tools: `kind` in {read, write, respond} and `writes` true exactly for `write`; at most one `respond`, with args exactly `[text: string]`; tool names lower case. Arg paths valid and unique; `refers_to` is a type; `owner` needs `refers_to`; at most one owner. Read tool: no `effect`/`target_*`. Write tool: `effect` in {create, update}; `target_type` is a type. Update: `target_arg` is an arg that `refers_to` the `target_type`; `target_source` set. Create: `target_arg` and `target_source` null.
   - Unknown effect: a write tool with `effect`, `target_type`, `target_arg`, `target_source` all null is valid. Partly null is a problem. (ontology B44-B46; amendment A1)
   - Real names: the real name is `original`, else `name`. Real names are unique among tools. A repeat is a problem ("real name 'X' used by tools a and b"). A tool `name` equal to another tool's `original` is a problem. (ontology B16)
   - The generic `respond` tool (kind `respond`, `original` null) is exempt from both real-name checks. A tool named `respond` of another kind, or with an `original`, is checked like any other tool. (ontology B16)
4. Subtypes: parent is a type or subtype; test has exactly one of `expr`/`item`; `expr` passes the expression check; `item` is a `non_code` item.
5. Items: provenance fixed by kind (4 layer0 kinds, 2 added kinds). Layer 0: no `sentences`, no `derived_from`. Added (items and subtypes): at least one sentence id, each `S<n>`. `derived_from` names exist, no self, no repeats. Kind references hold (type field, write tool arg, update tool, tool arg). `code`: `value_type` valid; `expr` passes; `derived_from` equals exactly the O names the `expr` uses (helpers called are not names). `non_code`: question non-empty; `second` non-empty (a `second` that equals or is not shorter than `question` is a warning, not a problem); `quote_from` in {user, agent, either}; `key_args` at most 2, no repeats, each a `call_arg` / `target_id` item, all of one action; `on_unclear` in {block, allow}; `skip` passes and its names are in `derived_from`; `skip` set needs a bool `skip_value`; `skip` null allows a bool `skip_value` (cleared skip) or null. `helper`: docstring non-empty, no `derived_from`, the static check passes, name not a registered v4 helper. No `derived_from` names a helper.
6. No cycles over the three edge kinds: `subtype_of`, `derived_from` and `subtype_test` (subtype-test references).
7. Unused items are never a problem.

Expression check: parses (Python `eval` mode), stays in the language, names only O items/subtypes or language names, calls only language functions or O helpers (right number of arguments), `db()`/`shown()` kinds are O types.

## Example
```json
{
  "schema_version": 1,
  "domain": "toy",
  "types": [
    {"name": "user", "id_field": "user_id",
     "fields": [{"path": "user_id", "value_type": "string"},
                {"path": "membership", "value_type": "string", "enum": ["regular", "vip"]},
                {"path": "cards[].card_id", "value_type": "string"}],
     "foreign_keys": {}},
    {"name": "booking", "id_field": "booking_id",
     "fields": [{"path": "booking_id", "value_type": "string"},
                {"path": "user_id", "value_type": "string"},
                {"path": "fare", "value_type": "number"}],
     "foreign_keys": {"user_id": "user"}}
  ],
  "subtypes": [
    {"name": "vip_member", "parent": "user", "test": {"expr": "user__membership == 'vip'"},
     "provenance": "added", "sentences": ["S2"]}
  ],
  "tools": [
    {"name": "get_booking", "writes": false, "kind": "read",
     "args": [{"path": "booking_id", "value_type": "string", "refers_to": "booking", "owner": false}]},
    {"name": "change_booking", "writes": true, "kind": "write",
     "args": [{"path": "booking_id", "value_type": "string", "refers_to": "booking", "owner": false},
              {"path": "new_fare", "value_type": "number", "owner": false}],
     "effect": "update", "target_type": "booking", "target_arg": "booking_id", "target_source": "foreign_key"},
    {"name": "open_booking", "writes": true, "kind": "write",
     "args": [{"path": "user_id", "value_type": "string", "refers_to": "user", "owner": true},
              {"path": "fare", "value_type": "number", "owner": false}],
     "effect": "create", "target_type": "booking", "target_arg": null, "target_source": null},
    {"name": "respond", "writes": false, "kind": "respond",
     "args": [{"path": "text", "value_type": "string", "owner": false}],
     "about": "Generic action, in every domain: the agent's message to the user (text)."}
  ],
  "items": [
    {"name": "user__membership", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [],
     "type": "user", "path": "membership"},
    {"name": "booking__fare", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [],
     "type": "booking", "path": "fare"},
    {"name": "change_booking__booking_id", "kind": "call_arg", "provenance": "layer0", "sentences": [],
     "derived_from": [], "tool": "change_booking", "path": "booking_id"},
    {"name": "change_booking__new_fare", "kind": "call_arg", "provenance": "layer0", "sentences": [],
     "derived_from": [], "tool": "change_booking", "path": "new_fare"},
    {"name": "change_booking__target", "kind": "target_id", "provenance": "layer0", "sentences": [],
     "derived_from": [], "tool": "change_booking"},
    {"name": "get_booking__booking_id_ok_call", "kind": "log_event", "provenance": "layer0", "sentences": [],
     "derived_from": [], "tool": "get_booking", "arg": "booking_id", "ok": true},
    {"name": "fare_goes_up", "kind": "code", "provenance": "added", "sentences": ["S3"],
     "derived_from": ["change_booking__new_fare", "booking__fare"],
     "expr": "change_booking__new_fare > booking__fare", "value_type": "boolean"},
    {"name": "user_approved_fare_increase", "kind": "non_code", "provenance": "added", "sentences": ["S3", "S4"],
     "derived_from": ["fare_goes_up"], "question": "Did the user approve paying the higher fare?",
     "second": "Did the user OK the higher fare?", "quote_from": "user", "key_args": ["change_booking__new_fare"],
     "skip": "not fare_goes_up", "skip_value": true, "on_unclear": "block"},
    {"name": "hours_between", "kind": "helper", "provenance": "added", "sentences": ["S5"], "derived_from": [],
     "params": ["start", "end"], "docstring": "Hours from start to end (ISO 8601 texts).",
     "python": "from datetime import datetime\n\n\ndef hours_between(start, end):\n    a = datetime.fromisoformat(start)\n    b = datetime.fromisoformat(end)\n    return (b - a).total_seconds() / 3600\n"},
    {"name": "booked_long_ago", "kind": "code", "provenance": "added", "sentences": ["S5"], "derived_from": [],
     "expr": "hours_between(args['booked_at'], today) > 24", "value_type": "boolean"}
  ]
}
```
This is the format `save` writes (every key of a kind present, nulls kept for kind keys).
