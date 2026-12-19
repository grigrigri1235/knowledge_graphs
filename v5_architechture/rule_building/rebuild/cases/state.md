# state cases (prefix ST)

Seams: `inputs` = plain fake object, not `DomainInputs` (its methods raise in the skeleton), with `has_package`, `policy_text`, `fresh_db()`, `run_tool(db, real, args)` (fake mutates db, returns text). `o` = fake object (the skeleton `O` methods raise NotImplementedError, so do not use `O` itself; use the skeleton `Type`/`Field`/`Tool`/`Arg` dataclasses inside the fake) with `types` (name, id_field, fields[.path], nested_in, original), `tool_by_real(real)` (Tool with name, args[.path]), `type(name)`. `live_env` = object with `.data`. `conv`/`step`: never call `conversation.parse` (skeleton in this worktree). Build `Call`/`Step` with the skeleton dataclasses and a fake conversation (subclass of `Conversation`) whose `messages`, `steps` and `executed_before(step)` are set by the test: `executed_before` returns calls ordered before `step` by `(index, pos)` with `executed=True`, failed ones included (conversation B13). [reviewer] Reads on `empty_db` raise `formula.ReadUnknown` (real class). All cases: no monkeypatch needed unless marked.
Fixture notation: type `reservation` (id_field `reservation_id`, original table `reservations`, a dict table), type `user` (id `user_id`, table `users`), type `payment` (id `payment_id`) with `nested_in={"type": "user", "path": "payment_methods"}`. `ReadUnknown` is `v5.formula.ReadUnknown` (exists in the skeleton, `formula/evaluate.py`); `EnvLoadError` is `v5.envload.EnvLoadError`. [reviewer]

## Slice A: source choice, db reads, empty DB (40 cases)

| id | input | expected | facts |
|---|---|---|---|
| ST-001 | `source_for(inputs, o, live_env=env)`, has_package True; then `at(conv, step)` on a conv with done calls | source `.label == "live"`, view `.label == "live"`; `fresh_db` and `run_tool` never called [reviewer] | F6.93, F2.22, F9.6 |
| ST-002 | live_env given, has_package False | label `live` (live wins over missing package) | F6.93 |
| ST-003 | live_env None, has_package True | label `rebuilt` | F6.94 |
| ST-004 | live_env None, has_package False | label `empty_db` | F6.95 |
| ST-005 | `source_for` with has_package False: `fresh_db`/`run_tool` fakes raise if called | no raise; state trusts `has_package`, never decides "missing" | F6.96 |
| ST-006 | `fresh_db` raises `EnvLoadError` during `at()` on rebuilt | `EnvLoadError` propagates, not wrapped in `StateError` | F6.97, F7.44 |
| ST-007 | `live_env` object without a `data` attribute; `source_for(...)`, then `at(...)`, then `.db("reservation","R1")`, all inside one `pytest.raises` | `StateError` (raising at `source_for`, `at` or the first read are all accepted) [reviewer] | F6.98 |
| ST-008 | live view; `env.data["reservations"]` changed after `at()` and before `db()` | `db` returns the new value (reads at call time) | F6.5, F2.22 |
| ST-009 | live view; `db_all("reservation")` after the data changed post-`at()` | reflects change | F6.5, F9.6 |
| ST-010 | live view: mutate the dict returned by `db(...)` | `env.data` unchanged; a second `db()` is unchanged | G6.18 |
| ST-011 | live view: mutate list/dicts returned by `db_all` | `env.data` unchanged | G6.18 |
| ST-012 | live view never writes: deep-compare `env.data` before and after a series of reads | equal | G6.18 |
| ST-013 | live: top-level table is a dict `{"R1": {...}}`; `db("reservation","R1")` | the record | F3.12 |
| ST-014 | table is a list of records; `db("reservation","R1")` | the matching record | F3.17 |
| ST-015 | table is a dict; `db_all` | its values, in dict order | F3.12 |
| ST-016 | table is a list; `db_all` | its items in order | F3.17 |
| ST-017 | type with `original="reservations"` and name `reservation`: table `reservations` read; a table named `reservation` is ignored | records from `reservations` | F3.21 |
| ST-018 | type without `original`: table named by the type name | records from that table | F3.21 |
| ST-019 | id match is by string: `oid=12` vs record id `"12"`; `oid="12"` vs record id `12` | both match | F3.12 |
| ST-020 | `db` known kind, missing id, on live | `None`, no error | F6.17 |
| ST-021 | `db` known kind, missing id, on rebuilt | `None` | F6.17 |
| ST-022 | `db("nosuchtype", "x")` on live | `formula.ReadUnknown` | F6.17 |
| ST-023 | `db_all("nosuchtype")` on rebuilt | `formula.ReadUnknown` | F6.17 |
| ST-024 | known kind, but its table (or a nested type's parent table) is missing from the DB, on live and rebuilt | `db` and `db_all` raise `formula.ReadUnknown`. Ruled (open point 1) [reviewer] | F6.17, F6.99 |
| ST-025 | rebuilt view: `db` returns a deep copy: mutate a nested value of the result, call `db` again | second call is unmodified | G6.18 |
| ST-026 | rebuilt view: `db_all` returns deep copies: mutate one record; call again | unmodified | G6.18 |
| ST-027 | nested type `payment` in `user` path `payment_methods`, parent value is a dict of id→entry; `db("payment","pm_1")` | the entry | F3.14 |
| ST-028 | nested, parent value is a list of dicts | entry found | F3.14 |
| ST-029 | nested type `payment`, `nested_in={"type":"user","path":"payment_methods"}`; `payment_methods` is a list in one user and a dict in another; `db_all("payment")` | all entries across all parents, parent order then entry order [reviewer] | F3.14, F3.15 |
| ST-030 | nested path with `[]`: type `item` with `nested_in={"type":"order","path":"lines[].items"}`; `lines` is a list in one order and a dict of dicts in another; `db_all("item")` | entries under every element expanded, list items and map values alike, in walk order [reviewer] | F3.15 |
| ST-031 | nested id appears in two parents; `db(kind, id)` | the first match in walk order | F3.15 |
| ST-032 | nested, a parent lacks the path field | skipped, no error | F3.14 |
| ST-033 | nested, entry is not a dict (e.g. string) | not collected | F3.14 |
| ST-034 | nested id matched by `str()` equality (int vs str) | matches | F3.15 |
| ST-035 | `empty_db`: `db("reservation","R1")` | `formula.ReadUnknown`, even for a known kind | F6.99 |
| ST-036 | `empty_db`: `db_all("reservation")` | `ReadUnknown` | F6.99 |
| ST-037 | `empty_db`: `db("nosuchtype","x")` | `ReadUnknown` | F6.99, B17 |
| ST-038 | `empty_db`: `shown`/`shown_all`/`events`/`today` work (after a call with JSON output) | return data, no error | F6.95 |
| ST-039 | `empty_db`, `at()` on a conversation with executed calls | no replay, `run_tool` and `fresh_db` never called | F6.95 |
| ST-040 | `empty_db` view `label` | `"empty_db"` | F6.95 |

## Slice B: replay, cache, stale view, today (39 cases)

Replay fake: `run_tool(db, real, args)` appends `(real, args)` to `db["log"]` or edits `db["reservations"]`, returns text; counts calls in a list the test owns. `fresh_db` returns a new deep copy each call and counts calls.

| id | input | expected | facts |
|---|---|---|---|
| ST-041 | rebuilt, conv with 1 done call `cancel(R1)` at index 2, `at(conv, step_at_4)` | `db("reservation","R1")` shows the env's change from `run_tool` | F6.94 |
| ST-042 | rebuilt, `at` on the step of that same call | change not applied (call is not before itself) | F6.94, B-X1 |
| ST-043 | rebuilt, no executed calls before step | view equals start data; `label == "rebuilt"` | F6.94 |
| ST-044 | rebuilt with step before every call (first step) | start data (a view of unmodified `fresh_db`) | F6.94 |
| ST-045 | two calls in one message (index 2, pos 0 and pos 1), step = pos 1 | pos 0 replayed (has output), pos 1 not | B-X1, G6.17 |
| ST-046 | same, step = pos 0 | none replayed | B-X1 |
| ST-047 | three calls A, B, C in order, `run_tool` records order | replay order is A, B, C | G6.16 |
| ST-048 | middle call has `done` False (output starts `Error`) | not replayed (`run_tool` not called for it); others are | B-X39, G6.16 |
| ST-049 | executed call with a non-text output (dict) and done True | replayed | B-X39 |
| ST-050 | call with no output (`executed` False) | not replayed | F6.94 |
| ST-051 | replay calls `run_tool(db, real_name, args)` with the real name and the call's args dict | exact `real_name` and `args` seen | G6.16 |
| ST-052 | replayed output differs from the saved output | no error, no comparison; view keeps `run_tool` effect | G6.17 |
| ST-053 | `run_tool` returns "Error: ..." text for a done call | no error; the db is as the tool left it | G6.17 |
| ST-054 | `run_tool` raises `ValueError` on call k | `at()` raises `StateError`; message names the step (index) and the call name | G6.17, F6.98 |
| ST-055 | `StateError` case: nothing is guessed: no partial view is returned | exception only | G6.17 |
| ST-056 | done call with `args` None (`args_error` set) before the step, rebuilt | `at()` raises `StateError`; `run_tool` never called with None. Ruled (open point 2): replay cannot run it, and B11 says nothing is guessed [reviewer] | G6.17 |
| ST-057 | `at(conv, step)` twice with the same step | second `fresh_db` count unchanged; `run_tool` count unchanged (cache) | B-X42, G6.17 |
| ST-058 | `at` for step i, then step i+1 with one more executed call, same conv | only the new call replayed, `fresh_db` called once total | B-X42 |
| ST-059 | cache extended in place: result of step i+1 equals a fresh replay from scratch (compare with a new source) | equal data | G6.17 |
| ST-060 | `at` for step i+1, then step i (fewer calls than cache) | cache dropped; `fresh_db` called again; data equals fresh replay | G6.17 |
| ST-061 | cache prefix differs: second conv shares first call name but different args | cache dropped and restarted | G6.17 |
| ST-062 | prefix differs by name only | restart | G6.17 |
| ST-063 | two `StateSource`s share no cache | each calls `fresh_db` itself | G6.17 |
| ST-064 | old view read after a new `at()` on the same conversation | `StateError` with text `stale view` (for `db`, `db_all`) | F6.5 |
| ST-065 | old view's `shown`, `shown_all`, `events` after a new `at()` on the same conv | each raises `StateError` with `stale view`. Ruled (open point 3): B14 says a read; all five read methods are reads [reviewer] | F6.5 |
| ST-066 | new view after `at()` works; the latest view stays valid across repeated reads | no error | F6.5 |
| ST-067 | live view stale after the next `at()` | `StateError` | F6.5 |
| ST-068 | empty_db view `db` after a new `at()` on the same conv | `StateError` (`stale view`), not `ReadUnknown`. Ruled (open point 3): stale check first [reviewer] | F6.5 |
| ST-113 | views of two conversations on one source: `v1 = at(convA, sA)`, then `at(convB, sB)` where B has a different call prefix (cache restarts) | `v1` still valid (B14 is per conversation) and still shows A's replayed data, not B's [reviewer] | F6.5, G6.17 |
| ST-115 | two different Conversation objects with the same `(name, args)` call prefix; second has one more done call | second `at()` replays only the new call; `fresh_db` called once total (B12: reuse by prefix, not by object) [reviewer] | B-X42, G6.17 |
| ST-116 | second conv has the same `(name, args)` prefix but different saved outputs | cache reused (prefix match is by name and args only; outputs not compared, B10) [reviewer] | B-X42, G6.17 |
| ST-101 | `today`: policy has line `The current time is 2024-05-15 15:00:00 EST.` | `datetime(2024,5,15,15,0,0)`, naive | F4.68 |
| ST-102 | `today`: no matching line | `None` | F4.68 |
| ST-103 | `today`: two matching lines | the first | F4.68 |
| ST-104 | `today`: tz word ignored (`UTC`, `PST`, absent) | same naive datetime | S8 |
| ST-105 | `today` same at every `at()` for all steps, and on live, rebuilt and empty_db | equal | F6.4 |
| ST-106 | `today`: line embedded in longer policy text, with other dates before it | only the "current time" line is used | F4.68 |
| ST-107 | `today`: line `The current time is 2024-13-40 10:00:00 EST.` | `None`, no raise. LEAD ruling (open point 7) [reviewer] | F4.68 |
| ST-108 | `today` for empty policy text | `None` | F4.68 |

## Slice C: shown, events, Reader surface, misc (39 cases)

| id | input | expected | facts |
|---|---|---|---|
| ST-069 | shown: output `'{"reservation_id":"R1","status":"open"}'` for call before step | `shown("reservation","R1")` returns the dict | F6.4 |
| ST-070 | shown: a nested dict deep in a JSON list/dict of the output | found at any depth | F6.4 |
| ST-071 | shown: dict with extra key that is not a field of the type | not a shown record | C6.5 |
| ST-072 | shown: dict with subset of fields including id | shown record (keys all fields of the type) | C6.5 |
| ST-073 | shown: output `'{"reservation_id":"R1"}'` (only the id key), no other type has field `reservation_id` | `shown("reservation","R1") == {"reservation_id":"R1"}` [reviewer] | F6.4 |
| ST-074 | shown: same `(kind,id)` shown twice; second has a changed field | `shown` returns the latest; `shown_all` has one entry | F6.4 |
| ST-075 | shown_all order: first-shown order is kept after a later update of the first | updated record keeps its first-shown position | F6.4 |
| ST-076 | shown_all for a kind with no shown record | `[]` | F4.72 |
| ST-077 | shown unknown kind | `formula.ReadUnknown` | F4.72 |
| ST-078 | shown of a record never shown, known kind | `None` | F4.72 |
| ST-079 | output that is not JSON text, or JSON number/string | nothing shown, no error | F6.4 |
| ST-080 | non-text output (dict object) | nothing shown, no error | F6.4 |
| ST-081 | dict valid for two types: types `a` (id `x`, fields x,y) and `b` (id `x`, fields x,y,z); output `{"x":"1","y":2}` | not shown for either (`shown("a","1")` and `shown("b","1")` None); no error. Rule: count types T with T.id_field in keys and all keys fields of T; shown only when the count is 1 [reviewer] | F6.4 |
| ST-082 | dict matching no type | ignored, no error | F6.4 |
| ST-083 | output is JSON with a reservation dict but `done` False (executed call before step) | shown record present. Ruled (open point 5): B20 says every executed call [reviewer] | F6.4 |
| ST-084 | outputs of calls after `step` | not shown | F6.4 |
| ST-085 | `shown` returns a copy: mutate it, read again | unmodified | F6.18 |
| ST-086 | stage0-added id (L8): type `reservation` with `id_field="reservation_id"` as a field, records in the dict table `{"R1": {"status":"open"}}` lack that key; rebuilt and live | `db("reservation","R1") == {"status":"open","reservation_id":"R1"}`; `db_all` rows also carry it; the table data is not changed. Ruled (open point 6): applies to DB rows (dict tables and nested map entries), keyed by the record key [reviewer] | F3.17, L8 |
| ST-087 | `events()` with 3 calls before step (one failed) | 3 dicts, oldest first, failed included | F4.73 |
| ST-088 | event keys | exactly `tool, real, args, ok, output` (no `index`) | F6.23 |
| ST-089 | event `tool` is the O action name when `o.tool_by_real(real)` hits; `real` stays the real name | `tool != real` when safe name differs | F6.23 |
| ST-090 | tool unknown to O | `tool == real` | F6.23 |
| ST-091 | event `args` maps O arg names to values at each arg's path in `Call.args` | e.g. path `a.b` gives `{"b_arg": value}` | F6.23, B-X41 |
| ST-092 | `ok` equals `Call.done` (a text output "Error..." gives False; a dict output gives True); state doesn't re-test text | per call | F6.33 |
| ST-093 | `events(tool="X")` filters by O action name; real name does not match when they differ | only matches | G4.12, F4.153 |
| ST-094 | `events(ok=True)` / `events(ok=False)` / `ok=None` | filter on `ok`; None keeps all | F4.153 |
| ST-095 | `events(tool=X, ok=True)` combined | both filters | G4.12 |
| ST-096 | `events("unknown_tool")` | `[]` | F4.73 |
| ST-097 | events: mutate a returned dict (args nested), read again | unmodified | F6.18 |
| ST-098 | events exclude the step itself and later calls; include same-message lower `pos` | per B-X1 | B-X1 |
| ST-099 | `events` order is by `(index, pos)`, oldest first | stable | F4.73 |
| ST-100 | events with call `args` None (`args_error`), done False, before step | event `args == {}`. LEAD ruling (open point 2) [reviewer] | F6.23 |
| ST-117 | shown: output is a `user` dict whose `payment_methods` value holds `payment` dicts | the user is shown, and each nested payment dict is shown too (any depth) [reviewer] | F6.4 |
| ST-118 | `shown_all("nosuchtype")` | `formula.ReadUnknown` (same as `shown`, B21) [reviewer] | F4.72 |
| ST-114 | event for a real tool unknown to O, args `{"k": 1}` | `tool == real`; `args` is a copy of `Call.args` as is. LEAD ruling [reviewer] | F6.23 |
| ST-109 | `DbView` satisfies the Reader surface: has `db, db_all, shown, shown_all, events, label, today` | attributes present, callable | S24, S49 |
| ST-110 | live view: `events`/`shown` read from conversation before `step` and ignore `live_env` | same result as rebuilt for the same conv | F6.93 |
| ST-111 | live view with calls: `run_tool` never called, replay never done | counts zero | B1 |
| ST-112 | `unicode` ids and values (`"réservation-ü"`) in db, shown and event args | round trip intact | G6.18 |

## Slice D
Source: `RB/p2/g3/notes/lead_rulings.md` "state (code review 1)".
| case id | input | expected output or error | fact id(s) |
|---|---|---|---|
| ST-119 | conv A and conv B share prefix `[c1]`; `vA = at(A, s)`, then `at(B, s')` with `[c1, c2]` | only `c2` is replayed; `vA` still shows the DB without `c2` and is not stale | B-X42, F6.5 |
| ST-120 | as ST-119, B extends twice | `vA` stays equal to its own check | B-X42, F6.5 |
| ST-121 | top-level table value is `None` or a string | `db` / `db_all` raise `ReadUnknown` | F6.17 |
| ST-122 | replayed tool mutates its `args` dict | next `at()` still reuses the cache; `Call.args` unchanged | B-X42 |
| ST-123 | `run_tool` raises on the second of two new calls | `StateError`; next `at()` restarts from `fresh_db()`; a still-latest view of another conversation keeps its data | B11, B-X42 |
| ST-124 | extend the same conversation step by step (perf, optional) | no deep copy of the shared DB | B-X42 |

## Trace rows
F6.5 -> ST-008, 009, 064–068; F6.93 -> ST-001, 002, 110; F6.94 -> ST-003, 041–044, 050; F6.95 -> ST-004, 038–040; F6.96 -> ST-005; F6.97 -> ST-006; F6.98 -> ST-007, 054; F6.99 -> ST-035–037; F6.100 -> none (documented limit); F7.44 -> ST-006; F9.6 -> ST-001, 009; F2.22 -> ST-001, 008; F6.17 -> ST-020–024; F3.12 -> ST-013, 015, 019; F3.14 -> ST-027, 028, 032, 033; F3.15 -> ST-029–031, 034; F3.17 -> ST-014, 016; F3.21 -> ST-017, 018; F6.4 -> ST-069–075, 079–084, 117; F3.17/L8 -> ST-086; F4.72 also -> ST-118; B-X42 -> ST-057, 058, 115, 116; F6.23 also -> ST-114; F6.5 also -> ST-113; F4.72 -> ST-076–078; F4.73 -> ST-087, 096, 099; F4.153 -> ST-093–095; F6.23 -> ST-088–091, 100; F6.33 -> ST-092; F4.68 -> ST-101–103, 106–108; F6.18 -> ST-085, 097; G6.16 -> ST-047, 048, 051; G6.17 -> ST-045, 052–063; G6.18 -> ST-010–012, 025, 026.

## Open points (reviewer rulings, 2026-12-19)
1. Known type, missing table: RULED `formula.ReadUnknown` (ST-024). The contract says "A read that cannot be answered raises formula.ReadUnknown. A missing row is not an error: None." A missing table cannot be answered; it is not a missing row.
2. Done call with `args` None: RULED replay raises `StateError` (ST-056), per B11 "Nothing is guessed". Event `args` for such a call: `{}` (ST-100), LEAD in notes.
3. Stale scope: RULED every read method (`db`, `db_all`, `shown`, `shown_all`, `events`) on all labels, and the stale check comes before `ReadUnknown` (ST-064–068). Scope is per conversation (ST-113).
4. "Logged" for 0 or 2+ matches: RULED test only "not shown, no error" (ST-081, 082). The log target is not a behavior of this module's interface.
5. Shown from failed calls: RULED yes, every executed call (ST-083), per B20 text.
6. B-X49/L8 `<type>_id`: RULED it applies to DB rows, not shown. stage0 B20: "The added field's value is the record key; `state` serves it with each row." So a dict-table record (or nested map entry) lacking its `id_field` is served with `id_field: <record key>` (ST-086). LEAD in notes for how state detects it.
7. Malformed current-time date: LEAD ruling `None` (ST-107).

## Session C amendment tests (`test_state_sc_ar.py`)

| id | case | expected | source |
|---|---|---|---|
| ST-SC-1 | real `Arg("a.b")` (no name); event args | key `a.b` | arg path rule |
| ST-SC-2 | stage2 `log_event` over arg path `loan.id` | `Bind`/fact `arg` == `loan.id` (guard `Pending.args` side not tested) | arg path rule |
