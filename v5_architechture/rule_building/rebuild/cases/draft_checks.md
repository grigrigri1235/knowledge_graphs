# Cases: draft_checks

Contract: `RB/contracts/draft_checks.md` (also read: draft, ontology, formula, helpers, splitter contracts for the real inputs).
Facts: F4.62 F4.65 F4.66 F4.108 F4.130-F4.139 F4.142-F4.146 F4.148-F4.150 F4.152 F4.155 F7.8 F7.9 F7.15 F7.16 F7.19 F7.21-F7.26 F7.31 F7.32 F7.51 F7.52 F7.65 F6.65 F0.4 F0.5 F2.25 (+ G4.6 G4.7 G7.6 G7.8 G7.10 U10 A2-X*, S*).
Public names used: `check_and_fix`, `Outcome`, `PartRef`, `StubRecord`, `DropRecord`, `ClearedSkip`, `CheckWarning`, `DraftCheckError`, `field_check`, `item_record_type`, `FieldResult`, `Unchecked`; real: `ontology.from_dict`, `draft.Rule`, `splitter.Chunk/Sentence`.

Shorthand: `CF(raw)` = `check_and_fix(raw, O_AIR, RULES0, C2)`. `D0[x=v]` = deep copy of D0 with that path set. "stub(p)" = exactly one `StubRecord` with `part == PartRef(kind, name)` and `reason.startswith(code + ": ")`. "drop(p)" = a `DropRecord` with that part and exact `reason`. "clean" = no stubs, dropped, cleared_skips, lost None, `applied` not None.
Chunk C2 owns sentences S3..S6. Rounds counting (reviewer ruling, B4/B5: `rounds` counts every round run, the last quiet one included): a clean draft gives `rounds == 1`; one fix-up wave then a quiet round gives `rounds == 2`.
`RecType` results are compared as `tuple(result) == (type_name, path)`. A case input "X[k=v]" on a named part (Q0, H0, ST0, CI) means that part with that key changed. Unless a row says otherwise the D0 rule r1 and code item `fare_positive_now` stay.

## Fixtures

**O_AIR** (build with `ontology.from_dict`; must give `ontology.validate(..., content_check=formula.content_problems) == []`):
```json
{"schema_version":1,"domain":"air","about":null,
 "types":[
  {"name":"flight","id_field":"flight_id","fields":[{"path":"flight_id","value_type":"string"},{"path":"status","value_type":"string"},{"path":"dates[].status","value_type":"string"},{"path":"dates[].seats","value_type":"integer"}],"foreign_keys":{}},
  {"name":"booking","id_field":"booking_id","fields":[{"path":"booking_id","value_type":"string"},{"path":"fare","value_type":"number"},{"path":"status","value_type":"string"},{"path":"flight_id","value_type":"string"},{"path":"passengers[].first_name","value_type":"string"},{"path":"passengers[].age","value_type":"integer"},{"path":"meta","value_type":"object"}],"foreign_keys":{"flight_id":"flight"}}],
 "subtypes":[],
 "tools":[
  {"name":"respond","writes":false,"kind":"respond","args":[{"path":"text","value_type":"string","owner":false}]},
  {"name":"lookup_booking","writes":false,"kind":"read","args":[{"path":"booking_id","value_type":"string","refers_to":"booking","owner":false}]},
  {"name":"cancel_booking","writes":true,"kind":"write","effect":"update","target_type":"booking","target_arg":"booking_id","target_source":"tagged","args":[{"path":"booking_id","value_type":"string","refers_to":"booking","owner":true},{"path":"reason","value_type":"string","owner":false}]},
  {"name":"book_flight","writes":true,"kind":"write","effect":"create","target_type":"booking","target_arg":null,"target_source":null,"args":[{"path":"flight_id","value_type":"string","refers_to":"flight","owner":false},{"path":"lines[].qty","value_type":"integer","owner":false},{"path":"travelDate","value_type":"string","owner":false}]}],
 "items":[
  {"name":"booking__fare","kind":"db_field","provenance":"layer0","sentences":[],"derived_from":[],"type":"booking","path":"fare"},
  {"name":"booking__status","kind":"db_field","provenance":"layer0","sentences":[],"derived_from":[],"type":"booking","path":"status"},
  {"name":"flight__status","kind":"db_field","provenance":"layer0","sentences":[],"derived_from":[],"type":"flight","path":"status"},
  {"name":"cancel_booking__booking_id","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"cancel_booking","path":"booking_id"},
  {"name":"cancel_booking__reason","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"cancel_booking","path":"reason"},
  {"name":"cancel_booking__target","kind":"target_id","provenance":"layer0","sentences":[],"derived_from":[],"tool":"cancel_booking"},
  {"name":"cancel_booking__ok_call","kind":"log_event","provenance":"layer0","sentences":[],"derived_from":[],"tool":"cancel_booking","arg":null,"ok":null},
  {"name":"book_flight__flight_id","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"book_flight","path":"flight_id"},
  {"name":"book_flight__lines__qty","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"book_flight","path":"lines[].qty"},
  {"name":"book_flight__travel_date","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"book_flight","path":"travelDate"},
  {"name":"fare_positive","kind":"code","provenance":"added","sentences":["S1"],"derived_from":[],"expr":"db('booking', 'B1')['fare'] > 0","value_type":"boolean","broken":false,"broken_reason":null},
  {"name":"agent_confirmed","kind":"non_code","provenance":"added","sentences":["S1"],"derived_from":[],"question":"Did the agent confirm the cancellation?","second":"Confirmed?","quote_from":"agent","key_args":["cancel_booking__booking_id"],"skip":null,"skip_value":null,"on_unclear":"block","broken":false,"broken_reason":null},
  {"name":"flight_confirmed","kind":"non_code","provenance":"added","sentences":["S2"],"derived_from":[],"question":"Did the agent confirm the flight?","second":"Flight ok?","quote_from":"agent","key_args":["book_flight__flight_id"],"skip":null,"skip_value":null,"on_unclear":"block","broken":false,"broken_reason":null},
  {"name":"days_between","kind":"helper","provenance":"added","sentences":["S2"],"derived_from":[],"params":["a","b"],"docstring":"Days from a to b.","python":"def days_between(a, b):\n    return b - a"}]}
```
**O_STUB** = O_AIR plus one item `old_stub`: `{"name":"old_stub","kind":"code","provenance":"added","sentences":["S1"],"derived_from":[],"expr":"db('booking','B1')['fare_x'] > 0","value_type":"boolean","broken":true,"broken_reason":"field not in type: booking has no field fare_x"}`.

**RULES0** = `[Rule(id="C1.r1", chunk="C1", action="cancel_booking", condition="agent_confirmed", sentences=["S1"], description=None, exception_of=None, exception_subtype=None)]`.
**RULES_TAKEN** = RULES0 + `Rule(id="C2.r1", chunk="C2", action="cancel_booking", condition="agent_confirmed", sentences=["S3"], description=None, exception_of=None, exception_subtype=None)`.

**C2** = `Chunk(index=1, title="Cancellation", sentences=(Sentence("S3","A booking may be cancelled if the fare is positive."), Sentence("S4","Ask if the customer wants a refund."), Sentence("S5","Elite bookings have no limit."), Sentence("S6","Flights are priced by date.")))`.

**D0** (clean raw draft; carries `"chunk_id":"C2"` as set by the runner, stage1 B6 + draft_checks B2; `CF(D0)` is clean, `applied.rules[-1].id == "C2.r1"`):
```json
{"chunk_id":"C2","no_rule_reason":null,
 "rules":[{"id":"r1","action":"cancel_booking","condition":"fare_positive_now","sentences":["S3"],"description":null,"exception_of":null,"exception_subtype":null}],
 "code_items":[{"name":"fare_positive_now","expr":"db('booking', args['booking_id'])['fare'] > 0","value_type":"boolean","derived_from":[],"sentences":["S3"],"about":null}],
 "question_items":[],"subtypes":[],"helper_items":[]}
```
**Q0** (good question item): `{"name":"customer_wants_refund","speaker":"user","ask":"Does the customer want a refund?","definitions":[],"yes_forms":["yes"],"no":["no"],"default":"Treat as no.","key_args":[],"skip":null,"skip_value":null,"on_unclear":"block","second":"Refund wanted?","sentences":["S4"],"about":null}`.
**H0** (good helper): `{"name":"double_it","params":["x"],"docstring":"Twice x.","python":"def double_it(x):\n    return x * 2","sentences":["S3"],"about":null}`.
**ST0** (good subtype): `{"name":"elite_booking","parent":"booking","test_expr":null,"test_item":"agent_confirmed","sentences":["S5"],"about":null}`.
**R(id, cond)** = rule `{"id":id,"action":"cancel_booking","condition":cond,"sentences":["S3"],"description":null,"exception_of":null,"exception_subtype":null}`. **CI(name, expr, vt)** = code item with `derived_from: []`, `sentences ["S3"]`, `about null`.
**O_AIR field paths** for `field_check` cases: `flight`: `flight_id status dates[].status dates[].seats`; `booking`: `booking_id fare status flight_id passengers[].first_name passengers[].age meta`. `meta` is a free-form object (no child paths).

## Cases

### A. Whole-draft behavior (B1-B7)

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| DC-1 | B1 | deep copies of `raw`, `O_AIR.to_dict()`, `RULES0` taken; `CF(D0[code_items[0].expr="str(1)==1"])` (a stub-making draft); compare afterwards | `raw` equals its copy; `o.to_dict()` equals its copy; `rules` equals its copy (same ids, same objects' dicts) | F4.130 |
| DC-2 | REMOVED: not a real input (stage1 B4 rejects a non-object before `check_and_fix`; `raw: dict` in the signature) | | | |
| DC-3 | B2 | `CF(D0 + {"extra":1})` (unknown top key) | `lost` non-empty; `applied None` | F7.27, G4.7 |
| DC-4 | B2 | `CF(D0[rules="r1"])` (parts not a list) | `lost` non-empty; `applied None` | F4.54, U10 |
| DC-5 | B2 | `CF(D0[rules=[], code_items=[]])` and `no_rule_reason` null | `lost` non-empty; `applied None` | F7.27, U10 |
| DC-6 | B2 | same as DC-5 but `no_rule_reason=""` | `lost` non-empty | F7.27, U10 |
| DC-7 | B2 | `CF(D0[code_items=["x"]])` (element not an object) | `lost` non-empty; `applied None` | F7.27, U10 |
| DC-8 | B2 | `CF({"chunk_id":"C2","no_rule_reason":"Nothing here is a rule.","rules":[],"code_items":[],"question_items":[],"subtypes":[],"helper_items":[]})` | `lost is None`; `applied` not None; `[r.id for r in applied.rules] == ["C1.r1"]`; clean | F7.29 |
| DC-9 | B2, B3 | `CF(D0[rules=[R("r1","TRUE")] with action "fly_plane"])` (only rule is broken, `no_rule_reason` null) | drop(rule r1, "broken rule"); `lost is None`; `applied` not None; `applied.rules` has ids `["C1.r1"]` only | A2-X15 |
| DC-10 | B2 | `CF(D0[code_items[0].broken=true, code_items[0].broken_reason="x: y"])` | model-set runner keys are stripped: clean; `outcome.draft["code_items"][0]` has no `broken` True | F4.53, F4.55 |
| DC-11 | B2, B29 | `CF(D0[question_items=[Q0[second=""]]])` | stub(question customer_wants_refund, `draft field rule`); `lost is None`; the code item and rule are kept | U10, F7.2 |
| DC-12 | B2 | `CF(D0[question_items=[Q0 without key "second"]])` | same as DC-11 | U10 |
| DC-13 | B3 | `CF(D0[code_items += CI("c_a","str(1) == 1","boolean"), CI("c_b","db('booking','B1')['fare_x'] > 3","boolean")], rule r1 condition "c_a AND c_b")` | both stubbed: stub(code c_a, `expression refused`), stub(code c_b, `field not in type`); `rounds == 2`; both faults found in round 1 (so not `rounds == 3`); rule kept; `rules_reaching_stub == ["C2.r1"]` | F4.130, A2-X16 |
| DC-14 | B4 | `CF(D0)` | `rounds == 1`; clean; `rules_reaching_stub == []`; `unchecked_reads == 0` | F4.130, F4.146 |
| DC-15 | B6 | `CF(D0)` | `applied.rules[-1].id == "C2.r1"` and `.chunk == "C2"`; `applied.o.item("fare_positive_now")` is not None; `applied.o` still has `fare_positive` | F4.130 |
| DC-16 | B6 | `CF(D0[code_items[0].expr="str(1)==1"])` | stub item is in `applied.o` with `broken True`; `applied.o.item(name).broken_reason` starts `expression refused: ` | F4.66, F7.9 |
| DC-17 | B7 | `CF(D0[rule r1 condition "fare_positive AND agent_confirmed", code_items=[]])` (reuse of earlier O items) | clean; `applied.rules[-1].condition == "fare_positive AND agent_confirmed"` | F4.62 |
| DC-18 | B7 | `CF(D0[rule r1 condition "flight_confirmed", code_items=[]])` (question item with `key_args` of `book_flight`, rule on `cancel_booking`) | drop(rule r1, `item of another action`); item `flight_confirmed` still in `applied.o`; `stubs == []` | F4.62, F4.145 |
| DC-19 | B2 | `CF(D0 with key "chunk_id" removed)` | `lost` is a non-empty str; `applied is None`; `stubs == dropped == cleared_skips == []` (B2 text: "has a missing `chunk_id`"; see Questions) | F7.27 |
| DC-20 | B7 | `CF(D0[code_items=[CI("gap_ok","days_between(1, 2) > 0","boolean")], rule r1 condition "gap_ok"])` (earlier O helper reused, no new helper) | clean; `applied.o.item("gap_ok")` not None | F4.62 |

### B. Fates (B8-B23)

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| FT-1 | B8, B11 | `CF(D0[code_items=[CI("fare_positive_now","str(1)==1","boolean")]])` | stub(code fare_positive_now, `expression refused`); rule r1 kept | F4.66, F7.9 |
| FT-2 | B8, B11 | code item expr `db('booking','B1')['fare_x'] > 3` | stub(`field not in type`); reason text mentions `fare_x` | F4.133, F7.9 |
| FT-3 | B8, B11 | `question_items=[Q0[ask="Does {passenger_name} want a refund?"]]` | stub(question, `placeholder in question`) | F7.9 |
| FT-4 | B8, B11 | `question_items=[Q0[ask="Refund wanted"]]` (no `?`) | stub(question, `draft field rule`) | F7.9 |
| FT-5 | B8, B11 | `subtypes=[ST0[test_item="no_such_item"]]` | stub(subtype elite_booking, `merge problem`) | F4.131, F7.9 |
| FT-6 | B11, B27 | code items `ca` expr `cb`, `cb` expr `ca`, both boolean, plus `cc` expr `ca` boolean, rule r1 condition `cc` | stub(code ca, `cycle`) and stub(code cb, `cycle`); `cc` not on the cycle: it is not a `cycle` stub | F4.132 |
| FT-7 | B11 | code item `c_self` expr `c_self` boolean | stub(code c_self, `cycle`) | F4.132 |
| FT-8 | B11, B14 | code item sentences `["S3","S99"]` | stub(code, `unknown sentence id`); item stays in `outcome.draft["code_items"]`; its sentences contain `"S3"` | F7.25, A2-X21 |
| FT-9 | B14, B9 | D0 with `code_items[0].sentences=["S99"]` (no in-chunk id left; rule r1 reads it) | drop(code fare_positive_now, `stub still broken in structure`); `stubs == []` (stubbed then dropped leaves `stubs`); drop(rule r1, `broken rule`) (name gone, B19) | F7.25, A2-X19, F2.25 |
| FT-10 | B12 | `code_items += CI("Bad-Name","1 == 1","boolean")` | drop(code Bad-Name, `no usable name`); `stubs == []`; rule r1 kept; no `part_stubbed` warning | F7.24 |
| FT-11 | B12 | code item named `args` (reserved) | drop(code args, `no usable name`); `stubs == []` | F7.24 |
| FT-12 | B12 | code item named `cancel_booking` (a tool name) | drop(code, `no usable name`); `stubs == []` | F7.24 |
| FT-13 | B12 | rule `id "r.1"` | drop(rule "r.1", `broken rule`) | F7.24 |
| FT-14 | B12 | `CF` with rules=RULES_TAKEN, draft rule `r1` (global `C2.r1` already taken) | drop(rule r1, `broken rule`, global_id `"C2.r1"`) | F7.24 |
| FT-15 | B12 | `rules=[R("r1","fare_positive_now"), R("r1","fare_positive_now")]` | at least one `DropRecord` with `part == PartRef("rule","r1")`, reason `broken rule`; `lost is None`; `applied` not None; at most one rule with id `C2.r1` in `applied.rules`. Which copy goes is not fixed by the contract | F7.24 |
| FT-16 | B12, B14 | `code_items += CI("fare_positive","1 == 1","boolean")` (name already in O), rule `r1` condition `fare_positive` | clean (no stub, no drop); `outcome.warnings` has kind `name_in_o` part `fare_positive`; `applied.o.item("fare_positive").expr == "db('booking', 'B1')['fare'] > 0"` (O's copy stays) | F7.6, A2-X20 |
| FT-17 | B12 | `code_items = [CI("same_n","1 == 1","boolean")]` and `question_items=[Q0[name="same_n"]]` | clean; warning kind `name_duplicate` part `same_n`; the code item (first copy) is kept in `outcome.draft`, the question item removed | F7.7 |
| FT-18 | B13 | code item expr `db('booking','B1')['fare_x'] > 3 and str(1) == 1` (two content faults) | one `StubRecord` only (not stubbed twice); item not dropped; `rounds == 2`; rule r1 kept | F7.26, C7.2 |
| FT-19 | B14 | code item `derived_from=["fare_positive"]`, expr `fare_positive and str(1) == 1` | stub; `outcome.draft["code_items"][i]["derived_from"] == []`; `applied.o.item(name).derived_from == []` | F7.31 |
| FT-20 | B14 | `subtypes=[ST0[parent="no_such_type"]]` | drop(subtype elite_booking, `stub still broken in structure`); `stubs == []` | F7.25, F7.31 |
| FT-21 | B15 | code item stub by `expression refused`, rule r1 reads it | the stub stays through all rounds (in `applied.o`, `broken True`); rule r1 not in `dropped`; `rules_reaching_stub == ["C2.r1"]` | F7.31 |
| FT-22 | B16 | `helper_items=[H0[docstring=""]]` | drop(helper double_it, `broken helper`); `stubs == []` | F7.21, F7.22 |
| FT-23 | B16 | `helper_items=[H0[python="import os\ndef double_it(x):\n    return x"]]` | drop(helper, `broken helper`); `stubs == []` | F7.21 |
| FT-24 | B16 | `helper_items=[H0[params=["x","y"]]]` (def has one param) | drop(helper, `broken helper`) | F7.21 |
| FT-25 | B16 | `helper_items=[H0[name="Bad Name"]]` | drop(helper, `no usable name`) | F7.21 |
| FT-26 | B16 | `helper_items=[H0]`, code item `c2` expr `double_it(2) == 4` boolean, rule condition `c2` | clean; `applied.o.item("double_it")` exists; `outcome.draft["helper_items"]` has `double_it` | F4.62 |
| FT-27 | B17 | `helper_items=[H0[docstring=""]]`, `code_items=[CI("c2","double_it(2) == 4","boolean")]`, rule r1 condition `c2` | helper dropped; code `c2` stub with reason starting `expression refused`; rule r1 kept; `rules_reaching_stub == ["C2.r1"]`; no rule `DropRecord`; `rounds == 3` | F7.21, F7.32 |
| FT-28 | B18 | rule action `fly_plane` | drop(rule r1, `broken rule`), `action == "fly_plane"`, `global_id == "C2.r1"`, `sentences == ["S3"]`, `problems` non-empty list of str | F7.19, F0.4 |
| FT-29 | B18 | rule condition `fare_positive_now IMPLIES agent_confirmed` | drop(rule r1, `broken rule`) | F7.19 |
| FT-30 | B18 | rule condition `no_such_atom` | drop(rule r1, `broken rule`) | F0.4, F2.25, B23 |
| FT-31 | B18 | `code_items=[CI("c_str","'a'","string")]`, rule condition `c_str` | drop(rule r1, `broken rule`) (atom not boolean) | F7.19 |
| FT-32 | B18, B21 | code item stub (refused expr) is the atom of rule r1 | rule kept (a stub counts as boolean atom); `dropped == []` | F7.19, F7.15 |
| FT-33 | B19 | `subtypes=[ST0[parent="no_such_type"]]`, rules = [R("r1","TRUE"), exception rule r2 `exception_of "r1"`, `exception_subtype "elite_booking"`, condition `TRUE`] | subtype dropped (`stub still broken in structure`); r2 dropped `broken rule`; r1 kept | F7.19, F2.25 |
| FT-34 | B20 | r1 = R("r1","fare_positive_now"), r2 exception_of `r1`, `exception_subtype "elite_booking"`, action `cancel_booking`, condition `no_such_atom`, `subtypes=[ST0]` | drop(rule r2, `broken rule`); r1 stays in `applied.rules` (ids `["C1.r1","C2.r1"]`) | F7.23 |
| FT-35 | B20 | `subtypes=[ST0]`; r1 = R("r1","fare_positive_now IMPLIES x"); r2 = R("r2","TRUE") with `exception_of "r1"`, `exception_subtype "elite_booking"` | drop(rule r1, `broken rule`); drop(rule r2, `broken rule`); `[r.id for r in applied.rules] == ["C1.r1"]` | F7.23 |
| FT-36 | B21 | `code_items=[CI("c_bad","str(1) == 1","boolean")]`, rule r1 condition `c_bad` | `rules_reaching_stub == ["C2.r1"]`; `dropped == []` | F7.15 |
| FT-37 | B21 | rule r1 `fare_positive_now`, r1 not touching a stub | `rules_reaching_stub == []` | F7.15 |
| FT-38 | B21 | code `c_wrap` expr `c_bad` boolean (`derived_from` `["c_bad"]`), `c_bad` refused-expression stub, rule condition `c_wrap` | `rules_reaching_stub == ["C2.r1"]` (closure through `derived_from`) | F7.15 |
| FT-39 | B22 | `code_items=[CI("c_bad","str(1) == 1","boolean")]`, rule action `respond`, condition `c_bad` | drop(rule r1, `respond rule names a stub`); `rules_reaching_stub == []`; stub c_bad stays | F7.16 |
| FT-40 | B22 | CF with O_STUB, rule action `respond`, condition `old_stub` | drop(rule r1, `respond rule names a stub`) | F7.16 |
| FT-41 | B22 | rule action `respond`, condition `c_wrap`; `c_wrap` expr `c_bad`; `c_bad` a stub | drop(rule r1, `respond rule names a stub`) (closure through `derived_from`) | F7.16 |
| FT-42 | B22 | rule action `respond`, condition `fare_positive_now` redefined as `1 == 1` (no stub, no `args` read) (changed per D-draft_checks-1 ruling) | kept; `dropped == []` | F7.16 |
| FT-43 | B23 | code item expr `ghost_item == 1` | stub(code, `expression refused`) | F0.4, F2.25 |

### C. Check 1: O after merge and formula (B24-B29)

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| CK-1 | B24 | `code_items += CI("fare_count","1","integer"), CI("fare_more","fare_count == 1","boolean")` (one draft item names another) | no `StubRecord`; clean (the scope includes draft parts) | A2-X13 |
| CK-2 | B24 | code item expr `db('ghost','x') == 1` | stub(`expression refused`) | F4.65 |
| CK-3 | B24 | code item expr `events(tool='cancel_booking') == []` | clean (action name is in scope) | F4.65 |
| CK-4 | B26 | code item `derived_from=["wrong_name"]`, expr `fare_positive` boolean | clean; `outcome.draft` item `derived_from == ["fare_positive"]`; warning kind `derived_from_replaced` part = the item name; also in `applied.o` | F4.152, C4.1 |
| CK-5 | B26 | code item `derived_from=["fare_positive"]`, expr `fare_positive` | no `derived_from_replaced` warning | F4.152 |
| CK-6 | B27 | three items `ca`→`cb`→`cc`→`ca` (expr is the next name), `cd` expr `ca` | `ca`, `cb`, `cc` each stubbed `cycle`; `cd` not a `cycle` stub | F4.132 |
| CK-7 | B27 | `code_items += CI("cx","agent_confirmed","boolean")`; `ST0[name="s1", test_item=null, test_expr="cx"]` (chain s1 -> cx -> agent_confirmed via test expression, no cycle) (changed per D-draft_checks-2 ruling) | clean (no false `cycle`) | F4.132 |
| CK-8 | B28 | `Q0[ask="Does {flight.id} agree?"]` | stub(`placeholder in question`) | F7.9 |
| CK-9 | B28 | `Q0[second="Is {flight_ids[0]} fine?"]` (placeholder in `second`) | stub(`placeholder in question`) | F7.9 |
| CK-10 | B28 | `Q0[ask="Is the set {} empty?", definitions=["{1} is a count"]]` (not a placeholder pattern) | clean | F7.9 |
| CK-11 | B29 | `Q0[key_args=["cancel_booking__booking_id","cancel_booking__reason","cancel_booking__target"]]` (3) | stub(`bad key_args`) | F7.8, F6.65 |
| CK-12 | B29 | `key_args=["cancel_booking__reason","cancel_booking__reason"]` | stub(`bad key_args`) | F6.65 |
| CK-13 | B29 | `key_args=["booking__fare"]` (a db_field) | stub(`bad key_args`) | F6.65 |
| CK-14 | B29 | `key_args=["no_such_name"]` | stub(`bad key_args`) | F6.65 |
| CK-15 | B29 | `key_args=["cancel_booking__booking_id","book_flight__flight_id"]` (two actions) | stub(`bad key_args`) | F6.65 |
| CK-16 | B29 | `key_args=["cancel_booking__booking_id","cancel_booking__target"]` | clean | F7.8 |
| CK-17 | B29 | the stub of CK-11 | `applied.o.item(name).key_args` is the model's list (not defaulted to `[]`) | F7.8 |
| CK-18 | B24 | `subtypes=[ST0[test_item=null, test_expr="str(1) == 1"]]` | stub(subtype elite_booking, `expression refused`) | F4.65, F4.66 |

### D. Check 2: field check, through `check_and_fix` (B30-B35, B43)

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| FK-1 | B33 | code item expr `db('booking','B1')['fare'] > 0` | clean | F4.133 |
| FK-2 | B33 | subtype `ST0[test_item=null, test_expr="db('booking','B1')['fare_x'] > 0"]` | stub(subtype elite_booking, `field not in type`) | F4.137 |
| FK-3 | B33 | `subtypes=[ST0[test_item=null, test_expr="db('booking','B1')['fare'] > 0"]]` | clean | F4.137 |
| FK-4 | B31 | code item `main_booking` expr `db('booking', args['booking_id'])` (`value_type "object"`); code item `main_fare` expr `main_booking['fare_x'] > 0` boolean | stub(code main_fare, `field not in type`); `main_booking` not a stub | F4.135, A2-X23 |
| FK-5 | B31 | same but `main_fare` expr `main_booking['fare'] > 0` | clean | F4.135 |
| FK-6 | B43 | `ARGS_R("args['lines'][0].get('qty_wrong') == 1","book_flight")` | clean (no problem); `unchecked_reads == 0` | F4.142 |
| FK-7 | B34 | code item expr `double_it(db('booking','B1')) == 1`, `helper_items=[H0]` | clean; `unchecked_reads == 1` | F4.138 |
| FK-8 | B34 | one code item expr `double_it(db('booking','B1')) == double_it(db('booking','B1'))` | `unchecked_reads == 1` (distinct site text, one part, one shape) | F4.138 |
| FK-9 | B34 | two code items each with expr `double_it(db('booking','B1')) == 1` | `unchecked_reads == 2` (distinct parts) | F4.138 |
| FK-10 | B34 | the item of FK-7 also refused (`... == 1 and str(1)`) so it is a stub | `unchecked_reads == 0` (only kept parts count) | F4.138, F4.139 |
| FK-11 | B34 | `ARGS_R("args['lines'][0]['x'] == 1","book_flight")` (values read from `args`) | clean; `unchecked_reads == 0` | F4.138 |
| FK-12 | B34 | code item expr `db('booking','B1')['meta']['anything'] == 1` | clean; `unchecked_reads == 0` | F4.138 |
| FK-13 | B32 | code item expr `db('flight','F1')['dates'].get('status') == 'x'` | stub(`field not in type`) | F4.136 |
| FK-14 | B32 | code item expr `db('flight','F1')['dates']['2024-05-01']['status'] == 'x'` | clean | F4.136 |
| FK-15 | B35 | code item expr `db('ghost_type','x')['y'] == 1` | stub is `expression refused` (formula), never `field not in type` | F4.139 |
| FK-16 | B33, B40 | `question_items=[Q0[skip="db('booking','B1')['fare_x'] > 0", skip_value=false]]`, `code_items=[]`, rule r1 condition `customer_wants_refund` (positive: blocking False = skip_value) | stub(question customer_wants_refund, `bad skip`); no `StubRecord` with code `field not in type` | F4.137 |

### E. Check 3: args and items per rule (B36-B38)

`ARGS_R(expr, action)` = D0 with code item `c1` expr `expr` boolean, rule `r1` action `action`, condition `c1`.

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| AR-1 | B36 | `ARGS_R("args['booking_id'] == 'B1'","cancel_booking")` | clean | F4.143 |
| AR-2 | B36 | `ARGS_R("args['seat'] == 'B1'","cancel_booking")` | drop(rule r1, `args read not on action`); item `c1` kept; `stubs == []` | F4.143, F4.144 |
| AR-3 | B36 | `ARGS_R("args.get('seat') == 1","cancel_booking")` | drop(rule r1, `args read not on action`) | F4.143 |
| AR-4 | B36 | `ARGS_R("args['lines'][0].get('qty') == 1","book_flight")` (top segment of `lines[].qty`) | clean | F4.144 |
| AR-5 | B36 | `ARGS_R("args['travelDate'] == 'x'","book_flight")` (path) | clean | F4.144 |
| AR-6 | B36 | `ARGS_R("args['travel_date'] == 'x'","book_flight")` (safe form of the path) | clean | F4.144 |
| AR-7 | B36 | `ARGS_R("args['travel_date'] == 'x'","cancel_booking")` | drop(rule r1, `args read not on action`) | F4.144 |
| AR-8 | B36 | `ARGS_R("args['a' + 'b'] == 1","cancel_booking")` (non-constant key) | no `DropRecord` with reason `args read not on action` (formula may still stub `c1`; not asserted) | F4.143 |
| AR-9 | B36 | `c1` expr `args['seat'] == 1 and str(1) == 1` (refused so it is a stub), rule `cancel_booking` reads it | rule r1 kept (read in a stub does not count); `rules_reaching_stub == ["C2.r1"]`; no `DropRecord` | F4.143 |
| AR-10 | B36 | `subtypes=[ST0[name="s_seat", test_item=null, test_expr="args['seat'] == 'x'"]]`; r1 = R("r1","fare_positive_now"); r2 = R("r2","TRUE") with `exception_of "r1"`, `exception_subtype "s_seat"` | drop(rule r2, `args read not on action`) (read reached through the exception subtype test); r1 not in `dropped` | F4.143 |
| AR-11 | B36 | question `q_s` = `Q0[name="q_s", skip="args['seat'] == 1", skip_value=true]`, code item removed, rule r1 condition `NOT q_s` | drop(rule r1, `args read not on action`) (read in a skip) | F4.143 |
| AR-12 | B36, B20 | r1 = R("r1","fare_positive_now") on `cancel_booking`; r2 exception_of r1, `exception_subtype "elite_booking"`, `ST0`, r2 condition `c1`, `c1` expr `args['seat'] == 1` | drop(rule r2, `args read not on action`); r1 kept | F4.143, F7.23 |
| AR-13 | B37 | code item `c1` expr `book_flight__flight_id == 'F1'`, rule `cancel_booking` condition `c1` | drop(rule r1, `item of another action`); item `c1` still in `applied.o`; `stubs == []` | F4.145 |
| AR-14 | B37 | code item `c1` expr `cancel_booking__target == 'B1'`, rule on `book_flight` | drop(rule r1, `item of another action`) | F4.145 |
| AR-15 | B37 | code item `c1` expr `cancel_booking__booking_id == 'B1'`, rule on `cancel_booking` | clean | F4.145 |
| AR-16 | B37 | `Q0[name="q_k", key_args=["book_flight__flight_id"]]`, rule on `cancel_booking` condition `q_k` | drop(rule r1, `item of another action`); item `q_k` stays, not a stub | F4.145, F4.62 |
| AR-17 | B37 | `subtypes=[ST0[name="s_k", test_item="flight_confirmed"]]` (O item with `book_flight` key_args); r1 = R("r1","fare_positive_now"); r2 = R("r2","TRUE") with `exception_of "r1"`, `exception_subtype "s_k"` | drop(rule r2, `item of another action`) (through the subtype test item's key_args); r1 not in `dropped`; `flight_confirmed` unchanged in `applied.o` | F4.145 |
| AR-18 | B38 | `code_items=[CI("c1","args['seat'] == 1","boolean"), CI("c_bad","str(1) == 1","boolean")]`, rule r1 on `cancel_booking` condition `c1 AND c_bad` | stub(code c_bad, `expression refused`); drop(rule r1, `args read not on action`); both from round 1 (phase A then phase B): `rounds == 2` | F4.146 |

### F. Check 4: skips (B39-B42)

`SK(skip, skip_value, cond)` = D0 with question `q_skip` = `Q0[name="q_skip", skip=skip, skip_value=skip_value]` and rule r1 `condition = cond`, code item removed.

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| SK-1 | B39-B40 | `SK("ghost_name > 1", false, "q_skip")` (blocking value False, equals) | stub(question q_skip, `bad skip`); `cleared_skips == []` | F4.149, F7.51 |
| SK-2 | B40 | `SK("ghost_name > 1", true, "q_skip")` (blocking False, differs) | not stubbed; `cleared_skips == [ClearedSkip("q_skip", True)]`; `outcome.draft` item `skip is None`, `skip_value is True`; warning kind `skip_cleared` part `q_skip`; rule r1 kept | F4.149, F7.52 |
| SK-3 | B41 | after SK-2, `applied.o.item("q_skip")` | `.skip is None`, `.skip_value is True` (kept value); `derived_from == []` | F7.53, S10 |
| SK-4 | B42 | `SK("ghost_name > 1", true, "NOT q_skip")` (blocking True, equals) | stub(`bad skip`) | F4.149, F4.108 |
| SK-5 | B42 | `SK("ghost_name > 1", false, "NOT q_skip")` | cleared: `ClearedSkip("q_skip", False)` | F4.149 |
| SK-6 | B42 | `SK("ghost_name > 1", false, "q_skip OR NOT q_skip")` (mixed: unknown) | stub(`bad skip`) | F4.150 |
| SK-7 | B42 | `SK("ghost_name > 1", true, "TRUE")` (item not used: unknown) | stub(`bad skip`) | F4.150 |
| SK-8 | B42 | `SK("ghost_name > 1", false, "c1")` plus `code_items=[CI("c1","q_skip","boolean")]` (q_skip used only inside an expression) | stub(question q_skip, `bad skip`) (use outside condition atoms: not known) | F4.150 |
| SK-9 | B39 | `SK("db('booking','B1')['fare_x'] > 0", false, "q_skip")` | stub(`bad skip`) (field check failure) | F4.137, F7.51 |
| SK-10 | B39 | `SK("str(1) == 1", false, "q_skip")` | stub(`bad skip`) (function outside the language) | F7.51 |
| SK-11 | B39 | `SK("1 +", false, "q_skip")` | stub(`bad skip`) | F7.51 |
| SK-12 | B39 | `SK("fare_positive", true, "q_skip")` (a good skip) | clean; `cleared_skips == []`; `applied.o.item("q_skip").skip == "fare_positive"`, `derived_from == ["fare_positive"]` | F4.148 |
| SK-13 | B41 | `SK(null, true, "q_skip")` (cleared form in the raw draft) | clean; kept as given; `cleared_skips == []` | S10 |
| SK-14 | B42 | `SK("ghost_name > 1", true, "fare_positive_now")` with D0's code item kept; `subtypes=[ST0[test_item="q_skip"]]`; r2 = R("r2","TRUE") with `exception_of "r1"`, `exception_subtype "elite_booking"` | q_skip takes the polarity of atom `elite_booking` in `(fare_positive_now) OR (elite_booking AND (TRUE))`: pos, blocking False; `true` differs: `cleared_skips == [ClearedSkip("q_skip", True)]` | F4.150 |
| SK-15 | REMOVED: same behavior as SK-7 (an earlier rule cannot name a new draft item) | | | |
| SK-16 | B40 | `question_items=[Q0[name="q_a", skip="ghost_name > 1", skip_value=true], Q0[name="q_b", skip="ghost_name > 1", skip_value=false]]`, `code_items=[]`, rule r1 condition `q_a AND q_b` | `cleared_skips == [ClearedSkip("q_a", True)]`; stub(question q_b, `bad skip`); `rounds == 2` | F4.149 |

### G. Holes that stay (B43-B45)

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| HO-1 | B44 | `ARGS_R("len(events(tool='no_such_tool')) == 0","cancel_booking")` | stub(code c1, `expression refused`) (formula B12 refuses a non-action tool name); no rule `DropRecord`; no `field not in type` stub | F4.155, F7.65 |
| HO-2 | B43, B45 | `ARGS_R("args['lines'][0].get('qty_wrong') == 1","book_flight")` | clean; `warnings == []` | F4.142, F7.65 |

### H. Output (B9, B10, B46, B47)

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| OU-1 | B46 | `CheckWarning("part_stubbed","c_bad","expression refused: x").to_dict("C2")` | `{"stage":"stage1","chunk":"C2","part":"c_bad","kind":"part_stubbed","detail":"expression refused: x"}` | G7.6 |
| OU-2 | B46 | FT-1 | `warnings` has one `CheckWarning(kind="part_stubbed", part="fare_positive_now")` whose detail starts `expression refused` | G7.6 |
| OU-3 | B46 | FT-28 | `warnings` has kind `part_dropped` with part `"C2.r1"` (global id) | G7.6 |
| OU-4 | B46 | SK-2 | `warnings` has kind `skip_cleared` part `q_skip` | G7.6, F7.52 |
| OU-5 | B46 | `Q0[speaker="customer"]` | `warnings` has kind `bad_speaker` (pre-round normalize); item speaker is `user` in `outcome.draft` | A2-X24, F7.3 |
| OU-6 | B46 | `Q0[on_unclear="maybe"]` | `warnings` has kind `bad_on_unclear`; item `on_unclear == "block"` | A2-X24, F7.4 |
| OU-7 | B47 | FT-2 | stub code item in `outcome.draft` keeps `name`, `sentences ["S3"]`, `about`, the old `expr` text; has `broken is True`, non-empty `broken_reason`, `derived_from == []` | F7.10, F7.9 |
| OU-8 | B47 | FT-10 | no code item named `Bad-Name` in `outcome.draft["code_items"]` | F7.10 |
| OU-9 | B10 | FT-22 | `DropRecord`: `global_id is None`, `action is None`, `sentences == []`, `problems == []` | A2-X25 |
| OU-10 | B9 | FT-9 | `PartRef` and `StubRecord` are frozen: assigning `.name` raises `FrozenInstanceError` | F7.8 |
| OU-11 | B47 | FT-34 | the drop of rule r2 leaves rule r1 and its text untouched in `outcome.draft["rules"]` | F7.23 |
| OU-12 | REMOVED: same as DC-14 / DC-15 | | | |
| OU-13 | B46 | FT-10 | `warnings` has kind `part_dropped` with part `"Bad-Name"` | G7.6 |
| OU-14 | B47 | FT-22 | `outcome.draft["helper_items"] == []` | F7.10 |

### I. `field_check` (direct, with `O_AIR`)

`FC(e)` = `field_check(e, O_AIR)`; "ok" = `problems == []` and `unchecked == []`.

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| FC-1 | B30 | `FC("db('booking','B1')['fare']")` | ok | F4.133 |
| FC-2 | B30 | `FC("db('booking','B1')['fare_x']")` | one problem, text contains `fare_x`; `unchecked == []` | F4.133 |
| FC-3 | B30 | `FC("db('booking','B1').get('fare_x')")` | one problem containing `fare_x` | F4.133 |
| FC-4 | B30 | `FC("db('booking','B1').get('fare')")` | ok | F4.133 |
| FC-5 | B30 | `FC("shown('booking','B1')['fare_x']")` | one problem | F4.133 |
| FC-6 | B30 | `FC("shown_all('booking')[0]['fare']")` | ok | F4.133 |
| FC-7 | B30 | `FC("db_all('booking')[0]['fare_x']")` | one problem | F4.133 |
| FC-8 | B30 | `FC("db('booking','B1')['passengers']")` (prefix of a field path) | ok | F4.133 |
| FC-9 | B30 | `FC("db('booking','B1')['passengers'][0]['first_name']")` | ok | F4.133 |
| FC-10 | B30 | `FC("db('booking','B1')['passengers'][0]['nme']")` | one problem containing `nme` | F4.133 |
| FC-11 | B30, B34 | `FC("db('booking','B1')['fare']['x']")` (key on a leaf) | does not raise; `unchecked == []`; `len(problems) <= 1` (leaf vs free-form node not fixed by B34(d)) | F4.139 |
| FC-12 | B30 | `FC("db('flight','F1')['fare']")` (field of the other type) | one problem | F4.133 |
| FC-13 | B30 | two bad reads in one expr: `db('booking','B1')['a_x'] == db('flight','F1')['b_y']` | two problems (one per bad read), one text mentions `a_x`, one `b_y` | F4.133 |
| FC-14 | B31 | `FC("[r['fare'] for r in db_all('booking')]")` | ok | F4.134 |
| FC-15 | B31 | `FC("[r['fare_x'] for r in db_all('booking')]")` | one problem | F4.134 |
| FC-16 | B31 | `FC("any(r['status'] == 'x' for r in db_all('flight'))")` | ok | F4.134 |
| FC-17 | B31 | `FC("[p['nme'] for p in db('booking','B1')['passengers']]")` | one problem containing `nme` (loop over a typed record list) | F4.134 |
| FC-18 | B31 | `FC("[db('booking','B1')['fare_x']]")` (row inside a list display) | one problem | F4.135 |
| FC-19 | B31 | `FC("my_b['fare_x'] > 0", item_types={"my_b":("booking","")})` | one problem | F4.135 |
| FC-20 | B31 | `FC("my_b['fare'] > 0", item_types={"my_b":("booking","")})` | ok | F4.135 |
| FC-21 | B31 | `FC("my_p['nme']", item_types={"my_p":("booking","passengers[]")})` | one problem containing `nme` | F4.135 |
| FC-22 | B32 | `FC("db('flight','F1')['dates']['2024-05-01']['status']")` | ok | F4.136 |
| FC-23 | B32 | `FC("db('flight','F1')['dates'].get('2024-05-01')")` | ok | F4.136 |
| FC-24 | B32 | `FC("db('flight','F1')['dates'].get('status')")` | one problem containing `status` | F4.136 |
| FC-25 | B32 | `FC("db('flight','F1')['dates']['2024-05-01']['stat']")` | one problem containing `stat` | F4.136 |
| FC-26 | B32 | `FC("db('flight','F1')['dates']['2024-05-01']['seats']")` | ok | F4.136 |
| FC-27 | B34 | `FC("days_between(db('booking','B1'), 1)")` | `problems == []`; `unchecked` has one entry with `shape == "helper_arg"` and `site` a non-empty substring of the expression | F4.138 |
| FC-28 | B34 | `FC("[r['x'] for r in days_between(1, 2)]")` | `problems == []`; one `Unchecked` with `shape == "unknown_loop"` | F4.138 |
| FC-29 | B34 | `FC("args['lines'][0]['qty_wrong']")` | ok (values from `args` are not logged) | F4.138, F4.142 |
| FC-30 | B34 | `FC("db('booking','B1')['meta']['anything']")` | ok (free-form field) | F4.138 |
| FC-31 | B35 | `FC("db('ghost','x')['y']")` | `problems == []` | F4.139 |
| FC-32 | B35 | `FC("db('booking','B1')['fare'] + 1")` | ok | F4.139 |
| FC-33 | B30 | `FC("1 + 1")` (no db read) | ok | F4.139 |
| FC-34 | B30 | `FC("not valid python (")` | returns a `FieldResult` and does not raise | F4.139 |
| FC-35 | B30 | unicode key: `FC("db('booking','B1')['prix_é']")` | one problem containing `prix_é` | F4.133 |
| FC-36 | B30 | `FC("")` | does not raise; `problems == []` | F4.139 |

### J. `item_record_type`

`IR(e)` = `item_record_type(e, O_AIR)`.

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| IR-1 | B31 | `IR("db('booking','B1')")` | `("booking","")` | F4.135 |
| IR-2 | B31 | `IR("shown('flight','F1')")` | `("flight","")` | F4.135 |
| IR-3 | B31 | `IR("db_all('booking')[0]")` | `("booking","")` | F4.135 |
| IR-4 | B31 | `IR("db('booking','B1')['passengers'][0]")` | `("booking","passengers[]")` (path spelling of one list element, see Questions) | F4.135 |
| IR-5 | B32 | `IR("db('flight','F1')['dates']['2024-05-01']")` | `("flight","dates[]")` | F4.136 |
| IR-6 | B31 | `IR("db('booking','B1')['fare']")` (a scalar) | `None` | F4.135 |
| IR-7 | B31 | `IR("1 + 1")` | `None` | F4.135 |
| IR-8 | B31 | `IR("my_b", item_types={"my_b":("booking","")})` | `("booking","")` | F4.135 |
| IR-9 | B31 | `IR("db_all('booking')")` (a list, not one record) | `None` | F4.135 |
| IR-10 | B31 | `IR("not valid python (")` | `None`, no raise | F4.135 |

## Not yet covered
- B5 cap and `DraftCheckError` (round cap hit; fixed draft failing `apply_draft`): a correct implementation cannot reach them from real input. A builder-side fake would be needed. Left to the lead.
- B15 "never silently removed by a later prune" beyond FT-21 (no multi-prune seam is named).
- B42 blocking value from earlier rules that name this draft's items (impossible by construction).
- Rule 9 binding through `target_id` of a rule's own action beyond AR-14/15.

## Trace

F4.62 -> DC-17, DC-18, DC-20, AR-16, FT-26
F4.65 -> CK-2, CK-3, CK-18
F4.66 -> FT-1, DC-16, CK-18
F4.108 -> SK-4
F4.130 -> DC-1, DC-13, DC-14, DC-15
F4.131 -> FT-5
F4.132 -> FT-6, FT-7, CK-6, CK-7
F4.133 -> FK-1, FT-2, FC-1..FC-13, FC-35
F4.134 -> FC-14..FC-17
F4.135 -> FK-4, FK-5, FC-18..FC-21, IR-1..IR-10
F4.136 -> FK-13, FK-14, FC-22..FC-26, IR-5
F4.137 -> FK-2, FK-3, FK-16, SK-9
F4.138 -> FK-7..FK-12, FC-27..FC-30
F4.139 -> FK-10, FK-15, FC-11, FC-31..FC-34, FC-36
F4.142 -> FK-6, HO-2, FC-29
F4.143 -> AR-1..AR-3, AR-8..AR-12
F4.144 -> AR-2, AR-4..AR-7
F4.145 -> DC-18, AR-13..AR-17
F4.146 -> DC-13, DC-14, AR-18
F4.148 -> SK-12
F4.149 -> SK-1, SK-2, SK-4, SK-5, SK-16
F4.150 -> SK-6, SK-7, SK-8, SK-14
F4.152 -> CK-4, CK-5
F4.155 -> HO-1
F7.8 -> CK-11, CK-16, CK-17, OU-10
F7.9 -> FT-1..FT-5, CK-8, CK-9, CK-10, DC-16, OU-7
F7.15 -> FT-32, FT-36, FT-37, FT-38
F7.16 -> FT-39..FT-42
F7.19 -> FT-28, FT-29, FT-31, FT-32, FT-33
F7.21 -> FT-22..FT-25, FT-27
F7.22 -> FT-22
F7.23 -> FT-34, FT-35, AR-12, OU-11
F7.24 -> FT-10..FT-15
F7.25 -> FT-8, FT-9, FT-20
F7.26 -> FT-18
F7.31 -> FT-19, FT-20, FT-21
F7.32 -> FT-27
F7.51 -> SK-1, SK-9, SK-10, SK-11
F7.52 -> SK-2, OU-4
F7.65 -> HO-1, HO-2
F6.65 -> CK-11..CK-15
F0.4 -> FT-28, FT-30, FT-43
F0.5 -> FT-1..FT-5 (a part that fails a check becomes a stub)
F2.25 -> FT-9, FT-30, FT-33, FT-43

## Questions
Q1: B2 says a raw draft with a missing `chunk_id` is lost. Draft B4 and stage1 B6 say the runner sets it. Reviewer ruling: the raw that reaches `check_and_fix` carries `chunk_id` (stage1 writes it), so fixtures carry `"chunk_id":"C2"` and DC-19 expects lost. If the main session reads B2 the other way (chunk id taken from `chunk` only), DC-19 flips to clean. Run shape: if stage1 does not write the key, every chunk is lost. Stage1 cases must check that stage1 writes it. (blocks: DC-19)
Q2: B12 duplicate rule id: one copy or both dropped? Both copies share one `PartRef`, so FT-15 asserts only "at least one drop, at most one `C2.r1` kept". Does not change block/allow of the guard beyond one rule. (blocks: none)
Q3: B34(d) "a node with no child field paths" also fits a leaf like `fare`. So `fare['x']` may be unchecked or a problem. FC-11 allows both. (blocks: none)
Q4: Is a subtype name a valid condition atom or expression name? Not settled by formula B3 or ontology. Cases avoid it: subtypes are reached only through `exception_subtype` or `test_item` (AR-10, AR-17, CK-7). (blocks: none)

## Review (Opus)
Counts: fixed 21 (20 rows + D0), added 5, removed 3. 188 rows -> 190 live rows.
- Rulings: rounds counts every round run incl. the quiet one (B4, B5 `3×parts+1`): kept. AR-6 safe form = `ontology.safe_name(path)` (item_name B26 puts each path part through it): kept. `passengers[]` spelling follows B32 "value then has path `p[]`": kept. HO-1 settled by formula B12: a non-action `events` tool is a stub.
- D0, DC-8: add `"chunk_id":"C2"` (B2 + stage1 B6). DC-19 added: missing `chunk_id` -> lost.
- DC-2 REMOVED: non-object raw is not a real input (stage1 B4 filters it).
- DC-20 added: B7 reuse of an earlier O helper.
- FT-9: made exact (which item, which sentences). FT-15: exact input and safe assertion. FT-35: exact r2.
- CK-1: exact second item. CK-7: no subtype name in an expression. CK-18 added: refused subtype `test_expr` (B24).
- FK-3: `test_item` null (draft B32 needs exactly one). FK-6, FK-11: wrong before (rule on `cancel_booking` reading `args['lines']` would be dropped by B36); now on `book_flight`. FK-16: exact expected.
- AR-8: assert only "no args drop" (formula may refuse the key form). AR-10, AR-17: reach the subtype via `exception_subtype`, not as an atom. AR-18: exact draft.
- SK-8, SK-14, SK-16: exact inputs; SK-14 keeps D0's code item. SK-15 REMOVED (dup of SK-7).
- HO-1: firm expectation `expression refused`. FC-11: exact, both readings allowed.
- OU-8 split into OU-8 / OU-14. OU-13 added: `part_dropped` for an item. OU-12 REMOVED (dup).
- Not yet covered stays: B5 cap and B6 `DraftCheckError` have no seam in the contract (no fake injection point); leave to the code reviewer.
- Writer slices: W1 = Fixtures + A + B (DC-1..DC-20, FT-1..FT-43, ~62). W2 = C + D + E + F + G (CK-1..CK-18, FK-1..FK-16, AR-1..AR-18, SK-1..SK-16, HO-1..HO-2, ~69). W3 = H + I + J (OU-1..OU-14, FC-1..FC-36, IR-1..IR-10, ~58). W3 needs only O_AIR for I/J; OU rows reuse W1 inputs, so W3 copies those fixtures into its own helper.
