# Facts: section 3, Stage 0 (the object map)

Source short names (paths under `v5_architechture/rule_building/`):
- `TEX` = `report/full/sec_3.tex`. `SHEET` = `report/design_sheet.md`. `OF` = `specs/O_format.md`.
- Tag `[dns]` = the sheet marks it `[decided, not built]` (spec anyway). `[prompt]` = `[prompt only]` (no code check).
- Untagged = `[built]` in the sheet, or spec from the report/format.
- Note: `specs/v4_formats.md` does not exist in RB/specs (only `O_format.md`, `draft_format.md`). The input data file format (DB files, tool schema files) is therefore not specified anywhere I was allowed to read. See G3.1.

## A. The O file

- F3.1 O is one JSON file per domain. TEX:4; OF:3; SHEET:123.
- F3.2 Top-level keys are exactly `schema_version` (int, must be 1), `domain` (text), `about` (optional text), `types`, `subtypes`, `tools`, `items` (lists). No other keys anywhere; a missing required key or an unknown key is a shape error. OF:23-34.
- F3.3 Stage 0 produces no subtypes and no `derived_from` lists. `subtypes` is empty and layer-0 items have `derived_from: []`. TEX:37-40; OF:184 (layer 0: no `derived_from`).
- F3.4 Layer-0 items have no sentence ids (`sentences: []`) and provenance `layer0`. TEX:111; OF:101-105,184.
- F3.5 An item that no rule uses stays in O; unused items are never a problem. TEX:11; OF:186; SHEET:124.
- F3.6 Policy constants (5 passengers, 24 hours) are not items. SHEET:125; TEX:12-13.
- F3.7 Types and tools are not items; each has its own list. TEX:7-9.
- F3.8 Item names are lower case: a letter, then letters, digits and `_`. TEX:10; SHEET:124. (See C3.1 for the validator.)
- F3.9 Types, subtypes and items share one namespace and are unique in it. Tool names are unique among tools. OF:180.
- F3.10 `O.save` is stable: fixed key order, indent 2, trailing newline. `load` raises `OntologyFormatError` (with `.problems`) on a wrong shape. `validate` returns `[]` when fine and never raises. OF:6-11,254.
- F3.11 Stage 0 reads the DB and the tool schemas, and makes O before any model call (the tagger call is the only LLM step before it). SHEET:84,106.

## B. Types

- F3.12 Each top-level data file gives one type. TEX:58.
- F3.13 The type name is the file name, made singular and safe: `reservations` -> `reservation`. TEX:59; OF:77-78.
- F3.14 A map whose entries each carry their own key in one field gives a type of its own, with `nested_in` = {parent type, field path}: `payment_methods` in `user` gives `payment_method`. TEX:60; OF:43.
- F3.15 A field path joins nested keys with a dot; `[]` stands for each element of a list (or map). TEX:61-62; OF:47.
- F3.16 A map with more than 20 distinct keys (`MAP_KEYS = 20`), or with a key that is not a name, gets the path segment `[]` for its keys. TEX:63.
- F3.17 The id field is the field whose value equals the record's key in every record. TEX:64. OF:41 requires `id_field` to be one of `fields`.
- F3.18 If no field qualifies, code adds the field `<type>_id` and uses it as id field. TEX:65.
- F3.19 A text field is a foreign key when at least 90% of its distinct values (`FK_OVERLAP = 0.9`) are ids of one type. TEX:66. Stored in `foreign_keys` as {field path: type name}. OF:42.
- F3.20 `value_type` of a field is one of `string integer number boolean object list any`. A field may carry `enum` (non-empty list of scalars). OF:47-49.
- F3.21 `original` holds the source name (file stem or map key) when it differs from `name`. OF:45.
- F3.22 Type names are made singular after the safe-name step; a clash gets `_2`, `_3`. A reserved or taken type name gets the parent type's name in front if nested, else `t_`. OF:77-78; TEX:100.
- F3.23 Reserved names: `args today db db_all shown shown_all events date len sum any all item get self this`, Python keywords, `AND OR NOT`. OF:180; TEX:97-98.

## C. Tools and actions

- F3.24 Every domain tool becomes an action, read or write. TEX:69; OF:31.
- F3.25 Stage 0 adds one generic action to every domain: tool `respond`, kind `respond`, `writes` false, with exactly one arg `text` (string). At most one tool has kind `respond`. TEX:70; OF:68-73,182.
- F3.26 A domain tool whose safe name would be `respond` is renamed `respond_tool`. OF:71-72; TEX:98.
- F3.27 The reply reaches the rules under the arg name `text`. TEX:71. [dns] today the step carries `content`, so `args['text']` reads fail; fix decided (P12-3, W1-A item 3). SHEET:141.
- F3.28 Tool `kind` is `read`, `write` or `respond`. `writes` is true exactly when `kind` is `write`. Missing `kind` on load: `write` if `writes`, else `read`. `save` always writes it. OF:56,182.
- F3.29 Read tools and `respond` have no `effect`/`target_*` keys (save leaves them out). Read tools keep their args. OF:65-66.
- F3.30 `original` holds the tool's real name (what the agent calls) when it differs from `name`. TEX:103; OF:57.
- F3.31 The guard maps the real name of each call to its action name once per check, before the rule lookup. TEX:104. [dns] today a camelCase real name finds no rule and is allowed (P12-20/P12-42, ticket W1-A). SHEET:139.
- F3.32 Tool name `safe_name` rules: camelCase -> camel_case, any other character -> `_`, lower case, `n_` before a leading digit (`getUserDetails` -> `get_user_details`). TEX:93-96; OF:76-77.
- F3.33 A tool name that is a Python keyword or a reserved expression word (e.g. `class`, `len`), or is `respond`, gets `_tool` after it. TEX:97-98; OF:78.
- F3.34 A tool-name clash gets `_2`, then `_3`. TEX:99; OF:78.
- F3.35 Every real tool name is reserved before any safe name is given out, so a safe name never equals the real name of another tool. TEX:101-102. [dns] (the `date` / `date_tool` case; P12-21, W1-I). SHEET:140.
- F3.36 Field and arg `path`s keep the real keys (they read DB rows and call arguments). Item names use the safe form of each path part (`dueDate` -> `book_loan__due_date`). TEX:105; OF:79-80.

## D. Arguments

- F3.37 Args come from each tool's JSON schema. Paths are built as for fields (dotted, `[]` for arrays). TEX:75-76.
- F3.38 A type list such as `["string","null"]` is read by its non-null member. TEX:77.
- F3.39 A nullable list counts as a list: an `anyOf` or `oneOf` of an array and null. TEX:78. [dns] SHEET:162 says `anyOf` (P12-24, W1-I). See C3.5.
- F3.40 Arg keys: `path`, `value_type`, optional `enum`, optional `refers_to` (type whose id it holds), optional `owner` (bool, default false). OF:82.
- F3.41 An arg refers to a type when its name points to exactly one type. TEX:79.
- F3.42 A name points to a type when it is that type's id-field name, or the name of a foreign-key field holding ids of that type. `payment_id` points to `payment_method` because `reservation.payment_history[].payment_id` holds payment-method ids. TEX:80-82.
- F3.43 Name trial order: the arg's last path segment; its singular; then each shorter ending of two or more of its words (longest first), each followed by its singular. `new_item_ids` tries `new_item_ids`, `new_item_id`, `item_ids`, `item_id`. TEX:83-86.
- F3.44 The first trial name that points to exactly one type decides. A name pointing to two or more types is passed over. Only names are compared (no value checks). TEX:87-89.
- F3.45 Read tools get `refers_to` the same way as writes. OF:66.
- F3.46 Validator: `refers_to` must be a type; `owner` needs `refers_to`; at most one owner per tool; arg paths valid and unique. OF:182.

## E. Tag intake

- F3.47 Tags reach Stage 0 in one of three ways, in this order: a tag table given by the caller, else the tagger, else none. TEX:160.
- F3.48 A table entry is a tag as text, or an object with `tag`, `target_arg`, `target_type`. TEX:161.
- F3.49 A table entry of true or false is no tag: the tool is a write with unknown effect. TEX:162; SHEET:154.
- F3.50 With no table and no tagger, every tool is a write with unknown effect, and the log says so. TEX:163-164; SHEET:151.
- F3.51 A tool the given table leaves out counts as unclear. TEX:165.
- F3.52 Code never guesses an effect from the schema or from words in the tool name. TEX:166-167.
- F3.53 Only the exact string `read` counts as read tag; a missing, unclear or invalid label is a write with unknown effect. TEX:153,178; SHEET:149,384.
- F3.54 [dns] Through the table path, only the exact `read` counts (today `as_write` strips and lower-cases, so `" READ "` is read, and a model `"write"` is not logged). P12-81, W1-H. SHEET:157.

## F. Tag to effect

- F3.55 Tag `read` (exact): always accepted. Read tool, no target. TEX:178.
- F3.56 Tag `update` is accepted only when all five hold: (1) `target_arg` is the path of one of the tool's args; (2) that arg is not a list; (3) it has `refers_to`; (4) `refers_to` equals `target_type`; (5) the arg is in the schema's `required` list, and so is each object on its dotted path. Result: write tool, `effect: update`, with its `target_arg` and `target_type`; Stage 0 adds its `target_id` item. TEX:179; SHEET:152. (1)-(4) built; (5) [dns] P12-22, W1-I (SHEET:161).
- F3.57 Tag `create` is accepted when `target_type` names a type in O. Result: write tool, `effect: create`, `target_arg` null, `target_source` null. TEX:180; SHEET:153; OF:61-62.
- F3.58 Any other tag (`unclear`, `write`, `Read`, a bool, no tag) or a failed check: write tool with unknown effect. `target_type` and `target_arg` stay empty. No `target_id` item. TEX:181; SHEET:154.
- F3.59 Both type checks compare exact text against type names in O. A near miss (`Order` vs `order`) gives unknown effect. The tagger never sees the type names. TEX:188-191.
- F3.60 For an accepted create, `owner` is set on the one non-list arg that refers to a type where the new row's type has a non-list foreign key to that same type (`book_reservation`: owner `user_id`). With none or several such args, no arg is owner. TEX:195-198; OF:82.
- F3.61 Write tools have `effect` in {create, update}; cancel and delete count as `update`. `target_type` is a type. OF:59-60,182.
- F3.62 `target_source` is set on every accepted update and is `foreign_key` or `tagged`. OF:62,182. (See G3.6.)

## G. The tagger

- F3.63 The tagger is one LLM call per domain, cache key `tag_<domain>`. It sees only each tool's name, description and arg schema. TEX:149-150; SHEET:144.
- F3.64 Per tool it answers `tag` (read/update/create/unclear), `target_arg`, `target_type`, and a one-line `reason`. TEX:154-155; SHEET:145.
- F3.65 The answer is one JSON object with a list `tools`. Each row has exactly five keys: `tool`, `tag`, `target_arg`, `target_type`, `reason`. TEX:204-205.
- F3.66 With a given table, the tagger-answer step does not run. TEX:203.
- F3.67 Backend error (network, API, a missing file answer, an answer written for an earlier version of the request, `AnswerPending`, `StaleAnswer`): the build stops. No such error becomes a tag. TEX:213; SHEET:156.
- F3.68 Answer not JSON, no list `tools`, or a repeated key in any object: the whole answer is unusable, every tool counts as unclear. TEX:214. [dns] repeated-key refusal (P12-13, W1-H). SHEET:160.
- F3.69 A row that is not an object, or whose `tool` is not text: ignored. TEX:215.
- F3.70 A row naming a tool the domain does not have: ignored. TEX:216.
- F3.71 A row whose keys are not exactly the five: that tool counts as unclear. TEX:217. [dns] P12-82 (W1-H). SHEET:158.
- F3.72 Two rows for one tool that agree on `tag`, `target_arg`, `target_type`: one is used. TEX:218.
- F3.73 Two rows for one tool that differ in any of those three: unclear; the log calls it a conflict. TEX:219. [dns] P12-12 (W1-H). SHEET:159.
- F3.74 A tool no row names: unclear. TEX:220.
- F3.75 A tag not exactly `read`, `update`, `create` or `unclear` (e.g. `write`, `Read`): unclear. TEX:221.
- F3.76 Code logs every ignored row and every unclear tool. TEX:206.
- F3.77 The log has one line per unknown effect with the failed check, plus one count line `effect unknown: N of M write tools` with their names. TEX:226-227; SHEET:155.
- F3.78 The build summary counts the lines for ignored rows and unclear tools. TEX:228.
- F3.79 [dns] The Stage 0 log is kept in the run folder, with a fallback-line count in `summary.json`. P12-90, W3-B. SHEET:163.
- F3.80 [prompt] Tagger prompt: "Adding a record under a parent is `create`, even if the parent's id is an argument." In TPROMPT at 179957e. TEX:231; SHEET:164.
- F3.81 [prompt] Tagger prompt asks for the target type as the kind of row the call changes. Not in TPROMPT at 179957e (P12-11). TEX:232; SHEET:165.
- F3.82 [prompt] Tagger prompt asks the model to treat a call that sends, notifies or pays outside the system as a change, not a read. Not in TPROMPT at 179957e (P12-83). TEX:233; SHEET:167.
- F3.83 Known hole, stays: an answer wrong in both target fields with matching wrong type passes the compare (add-note example). TEX:236-238; SHEET:166.

## H. Layer-0 items

- F3.84 Stage 0 makes four layer-0 kinds (five rows): `db_field`, `call_arg`, `target_id`, `log_event` plain, `log_event` per argument. TEX:109-110,114-125.
- F3.85 `db_field`: one per field of each type whose value is not an object or a list. Name `<type>__<path>`. Keys `type`, `path`. Value: that field of a row of the type. TEX:119; OF:103,121.
- F3.86 `call_arg`: one per arg of every action, `respond` included (`respond__text`). Name `<tool>__<path>`. Keys `tool`, `path`. TEX:120; OF:104,122.
- F3.87 `target_id`: one per write tool with accepted effect update. Name `<tool>__target`. Key `tool`. Value: id of the row the call changes (the arg named by `target_arg`). TEX:121; OF:105.
- F3.88 `log_event` plain: one per action except `respond`. Name `<tool>__ok_call`. `arg` null, `ok` true. TEX:122; OF:106,123. (`ok` for plain events: example shows `true` on the per-arg event, see G3.9.)
- F3.89 `log_event` per arg: one per arg of such an action that has `refers_to`. Name `<tool>__<arg>_ok_call`. `arg` = that arg path. TEX:123; OF:106,121.
- F3.90 In names, each path segment is made safe, `.` becomes `__`, `[]` is dropped: `passengers[].first_name` of `reservation` -> `reservation__passengers__first_name`. TEX:127-130; OF:121.
- F3.91 A name already taken gets `_2`, then `_3`. TEX:131.
- F3.92 Naming order: target ids and log events get their names before call args, so `<tool>__target` is always the target id; a call arg named `target` becomes `<tool>__target_2`. TEX:133-135. (P12-44, W2-I.)
- F3.93 Example (baggage tool `update_reservation_baggages`, args `reservation_id`, `total_baggages`, `nonfree_baggages`, `payment_id`): 4 call_arg items, 1 target id `update_reservation_baggages__target`, 3 log events (plain, on `reservation_id`, on `payment_id`). `reservation.passengers` (a list) has no item; `reservation__passengers__first_name` does. TEX:139-143; SHEET:128.
- F3.94 The example rule reads `reservation.passengers`, `reservation.cabin`, `reservation.user_id`, `user.membership`; arrows in the figure are id references found by code (arg: by name; field: by stored values). `reservation_id` of the baggage call is the one tagged link. TEX:18-30; SHEET:129.

## I. Added-by-Stage-1 context (specified here, not built in Stage 0)

- F3.95 A subtype stores its parent (a type or another subtype); rules on the parent reach the subtype. TEX:42-45; SHEET:132; OF:88.
- F3.96 A subtype has exactly one test (`expr` or `item`; `item` names a `non_code` item). TEX n/a; SHEET:133; OF:89. (See C3.2.)
- F3.97 `derived_from` is computed by code: exactly the O names the expression uses. Helpers and key args are not listed. TEX:50-51; SHEET:134; OF:184.

## Gaps

- G3.1 Input formats are not specified: shape of the DB data files (record map vs list, file naming, how a "map whose entries carry their own key" is recognized), and of the tool-schema file. `specs/v4_formats.md` is missing. Builder cannot write the reader.
- G3.2 "Made singular" has no rule (irregular plurals, words ending in `s` such as `address`/`status`, already-singular names). Needed for type names and arg name trials (F3.13, F3.43).
- G3.3 "A key that is not a name" (F3.16) is undefined. Is it the identifier regex?
- G3.4 FK detection (F3.19) leaves open: min number of distinct values, ties between two types at >=90%, self references, how ids of each type are collected (top-level file keys vs `id_field` values), nested types, and numeric ids.
- G3.5 Field `value_type` inference from stored values is not stated: mixed types, null-only fields, ints vs numbers, when `enum` is emitted, when `any`, object/list leafs.
- G3.6 `target_source` value for Stage-0 updates: `foreign_key` vs `tagged` (OF:62) is not tied to a rule. Update acceptance always needs a tag, so when is it `foreign_key`?
- G3.7 Order of lists in O (types, tools, items, fields, args) and of rows in logs is not stated. Needed for determinism and the item-name clash rule (who gets `_2`). Only the order target/log before call_arg is given (F3.92); db_field position relative to the rest is not.
- G3.8 Order of safe-name clashes for tools/types (which of two clashing tools keeps the plain name) is not stated.
- G3.9 `ok` value of plain `log_event` items is not stated (`true`, or `null` = both). OF example shows `ok: true` on a per-arg event; TEX:122 says "a successful call".
- G3.10 Type-name collision handling for reserved or taken names: "parent type's name in front" format (separator? `parent_child`?) and `t_` prefix join are not given exactly.
- G3.11 Safe name for types: does the camelCase/other-character rule apply to type names before singularizing, and to field/arg path parts in item names exactly as to tools? (OF:76 says tools and types; OF:80 says item parts.) The `n_` digit rule for item path parts is unstated.
- G3.12 How the caller supplies the tag table (function arg, file) and how the tagger backend is selected and cached; the `tag_<domain>` key format with the call API is not in section 3.
- G3.13 The exact tagger prompt text, system message and schema JSON are not in section 3 (TPROMPT is out of my scope). Needed to build the tagger stage.
- G3.14 `required` check (F3.56 (5)): behavior when the schema has no `required` key at all, or when the dotted path crosses an array.
- G3.15 `refers_to` for args of non-string type, enums, or list args (`[]` paths) is not stated. Only the target-arg check says "not a list".
- G3.16 `owner` choice when the tag is not accepted, and for update tools (F3.60 covers only accepted creates). Assumed: never set. Not stated.
- G3.17 Output location/name of O and the log, and the file's `domain` and `about` content, for Stage 0 (only the run-folder log is mentioned, SHEET:163).
- G3.18 Behavior when two real tool names have the same safe name AND one equals a reserved word (combined clash/reserved order).
- G3.19 What "the log says so" (F3.50) and logging of ignored rows must contain; no log line format is given beyond `effect unknown: N of M write tools`.
- G3.20 `db_field` for a field whose `value_type` is `any` or null-only: item made or not? "not an object or a list" leaves `any` open.

## Contradictions

- C3.1 Item name case. TEX:10 and SHEET:124 say lower case only. OF:180 validator regex `^[A-Za-z][A-Za-z0-9_]*$` allows upper case; OF:81 says "Stage 0 makes them lower case", validate requires lower-case only for tool names.
- C3.2 Subtype test key. SHEET:133 says `test_expr` / `test_item`. OF:89 says `test` = `{"expr"}` or `{"item"}`. (Format spec wins for the file.)
- C3.3 Log events per tool. SHEET:137 says "a log event per tool". TEX:122 and OF:123 exclude `respond`.
- C3.4 Tagger prompt content. TEX:231-233 says the prompt asks for the target type as "kind of row" and about send/notify/pay. SHEET:165,167 says these lines are not in TPROMPT at 179957e (decided as prompt-only).
- C3.5 Nullable list schema. TEX:78 says `anyOf` or `oneOf`. SHEET:162 says `anyOf` only.
- C3.6 Update `required` check. TEX:179 includes "so is each object on its dotted path". SHEET:161 says only "in the schema's required list".
- C3.7 Duplicate/conflict handling wording. SHEET:158 says extra/missing keys are "refused"; TEX:217 says the tool counts as unclear. SHEET:160 says a repeated key is "refused"; TEX:214 says whole answer unusable, all tools unclear. (Likely the same; wording only.)
- C3.8 Type-name collisions. OF:78 says a reserved word in a type gets "a prefix"; TEX:100 says parent name if nested, else `t_`. Compatible but OF is less exact.
- C3.9 `target_source`. OF:62 allows `tagged` or `foreign_key`; TEX:179 describes only tag-based updates with a check on a foreign-key-derived `refers_to`. Neither says how the value is chosen (see G3.6).
- C3.10 Table entry strictness. TEX:153,178 says the tag must be exactly `read`; SHEET:157 says today's table path strips and lower-cases (decided to fix). Not a conflict once [dns] is read, but code at 179957e differs.
