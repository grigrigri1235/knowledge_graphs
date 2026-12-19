# Cases: stage0

Contract: `RB/contracts/stage0.md` (uses `envload.DomainInputs`, `tagger.Tag`/`TagResult`, `ontology.O`, `ontology.names`). Format: `specs/O_format.md`.
Facts covered: the `covers:` line of the contract (see Trace). Public names used: `build_o`, `FALLBACK_EVENTS`, `Stage0Error` (`.problems`); O read through `o.tools`, `o.items`, `o.types`, `o.tool(name)`, `o.item(name)`, `o.type(name)`, `o.to_dict()`, `ontology.save/validate`.

## Fixtures

Helpers (test writers copy these; no other helper is assumed):

```python
def sch(name, props, required=None, desc="d"):
    p = {"type": "object", "properties": props}
    if required is not None: p["required"] = required
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": p}}
def inp(tables, schemas, domain="dom"):
    return DomainInputs(domain=domain, policy_text="", has_package=True, tables=tables, tool_schemas=schemas)
def tr(**tags):   # tags: real name -> Tag(...) ; source "table"
    return TagResult(source="table", tags=tags, log=["stage0: tags_source: -: table"])
def none_tags():
    return TagResult(source="none", tags={}, log=["stage0: tags_source: -: none (no tag table, no tagger): every tool is a write with unknown effect"])
S = lambda: {"type": "string"}      # scalar schema shorthands
```

### AIR (stand-in for the airline domain; used by ST0-1..ST0-40)

```python
AIR_TABLES = {   # key order = flights, reservations, users
 "flights": {"HAT001": {"flight_number": "HAT001", "origin": "SFO",
     "dates": {"2024-05-01": {"status": "available", "price": 100}, "2024-05-02": {"status": "sold", "price": 120}}}},
 "reservations": {
  "R1": {"reservation_id": "R1", "user_id": "u1", "cabin": "economy",
         "passengers": [{"first_name": "Ann", "last_name": "Lee"}],
         "payment_history": [{"payment_id": "pm_1", "amount": 100}],
         "flights": [{"flight_number": "HAT001"}], "total_baggages": 1},
  "R2": {"reservation_id": "R2", "user_id": "u1", "cabin": "business", "passengers": [],
         "payment_history": [{"payment_id": "pm_2", "amount": 50.5}],
         "flights": [{"flight_number": "HAT001"}], "total_baggages": 0}},
 "users": {
  "u1": {"user_id": "u1", "membership": "gold",
         "payment_methods": {"pm_1": {"id": "pm_1", "source": "credit_card", "amount": 50},
                             "pm_2": {"id": "pm_2", "source": "gift_card", "amount": 12.5}},
         "reservations": ["R1", "R2"]},
  "u2": {"user_id": "u2", "membership": "regular", "payment_methods": {}, "reservations": []}}}
AIR_SCHEMAS = [
 sch("getUserDetails", {"user_id": S()}, ["user_id"], "Get user"),
 sch("updateReservationBaggages", {"reservation_id": S(), "total_baggages": {"type": "integer"},
     "nonfree_baggages": {"type": "integer"}, "payment_id": S()},
     ["reservation_id", "total_baggages", "nonfree_baggages", "payment_id"], "Update baggage"),
 sch("bookReservation", {"user_id": S(), "cabin": {"type": "string", "enum": ["economy", "business"]},
     "flights": {"type": "array", "items": {"type": "object", "properties": {"flight_number": S(), "date": S()}}}},
     ["user_id", "cabin", "flights"], "Book"),
 sch("sendCertificate", {"user_id": S(), "amount": {"type": "number"}}, ["user_id", "amount"], ""),
 sch("cancelReservation", {"reservation_id": S(), "reason": {"type": "string", "enum": ["no_longer_needed", "change_of_plan"]}},
     ["reservation_id", "reason"], "Cancel")]
AIR_TAGS = tr(getUserDetails=Tag("read", None, None, "r"),
              updateReservationBaggages=Tag("update", "reservation_id", "reservation", "r"),
              bookReservation=Tag("create", None, "reservation", "r"),
              cancelReservation=Tag("update", "reservation_id", "reservation", "r"))   # sendCertificate: no entry
```

Expected AIR result (`o, log = build_o(inp(AIR_TABLES, AIR_SCHEMAS, "airline"), AIR_TAGS)`):

- Types, in order, `[t.name for t in o.types] == ["flight","reservation","user","payment_method"]`. Originals: `flights`, `reservations`, `users`, `payment_methods` (all four differ from the name, so all are set). `id_field`: `flight_number`, `reservation_id`, `user_id`, `id`.
- `flight.fields` (path, value_type): `flight_number` string, `origin` string, `dates` object, `dates[].status` string, `dates[].price` integer. `foreign_keys == {}`.
- `reservation.fields`: `reservation_id` string, `user_id` string, `cabin` string, `passengers` list, `passengers[].first_name` string, `passengers[].last_name` string, `payment_history` list, `payment_history[].payment_id` string, `payment_history[].amount` number, `flights` list, `flights[].flight_number` string, `total_baggages` integer. `foreign_keys == {"user_id":"user","payment_history[].payment_id":"payment_method","flights[].flight_number":"flight"}`.
- `user.fields`: `user_id` string, `membership` string, `payment_methods` object (no children), `reservations` list, `reservations[]` string. `foreign_keys == {"reservations[]":"reservation"}`.
- `payment_method`: `nested_in == {"type":"user","path":"payment_methods"}`; fields `id` string, `source` string, `amount` number; `foreign_keys == {}`.
- Tools, in order (name / original): `get_user_details`/`getUserDetails`, `update_reservation_baggages`/`updateReservationBaggages`, `book_reservation`/`bookReservation`, `send_certificate`/`sendCertificate`, `cancel_reservation`/`cancelReservation`, `respond` (original None).
- Items (48), in this order: block (a) log events and target ids per tool, block (b) call args, block (c) db fields, exactly as the three lists below.

```python
AIR_LOG_ITEMS = [   # block (a): tool order, per tool [target_id, plain log_event, per-arg log_events]
 "get_user_details__ok_call", "get_user_details__user_id_ok_call",
 "update_reservation_baggages__target", "update_reservation_baggages__ok_call",
 "update_reservation_baggages__reservation_id_ok_call", "update_reservation_baggages__payment_id_ok_call",
 "book_reservation__ok_call", "book_reservation__user_id_ok_call", "book_reservation__flights__flight_number_ok_call",
 "send_certificate__ok_call", "send_certificate__user_id_ok_call",
 "cancel_reservation__target", "cancel_reservation__ok_call", "cancel_reservation__reservation_id_ok_call"]   # 14
AIR_CALL_ARGS = ["get_user_details__user_id",
 "update_reservation_baggages__reservation_id", "update_reservation_baggages__total_baggages",
 "update_reservation_baggages__nonfree_baggages", "update_reservation_baggages__payment_id",
 "book_reservation__user_id", "book_reservation__cabin", "book_reservation__flights", "book_reservation__flights__flight_number", "book_reservation__flights__date",
 "send_certificate__user_id", "send_certificate__amount",
 "cancel_reservation__reservation_id", "cancel_reservation__reason", "respond__text"]   # 15
AIR_DB_FIELDS = ["flight__flight_number", "flight__origin", "flight__dates__status", "flight__dates__price",
 "reservation__reservation_id", "reservation__user_id", "reservation__cabin", "reservation__passengers__first_name",
 "reservation__passengers__last_name", "reservation__payment_history__payment_id", "reservation__payment_history__amount",
 "reservation__flights__flight_number", "reservation__total_baggages",
 "user__user_id", "user__membership", "user__reservations",
 "payment_method__id", "payment_method__source", "payment_method__amount"]   # 19
# [i.name for i in o.items] == AIR_LOG_ITEMS + AIR_CALL_ARGS + AIR_DB_FIELDS   (14 + 15 + 19 = 48)
```

AIR log: `log == ["stage0: tags_source: -: table", "stage0: effect_unknown: sendCertificate: tag missing", "stage0: effect unknown: 1 of 4 write tools: sendCertificate"]`.

### MT (tag-check mini domain; `touchOrder` is the one tool)

```python
MT_TABLES = {"orders": {"o1": {"order_id": "o1", "user_id": "u1", "note": "x"}}, "users": {"u1": {"user_id": "u1"}}}
# types: order (id_field order_id, FK user_id -> user), user (id_field user_id)
MT_BASE = lambda: sch("touchOrder", {"order_id": S(), "note": S()}, ["order_id"])
UPD = Tag("update", "order_id", "order", "r")
def mt(schema, tag):   # -> (o, log); tag may be None = no entry
    return build_o(inp(MT_TABLES, [schema]), tr(**({} if tag is None else {"touchOrder": tag})))
def unknown(o):  # tool touchOrder is kind write, writes True, effect/target_type/target_arg/target_source all None, no item named touch_order__target
```
`touchOrder` safe name `touch_order`, original `touchOrder`. Unknown log line shape: `stage0: effect_unknown: touchOrder: <detail>`; the summary line follows it.

## Cases

Expectation shorthand: "unknown(detail)" = `unknown(o)` holds, `log[-2] == "stage0: effect_unknown: touchOrder: <detail>"`, `log[-1] == "stage0: effect unknown: 1 of 1 write tools: touchOrder"`, and `log[0]` is the tags log line.

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ST0-1 | B4 top level | AIR | `o.schema_version == 1`, `o.domain == "airline"`, `o.about is None`, `o.subtypes == []`; `set(o.to_dict()) == {"schema_version","domain","about","types","subtypes","tools","items"}`; return value is a 2-tuple, `log` is `list[str]` | F3.1 F3.2 F3.3 G3.17 |
| ST0-2 | B6/B15 type order | AIR | `[t.name for t in o.types] == ["flight","reservation","user","payment_method"]`; `o.type("payment_method").original == "payment_methods"`; `o.type("flight").original == "flights"` | F3.12 F3.13 F3.14 |
| ST0-3 | B16 field paths and value types, flight | AIR | `flight` fields exactly as in the AIR list above (map `dates` has 2 keys but they are not identifiers, so `dates[].status`, `dates[].price`) | F3.15 F3.16 G3.3 |
| ST0-4 | B16/B18 reservation fields | AIR | `reservation` fields exactly as listed, in that order; `payment_history[].amount` is `number` (100 and 50.5); `total_baggages` is `integer`; `passengers[].first_name` found though R2 has `passengers == []` | F3.15 F3.20 G3.5 |
| ST0-5 | B19 nested type kept as container only | AIR | `o.type("user")` has field `payment_methods` with value_type `object` and NO field starting `payment_methods.` or `payment_methods[]`; `payment_method.fields` = `id` string, `source` string, `amount` number (union over all entries, int+float) | F3.14 F3.15 |
| ST0-6 | B20 id_field | AIR | `id_field` of the four types is `flight_number`, `reservation_id`, `user_id`, `id`; each `id_field` is in that type's field paths | F3.17 |
| ST0-7 | B21 foreign keys | AIR | `reservation.foreign_keys == {"user_id":"user","payment_history[].payment_id":"payment_method","flights[].flight_number":"flight"}`; `user.foreign_keys == {"reservations[]":"reservation"}`; `flight.foreign_keys == {}`; `payment_method.foreign_keys == {}` (`cabin`, `origin`, `source`, `membership` are not FKs) | F3.19 F3.42 |
| ST0-8 | B22 read tool shape | AIR | tool `get_user_details`: `kind == "read"`, `writes is False`, `effect`, `target_type`, `target_arg`, `target_source` all None; `about == "Get user"`; `original == "getUserDetails"`. Saved form: after `ontology.save(o, p)` and `json.load`, the tool dicts of `get_user_details` and `respond` have none of the keys `effect`, `target_type`, `target_arg`, `target_source`; the dict of `send_certificate` has all four, each `null` (ontology B43, Files "Tool"; O_format "Read tools and respond have no effect, target_* keys") | F3.24 F2.8 F3.55 |
| ST0-9 | B22 `about` empty | AIR (`sendCertificate` has description `""`) | `o.tool("send_certificate").about is None` | F3.24 |
| ST0-10 | B22/B30 update tool shape | AIR | `update_reservation_baggages`: `kind "write"`, `writes True`, `effect "update"`, `target_type "reservation"`, `target_arg "reservation_id"`, `target_source "tagged"`; same for `cancel_reservation` | F3.56 F3.59 |
| ST0-11 | B31 create tool shape | AIR | `book_reservation`: `kind "write"`, `writes True`, `effect "create"`, `target_type "reservation"`, `target_arg None`, `target_source None` | F3.57 F3.59 |
| ST0-12 | B33 unknown effect tool (no entry) | AIR | `send_certificate`: `kind "write"`, `writes True`, `effect/target_type/target_arg/target_source` all None; its args are still present (`user_id`, `amount`); `o.unknown_effect_tools() == ["sendCertificate"]` | F3.58 F3.59 |
| ST0-13 | B23 respond tool | AIR | `o.tools[-1].name == "respond"`, kind `"respond"`, `writes False`, `original None`, `about == "Generic action, in every domain: the agent's message to the user (text)."`; args exactly one: path `text`, value_type `string`, owner False, no refers_to, no enum; exactly one tool of kind respond | F3.25 F3.27 F3.26 |
| ST0-14 | B24/B16 args of array-of-object | AIR | `book_reservation` arg paths in order: `user_id`, `cabin`, `flights`, `flights[].flight_number`, `flights[].date`; value_types string, string, list, string, string; `cabin.enum == ["economy","business"]` | F3.37 F3.38 |
| ST0-15 | B25 integer arg | AIR | `update_reservation_baggages` arg `total_baggages` has value_type `integer`, no refers_to, no enum; `send_certificate.amount` is `number` | F3.38 F3.39 |
| ST0-16 | B26/B27 refers_to by name, read and write | AIR | `get_user_details.user_id.refers_to == "user"`; `update_reservation_baggages.reservation_id.refers_to == "reservation"`; `payment_id.refers_to == "payment_method"` (FK last segment, B28); `book_reservation` `flights[].flight_number.refers_to == "flight"`; `cabin`, `flights`, `flights[].date`, `total_baggages`, `reason`, `amount` have none | F3.41 F3.42 F3.43 F3.44 |
| ST0-17 | B35 owner on accepted create | AIR | `book_reservation`: `user_id.owner is True` (reservation has non-list FK `user_id` to user); every other arg of every tool has `owner is False` (including `flights[].flight_number`, FK path has `[]`) | F3.60 |
| ST0-18 | B36 arg dict keys | AIR | in `o.to_dict()["tools"]`: arg `{"path":"total_baggages", ...}` keys == `{"path","value_type","owner"}`; arg `cabin` keys == `{"path","value_type","owner","enum"}`; arg `user_id` of `get_user_details` keys == `{"path","value_type","owner","refers_to"}` | F3.40 F3.46 |
| ST0-19 | B6 item order | AIR | `[i.name for i in o.items] == AIR_LOG_ITEMS + AIR_CALL_ARGS + AIR_DB_FIELDS`; `len(o.items) == 48` | G3.7 F3.92 F3.93 |
| ST0-20 | B37 target_id | AIR | `o.item("update_reservation_baggages__target")` has kind `target_id`, `tool == "update_reservation_baggages"`, provenance `layer0`, sentences `[]`, derived_from `[]`; same for `cancel_reservation__target`; no item `book_reservation__target`, `send_certificate__target`, `get_user_details__target` | F3.87 F3.4 |
| ST0-21 | B38 plain log_event | AIR | `o.item("get_user_details__ok_call")` (read tool): kind `log_event`, `tool "get_user_details"`, `arg None`, `ok True`; same for each other tool incl. `send_certificate__ok_call`; no item named `respond__ok_call` and no `log_event` with `tool == "respond"` | F3.88 G3.9 C3.3 |
| ST0-22 | B39 per-arg log_event | AIR | `update_reservation_baggages__payment_id_ok_call`: kind `log_event`, `tool` as named, `arg "payment_id"`, `ok True`; `book_reservation__flights__flight_number_ok_call` has `arg "flights[].flight_number"`; there is no `..__total_baggages_ok_call` and no `book_reservation__flights_ok_call` (args without refers_to give none) | F3.89 |
| ST0-23 | B40 call_arg | AIR | `o.item("respond__text")`: kind `call_arg`, `tool "respond"`, `path "text"`; `o.item("book_reservation__flights__date")` has `path "flights[].date"`; call_arg names equal `AIR_CALL_ARGS` (15) | F3.86 |
| ST0-24 | B41 db_field | AIR | `o.item("reservation__passengers__first_name")` is kind `db_field`, `type "reservation"`, `path "passengers[].first_name"`; no item for `reservation.passengers`, `user.payment_methods`, `flight.dates`; `user__reservations` has `path "reservations[]"` | F3.85 F3.93 F3.94 F2.45 F2.7 |
| ST0-25 | B5/B14 all items layer-0 | AIR | every item: provenance `layer0`, `sentences == []`, `derived_from == []`, kind in `{db_field, call_arg, target_id, log_event}`; every name matches `^[a-z][a-z0-9_]*$` and is not in `names.RESERVED`; names unique | F3.3 F3.6 F2.10 F3.8 C3.1 |
| ST0-26 | B3 passes validate | AIR | `ontology.validate(o, content_check=None) == []` | F3.10 F3.46 |
| ST0-27 | B45/B46/B48 log | AIR | `log == ["stage0: tags_source: -: table", "stage0: effect_unknown: sendCertificate: tag missing", "stage0: effect unknown: 1 of 4 write tools: sendCertificate"]` (M = 4: read tool not counted, unknown one counted) | F3.77 F3.76 F3.79 |
| ST0-28 | B2 determinism | AIR built twice (fresh `inp`, fresh tags) | `ontology.save` of both to two tmp files gives identical bytes; the two logs are equal | F3.10 F3.7 |
| ST0-29 | B1 purity | AIR; import `v5.stage0` and `v5.ontology` first, then patch `builtins.open`, `pathlib.Path.open`, `Path.read_text`, `Path.write_text` to raise (monkeypatch) during the `build_o` call only | `build_o` returns normally (reads/writes no file); no backend is passed anywhere | F3.11 F0.3 F2.6 |
| ST0-30 | B6 table key order | same AIR tables but dict order `users, reservations, flights` | type order `["user","reservation","flight","payment_method"]` (tables in key order, nested last) | G3.7 F3.12 |
| ST0-31 | B42 tool name in item names | AIR | all `tool` keys of items are O action names (`book_reservation`), never the original (`bookReservation`); no item name contains uppercase | F3.84 |
| ST0-32 | B43 baggage example | AIR_TABLES, schemas `[AIR_SCHEMAS[1]]` (only `updateReservationBaggages`), `tr(updateReservationBaggages=Tag("update","reservation_id","reservation","r"))` | items with `tool == "update_reservation_baggages"`: 4 `call_arg`, 1 `target_id` (`update_reservation_baggages__target`), 3 `log_event` (plain `arg None`, `arg "reservation_id"`, `arg "payment_id"`); the only other call_arg is `respond__text` (5 call_args in all); `reservation__passengers__first_name` exists, no db_field for list `passengers`; items `reservation__cabin`, `reservation__user_id`, `user__membership` exist | F3.93 F3.94 F2.45 F2.7 |
| ST0-33 | B44 no domain data in code | MT domain with unrelated names: tables `zebras` `{"z1": {"zid": "z1", "stripes": 3}}`, tool `groomZebra(zid)` tagged update on `zid`/`zebra` | type `zebra` (original `zebras`), id_field `zid`, arg `zid.refers_to == "zebra"`, update accepted; nothing airline-specific needed | F9.1 F2.6 |
| ST0-34 | B4 empty domain (no package) | `inp({}, [])` and `none_tags()` with `tags.log` one line | `o.types == []`, `[t.name for t in o.tools] == ["respond"]`, items == `[respond__text]` only; log == tags.log + `["stage0: effect unknown: 0 of 0 write tools: "]` or same with no trailing space (assert `startswith("stage0: effect unknown: 0 of 0 write tools:")`) | F3.24 F3.25 F3.77 |
| ST0-35 | B1 FALLBACK_EVENTS | import | `FALLBACK_EVENTS == frozenset({"row_ignored","table_key_ignored","tool_unclear","answer_unusable"})`, is a `frozenset`, `"effect_unknown" not in FALLBACK_EVENTS` | F3.77 |
| ST0-36 | Stage0Error class | import | `issubclass(Stage0Error, ValueError)`; a raised instance has `.problems` that is a non-empty `list[str]` (use ST0-145) | F3.12 |
| ST0-37 | B7 safe names for tools | schemas named `getUserDetails`, `2fa`, `_x`, `getURLNow`, `list-users` (all `{}` props, no required), no tags | tool names `get_user_details`, `n_2fa`, `n__x`, `get_url_now`, `list_users`; `original` set on each (differs) | F3.32 G3.11 |
| ST0-38 | B10 original only when differs | tools `get_order`, `getOrder2` | `o.tool("get_order").original is None`; `o.tool("get_order2").original == "getOrder2"` | F3.26 F3.32 |
| ST0-39 | B10 reserved tool names | tools `date`, `class`, `Args` (all `{}` props), `none_tags()` | names `date_tool`, `class_tool`, `args_tool`; `original` `date`, `class`, `Args`; the appended generic tool is last and named `respond`; one tool of kind respond. (A domain tool `respond` moved to ST0-152, blocked by Q13.) | F3.33 F3.26 G3.18 |
| ST0-40 | B10 tool name clash | tools `getUser`, `get_user`, `get_User` (order as written), `none_tags()` | `[t.name for t in o.tools] == ["get_user_2","get_user","get_user_3","respond"]`; originals `getUser`, None, `get_User`. Reason: ontology B20 reserves every real name first, so `getUser` cannot take `get_user`; B22 then orders the remaining clash (`getUser` before `get_User`). The other reading (`getUser` keeps `get_user`) would give a tool `name` equal to another tool's `original`, which ontology B16 rejects | F3.34 F3.35 G3.8 G3.18 |

Type names and fields (mini domains inline; tag is `none_tags()` and schemas `[]` unless said):

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ST0-41 | B9/B11 singular type names | tables `reservations`, `payment_methods`, `address`, `categories`, `classes`, `status`, each with one record `{"k": {"kid": "k"}}` | type names `reservation`, `payment_method`, `address`, `category`, `t_class` (`class` is a keyword, so B11 prefix; original `classes`), `status`; originals set exactly when the name differs from the stem | F3.13 F3.22 G3.2 |
| ST0-42 | B11 reserved type name gets `t_` | tables `items`, `dates` | types `t_item` (original `items`), `t_date` (original `dates`) | F3.22 F3.23 G3.10 |
| ST0-43 | B11 taken type name | tables in order `user`, `users` | types `user` (original None), `t_user` (original `users`) | F3.13 F3.21 |
| ST0-44 | B11 unicode / odd stem | table `café` and table `2fa` | `names.type_name("café", ...)` and `names.type_name("2fa", ...)` applied: `2fa` -> `n_2fa`; `café` -> a name that starts with `caf`, is ASCII only and matches `^[a-z][a-z0-9_]*$` (ontology B17: ASCII only; exact char mapping not asserted); `original` equals the stem for both | F3.22 G3.11 |
| ST0-45 | B11 nested reserved gets parent prefix | table `users`: `{"u1": {"uid": "u1", "items": {"i1": {"iid": "i1"}}}}` | nested type `user_item` with `original "items"`, `nested_in == {"type":"user","path":"items"}`, id_field `iid` | F3.14 F3.21 G3.10 C3.8 |
| ST0-46 | B11 prefix still taken -> `_2` | table `users` with two nested maps in field order `items` then `item`, each `{"i1": {"iid": "i1"}}`-style entries (second map uses `jid`) | nested types `user_item` and `user_item_2` | F3.21 G3.10 |
| ST0-47 | B19 nested of nested | table `users`: `{"u1": {"uid": "u1", "accounts": {"a1": {"id": "a1", "cards": {"c1": {"cid": "c1"}}}}}}` | types order `user`, `account`, `card`; `account.nested_in == {"type":"user","path":"accounts"}`; `card.nested_in == {"type":"account","path":"cards"}`; `account` keeps `cards` as object field only; `card.id_field == "cid"` | F3.14 F3.15 |
| ST0-48 | B19 nested order: parent order then field order | tables in order `a`, `b`, each exactly `{"r": {"n1": {"x": {"id": "x"}}, "n2": {"y": {"id": "y"}}}}` | `[t.name for t in o.types] == ["a","b","n1","n2","b_n1","b_n2"]`; `nested_in.type` of the last four: `a`, `a`, `b`, `b` (B11: taken nested name gets `<parent>_`) | G3.7 F3.14 |
| ST0-49 | B19 not nested when one entry lacks own key | table `t`: `{"r": {"rid": "r", "m": {"a": {"id": "a"}, "b": {"id": "zzz"}}}}` | no nested type; fields `m` object, `m.a` object, `m.a.id` string, `m.b` object, `m.b.id` string | F3.14 |
| ST0-50 | B19 before the 20-key rule | table `t`: record with `m` = 25 entries `k0..k24`, each `{"id": key, "v": 1}` | one nested type for `m` (not `m[]` fields); parent keeps only `m` object | F3.16 F3.14 |
| ST0-51 | B17 more than 20 keys over all records | table `t`: record `r1` with `m` = `{k0..k10: 1}`, record `r2` with `m` = `{k11..k20: 2}` (21 distinct keys total, scalar values) | fields `m` object and `m[]` integer; no field `m.k0` | F3.16 G3.3 |
| ST0-52 | B17 exactly 20 keys | `m` with keys `k0..k19` across two records | dotted fields `m.k0` ... `m.k19` (each integer); no `m[]` | F3.16 |
| ST0-53 | B17 non-identifier key | `m = {"my-key": 1}`; `m2 = {"1a": 1}`; `m3 = {"_ok": 1}`; `m4 = {"ключ": 1}` | `m[]`, `m2[]`, `m4[]` used; `m3._ok` dotted | F3.16 G3.3 |
| ST0-54 | B16 list of scalars | `{"tags": ["a","b"]}` | fields `tags` list, `tags[]` string | F3.15 F3.20 |
| ST0-55 | B16 inner lists | `{"grid": [["x"]]}` | fields `grid` list, `grid[]` list; nothing below | F3.15 |
| ST0-56 | B16 nested objects | `{"addr": {"geo": {"lat": 1.5}}}` | `addr` object, `addr.geo` object, `addr.geo.lat` number | F3.15 |
| ST0-57 | B16 first-seen field order across records | `r1 = {"id":"r1","a":1}`, `r2 = {"id":"r2","b":2,"a":1}` | field paths `id, a, b` | F3.15 G3.7 |
| ST0-58 | B18 types | one field each over two records: `b` True/False; `i` 1/2; `f` 1/2.5; `bi` True/1; `si` "x"/1; `d` {}/{"x":1}; `l` []/[1]; `n` None/None; `ns` None/"x"; `fl` 1.5/2.5 | value_types: `boolean`, `integer`, `number`, `any`, `any`, `object`, `list`, `any`, `string`, `number`; no field has an `enum` | F3.20 G3.5 |
| ST0-59 | B18 object then list mix | `m`: dict in one record, list in another | `any` (container fields then follow B16 rules; assert only the `m` value_type) | F3.20 G3.5 |
| ST0-60 | B15 two records reorder | tables dict order `[b, a]` | types follow dict order, not alphabetical | G3.7 |
| ST0-61 | B20 id_field first qualifying | table `t`: `r1 = {"alias":"r1","code":"r1","n":1}`, `r2 = {"alias":"r2","code":"r2","n":2}` | `id_field == "alias"` | F3.17 |
| ST0-62 | B20 equal in every record | table `t`: `r1 = {"a":"r1","b":"r1"}`, `r2 = {"a":"r2","b":"x"}` | `id_field == "a"` | F3.17 |
| ST0-63 | B20 list element not an id | table `t`: `{"r1": {"ids": ["r1"], "n": 1}}` | no existing field qualifies: added `t_id` | F3.17 F3.18 |
| ST0-64 | B20 added id field | table `logs`: `{"x1": {"msg": "a"}, "x2": {"msg": "b"}}` | type `log`; `id_field == "log_id"`; fields contain `log_id` with value_type `string`; `log_id` is a db_field item `log__log_id` | F3.18 [A1-X41] |
| ST0-65 | B20 added id clash | table `logs`: `{"x1": {"log_id": "zz"}}` | `id_field == "log_id_2"` and fields contain both `log_id` and `log_id_2` | F3.18 |
| ST0-66 | B21 90% threshold met | tables `parts` = `{"i<n>": {"pid": "i<n>"}}` for n=1..10, `links` = `{"l<n>": {"lid": "l<n>", "ref": R[n]}}` for n=1..10 with `R = [i1..i9, "zzz"]` (10 distinct, 9 valid) | types `part`, `link`; `link.foreign_keys == {"ref": "part"}` | F3.19 G3.4 |
| ST0-67 | B21 below threshold | as ST0-66 but `R = [i1..i8, "zzz", "yyy"]` (8 of 10) | `link.foreign_keys == {}` | F3.19 G3.4 |
| ST0-68 | B21 distinct values count once | as ST0-66 but `R` = `i1` nine times and `"zzz"` once | distinct values `{i1, zzz}` = 50% valid -> `link.foreign_keys == {}` | F3.19 G3.4 |
| ST0-69 | B21 two types tie | tables `alphas` = `{"k<n>": {"aid": "k<n>"}}` and `betas` = `{"k<n>": {"bid": "k<n>"}}` for n=1..3; `gammas` = `{"c<n>": {"cid": "c<n>", "ref": "k<n>"}}` for n=1..3 | `o.type("gamma").foreign_keys == {}` | F3.19 G3.4 |
| ST0-70 | B21 self reference | type `node`: `n1 = {"nid":"n1","parent":"n1"}`, `n2 = {"nid":"n2","parent":"n1"}` | `node.foreign_keys == {"parent": "node"}` | F3.19 G3.4 |
| ST0-71 | B21 non-string and null values | `link.ref` = ints `1,2,3` matching int-like keys `"1","2","3"`; second field all None | no foreign keys | F3.19 G3.4 |
| ST0-72 | B21 own id_field excluded | type `t` with `id_field` values equal to keys | `foreign_keys == {}` for `t` even when ids of `t` = ids of `t` | F3.19 |
| ST0-73 | B21 nested type ids come from id_field values | AIR, `payment_history[].payment_id` values `pm_1`, `pm_2` | FK to `payment_method` (ids are the nested `id` values, not the top-level keys) | F3.19 G3.4 |
| ST0-74 | B12/B13 camel path in item name | table `bookLoans`: `{"b1": {"loan_id": "b1", "dueDate": "d"}}` | type `book_loan` (original `bookLoans`); item `book_loan__due_date` with `path "dueDate"` (real key kept) | F3.36 G3.11 F3.90 |
| ST0-75 | B13 db_field name clash | table `x`: `{"x1": {"xid": "x1", "a": {"b": 1}, "a__b": 2}}` | items `x__a__b` (path `a.b`) and `x__a__b_2` (path `a__b`) | F3.91 |
| ST0-76 | B13 call arg `target` after target id | domain MT, `mt(sch("touchOrder", {"order_id": S(), "target": S()}, ["order_id"]), UPD)` | item `touch_order__target` is kind `target_id`; item `touch_order__target_2` is kind `call_arg`, `path "target"` | F3.92 |
| ST0-77 | B13 call arg vs log event | tool `touchOrder(order_id, ok_call)` read | `touch_order__ok_call` is the `log_event`; call arg `ok_call` is `touch_order__ok_call_2` | F3.92 F3.91 |

Tool args, schemas (domain MT unless stated; tag `none_tags()` unless stated):

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ST0-79 | B24 object arg with properties | `{"filter": {"type":"object","properties":{"order_id": S(), "n": {"type":"integer"}}}}` | args `filter` object, `filter.order_id` string, `filter.n` integer, in that order | F3.37 G3.1 |
| ST0-80 | B24 object without properties | `{"meta": {"type":"object"}}` | one arg `meta`, value_type `object`, nothing below | F3.37 |
| ST0-81 | B24 array of scalars | `{"ids": {"type":"array","items":S()}}` | args `ids` list, `ids[]` string | F3.37 |
| ST0-82 | B24 array of arrays | `{"matrix": {"type":"array","items":{"type":"array","items":S()}}}` | args `matrix` list, `matrix[]` list; nothing deeper | F3.37 |
| ST0-83 | B24 no parameters | `parameters == {"type":"object","properties":{}}`; and `parameters` with no `properties` key | `args == []` for both; tool still gets plain `__ok_call` item and no call_arg | F3.37 |
| ST0-84 | B24 property order kept | props `z`, `a`, `m` | arg paths `["z","a","m"]` (source order, not sorted) | F3.37 G3.7 |
| ST0-85 | B25 `type` list | `{"type": ["string","null"]}` and `{"type": ["null","integer"]}` | value_type `string`, `integer` | F3.38 C3.5 |
| ST0-86 | B25 anyOf/oneOf one non-null | `anyOf [{"type":"array","items":S()},{"type":"null"}]`; `oneOf [{"type":"string"},{"type":"null"}]`; `anyOf [{"type":"object"},{"type":"null"}]` | `list`, `string`, `object` | F3.38 F3.39 C3.5 |
| ST0-87 | B25 anything else is any | `{}`; `{"anyOf":[{"type":"string"},{"type":"integer"}]}`; `{"type":"weird"}` | `any` for all three | F3.38 F3.20 |
| ST0-88 | B25 scalar types | `string`, `integer`, `number`, `boolean`, `object`, `array` | `string integer number boolean object list` | F3.38 |
| ST0-89 | B25 enum kept | `{"type":"string","enum":["a","b"]}`; `{"type":"integer","enum":[1,2]}` | `enum == ["a","b"]`; `enum == [1,2]` | F3.39 |
| ST0-90 | B25 enum dropped | `enum: []`; `enum: [{"a":1}]`; no enum key | arg dict has no `enum` key in all three (check via `to_dict()`) | F3.39 |
| ST0-91 | B26 refers_to only string/integer | five separate builds, each `sch("touchOrder", {"order_id": X})` with X = `{"type":"string"}`, `{"type":"integer"}`, `{"type":"boolean"}`, `{"type":"object"}`, `{"type":"array","items":S()}` | arg `order_id` has `refers_to == "order"` for string and integer; no refers_to for boolean, object, and for the list arg `order_id` itself (its element `order_id[]` is a string and does get `order`) | F3.41 G3.15 |
| ST0-92 | B26 list element gets refers_to, list does not | `order_ids` array of string | `order_ids` (list): no refers_to; `order_ids[]` (string): `refers_to == "order"` (name `order_ids`, then singular `order_id`) | F3.41 F3.43 G3.15 |
| ST0-93 | B27 trial: shorter ending | arg `my_order_id` | `refers_to == "order"` (trials: `my_order_id`, `my_order_id`'s singular, then `order_id`) | F3.43 F3.44 |
| ST0-94 | B27 longest ending first | tables `xs` = `{"x1": {"b_c_id": "x1"}}`, `ys` = `{"y1": {"c_id": "y1"}}`; tool `sch("t", {"a_b_c_id": S()})` | `refers_to == "x"` (`b_c_id` tried before `c_id`) | F3.43 |
| ST0-95 | B27 example `new_item_ids` | table `items` (id_field `item_id`, so type `t_item`); arg `new_item_ids` array of string | `new_item_ids[]` has `refers_to == "t_item"`; `new_item_ids` list has none | F3.43 F3.44 |
| ST0-96 | B27 two types on one name are passed over | tables `alphas` = `{"a1": {"ref_id": "a1"}}`, `betas` = `{"b1": {"ref_id": "b1"}}`; tool `sch("t", {"x_ref_id": S()})` | no `refers_to` (trials `x_ref_id`, `ref_id` both ambiguous or empty; `id` alone is never tried) | F3.45 |
| ST0-97 | B27 ambiguous name passed over, later trial unique | tables `alphas` = `{"a1": {"big_ref_id": "a1"}}`, `betas` = `{"b1": {"big_ref_id": "b1"}}`, `gammas` = `{"g1": {"ref_id": "g1"}}`; tool `sch("t", {"big_ref_id": S()})` | `refers_to == "gamma"` (trials `big_ref_id` and its singular point to two types and are passed over; `ref_id` points to one) | F3.45 |
| ST0-98 | B27 names only, values ignored | arg `note` string where values equal order ids | no refers_to | F3.45 F3.41 |
| ST0-99 | B26 FK field supplies the name | MT: `orders.user_id` is a FK to `user`; arg `user_id` | `refers_to == "user"` (id_field name `user_id` and FK name agree on one type) | F3.42 |
| ST0-100 | B28 FK name different from id_field | AIR | `payment_id` -> `payment_method` | F3.42 |

Tags (MT, `touchOrder`; "detail" column is the `<detail>` of the unknown line):

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ST0-101 | B29 read | `mt(MT_BASE(), Tag("read", None, None, "r"))` | `kind "read"`, `writes False`, effect/target fields None; no `touch_order__target`; plain `touch_order__ok_call` exists; log is `[tags line, "stage0: effect unknown: 0 of 0 write tools:" + (maybe space)]` — no `effect_unknown` line | F3.55 F3.53 |
| ST0-102 | B29 read variants not read | tags `Tag("Read",...)`, `Tag(" read ",...)`, `Tag("write",...)` | each: unknown(`tag 'Read' is not read, update or create`), unknown(`tag ' read ' is not read, update or create`), unknown(`tag 'write' is not read, update or create`) | F3.54 F7.48 |
| ST0-103 | B29/B47 unclear | `Tag("unclear", None, None, "r")` | unknown(`tag unclear`) | F3.58 |
| ST0-104 | B33/B45 tag None | `Tag(None, None, None, None)` | unknown(`tag missing`) | F3.58 |
| ST0-105 | B33 no entry | `mt(MT_BASE(), None)` | unknown(`tag missing`) | F3.58 F3.59 |
| ST0-106 | B33 other text | `Tag("delete", None, None, "r")` and `Tag("", None, None, "r")` | unknown(`tag 'delete' is not read, update or create`); unknown(`tag '' is not read, update or create`) | F3.58 |
| ST0-107 | B29 non-text tag | `Tag(True, None, None, "r")` (table path, tag given as bool) | tool is a write with unknown effect; log line starts with `stage0: effect_unknown: touchOrder: ` (detail text not fixed, see Q6) | F3.54 F7.48 |
| ST0-108 | B30 update accepted | `mt(MT_BASE(), UPD)` | `kind "write"`, `writes True`, `effect "update"`, `target_type "order"`, `target_arg "order_id"`, `target_source "tagged"`; item `touch_order__target` (kind `target_id`, `tool "touch_order"`); log has no `effect_unknown` line; summary `0 of 1 write tools:` | F3.56 F3.59 F3.87 |
| ST0-109 | B30 check 1: not an arg | `Tag("update","nope","order","r")` | unknown(`update: target_arg is not an arg of the tool`) | F3.56 |
| ST0-110 | B30 check 1: not text | `Tag("update", None, "order", "r")` and `Tag("update", 5, "order", "r")` | both unknown(`update: target_arg is not an arg of the tool`) | F3.56 |
| ST0-111 | B30 check 2: list arg | schema props `order_ids` array of string, required `["order_ids"]`; `Tag("update","order_ids","order","r")` | unknown(`update: target_arg is a list`) | F3.56 |
| ST0-112 | B30 check 2: list element path | same schema; target_arg `order_ids[]` | unknown(`update: target_arg is a list`) | F3.56 |
| ST0-113 | B30 check 2: list-of-lists | props `matrix` array of array of string, required `["matrix"]`; target_arg `matrix[]` | unknown(`update: target_arg is a list`) | F3.56 C3.6 [A1-X42] |
| ST0-114 | B30 check 3: no refers_to | target_arg `note` (schema `required ["order_id","note"]`), target_type `order` | unknown(`update: target_arg has no refers_to`) | F3.56 |
| ST0-115 | B30 check 4: type differs | `Tag("update","order_id","user","r")` | unknown(`update: refers_to differs from target_type`) | F3.56 |
| ST0-116 | B30 check 4: near miss | `Tag("update","order_id","Order","r")` | unknown(`update: refers_to differs from target_type`) | F3.58 F7.48 |
| ST0-117 | B30 check 4: target_type None | `Tag("update","order_id",None,"r")` | unknown(`update: refers_to differs from target_type`) | F3.56 |
| ST0-118 | B30 check 5: no `required` key | `sch("touchOrder", {"order_id": S(), "note": S()})` (required None) | unknown(`update: target_arg is not required`) | G3.14 F3.56 |
| ST0-119 | B30 check 5: empty required | same with `required == []` | unknown(`update: target_arg is not required`) | G3.14 |
| ST0-120 | B30 check 5: optional arg | `required == ["note"]`, target_arg `order_id` | unknown(`update: target_arg is not required`) | F3.56 [A1-X42] |
| ST0-121 | B30 check 5: nullable but required | `order_id: {"type": ["string","null"]}`, required `["order_id"]` | accepted (like ST0-108): effect update, value_type of arg `string`, refers_to `order` | C3.6 [A1-X42] |
| ST0-122 | B30 check 5: anyOf nullable required | `order_id: {"anyOf":[{"type":"string"},{"type":"null"}]}`, required `["order_id"]` | accepted | [A1-X42] F3.56 |
| ST0-123 | B30 check 5: nested path all required | props `filter` object with property `order_id` string and inner `required ["order_id"]`; outer required `["filter"]`; target_arg `filter.order_id` | accepted; `target_arg == "filter.order_id"`, `touch_order__target` exists | C3.6 F3.56 |
| ST0-124 | B30 check 5: inner not required | same, inner object has no `required` | unknown(`update: target_arg is not required`) | C3.6 |
| ST0-125 | B30 check 5: outer not required | same as ST0-123 but outer `required` is `[]` | unknown(`update: target_arg is not required`) | C3.6 |
| ST0-126 | B30 check 5: path with `[]` | props `rows` array of object `{order_id}`, required `["rows"]`; target_arg `rows[].order_id` | unknown(`update: target_arg is a list`) (check 2 comes first) | G3.14 |
| ST0-127 | B30 check order | `Tag("update","nope","user","r")` on schema with no `required` | unknown(`update: target_arg is not an arg of the tool`) (first failing check) | F3.56 |
| ST0-128 | B31 create accepted | `Tag("create", None, "order", "r")` | `effect "create"`, `target_type "order"`, `target_arg None`, `target_source None`, `writes True`; no `touch_order__target` | F3.57 F3.59 F3.61 |
| ST0-129 | B31 create ignores given target_arg | `Tag("create", "order_id", "order", "r")` | `target_arg None`, `target_source None` | F3.57 F3.59 |
| ST0-130 | B31 create with nested type | `build_o(inp(AIR_TABLES, [MT_BASE()]), tr(touchOrder=Tag("create", None, "payment_method", "r")))` | accepted: `target_type "payment_method"` | F3.57 |
| ST0-131 | B31 create bad type | `Tag("create", None, "Order", "r")`, `Tag("create", None, None, "r")`, `Tag("create", None, "nothing", "r")` | each unknown(`create: target_type is not a type in O`) | F3.58 F7.48 |
| ST0-132 | B32 cancel/delete are update | AIR: `cancelReservation` (tagged update) | `effect == "update"`; no effect value other than `create`/`update`/None on any tool in any case above | F3.61 |
| ST0-133 | B34 tag fields not changed | accepted update with `target_type "order"` | stored `target_type`, `target_arg` equal the tag's text exactly; for unknown effect, tag's `target_type` is NOT copied (`Tag("update","nope","order","r")` -> `target_type is None`) | F3.52 F3.59 |
| ST0-134 | B47 source none | `build_o(inp(AIR_TABLES, AIR_SCHEMAS), none_tags())` | every domain tool kind `write`, `writes True`, effect all None, five unknown lines each with detail `tag missing`, in tool order, after the tags line; summary `stage0: effect unknown: 5 of 5 write tools: getUserDetails, updateReservationBaggages, bookReservation, sendCertificate, cancelReservation`; no `target_id` items | F3.50 F3.52 F3.58 |
| ST0-135 | B46 N = 0 | AIR minus `sendCertificate`, tags complete | no `effect_unknown` line; last line startswith `stage0: effect unknown: 0 of 3 write tools:` and no tool name after it | F3.77 |
| ST0-136 | B46 N and M with several unknown | MT with tools `a`, `b`, `c`, `d` (no props): `a` read, `b` tag missing, `c` unclear, `d` accepted create on `order` | lines: `...effect_unknown: b: tag missing`, `...effect_unknown: c: tag unclear`, summary `stage0: effect unknown: 2 of 3 write tools: b, c` | F3.77 G3.19 |
| ST0-137 | B48 log order | AIR with `tags.log == ["L1","L2"]` | `log[:2] == ["L1","L2"]`, then `effect_unknown` lines in tool order, then the summary last | F3.76 F3.79 |
| ST0-138 | B45 real names in log | AIR: unknown tool is `sendCertificate` | log uses `sendCertificate`, not `send_certificate`; summary uses the real name too | F3.77 |
| ST0-139 | B35 owner single candidate | tables `tickets` `{"t1": {"ticket_id":"t1","user_id":"u1","org_id":"g1"}}`, `users`, `orgs` (`{"g1": {"org_id":"g1"}}`); tool `makeTicket(user_id, title)` tag create on `ticket` | `user_id.owner True`, `title.owner False` | F3.60 G3.16 |
| ST0-140 | B35 several candidates | same tables; tool `makeTicket2(user_id, org_id)` tag create `ticket` | both `owner False` | F3.60 G3.16 |
| ST0-141 | B35 no candidate | tool `makeTicket3(title)` tag create `ticket` | owner False everywhere | F3.60 |
| ST0-142 | B35 list arg excluded | tool `makeTicket4(user_ids: array of string)` tag create `ticket` | `user_ids[]` has refers_to `user` but owner False | F3.60 G3.15 |
| ST0-143 | B35 only accepted creates | `updateTicket(ticket_id, user_id)` with `required ["ticket_id"]`, tag update `ticket_id`/`ticket` (accepted); `readTicket(user_id)` read; `oddTicket(user_id)` create on missing type (unknown) | no arg of these three has owner True | F3.60 G3.16 |
| ST0-144 | B35 FK must be from the created type | tool `makeOrg(user_id)` tag create `org` (org has no FK to user) | `user_id.owner False` | F3.60 |

Errors (`Stage0Error`, `.problems` non-empty list of str):

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ST0-145 | B15 table is a list | `tables = {"t": [{"id": "a"}]}` | `Stage0Error` | F3.12 G3.1 |
| ST0-146 | B15 record not an object | `tables = {"t": {"a": 5}}` | `Stage0Error` | F3.12 |
| ST0-147 | B15 mixed good and bad record | `tables = {"t": {"a": {"id":"a"}, "b": "x"}}` | `Stage0Error` | F3.12 |
| ST0-148 | B15 table is not a mapping | `tables = {"t": "text"}` | `Stage0Error` | F3.12 |
| ST0-149 | Errors: schema without usable name | schemas `[{"type":"function","function":{"description":"d","parameters":{}}}]`; also `name == ""`; also `name == 5` | `Stage0Error` for each | G3.1 |
| ST0-150 | Errors: duplicate real name | two schemas both named `getX` | `Stage0Error` | G3.1 |
| ST0-151 | Errors: bad tags never raise | every tag case ST0-102..ST0-134 | `build_o` returns; never raises | F3.58 F3.59 |

Added by review:

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ST0-152 | B10/B23 domain tool named `respond` (ruled by UQ-G1-1) | schemas `[sch("respond", {"text": S()})]`, `none_tags()` | domain tool named `respond_tool`, `original "respond"`; generic tool `respond` last; exactly one tool of kind respond. the generic `respond` is exempt from ontology B16's name-equals-original check, so `validate` passes and the build goes on (ruled by UQ-G1-1) | F3.33 F3.26 G3.18 |
| ST0-153 | B13 item name taken by a type | tables in order `x` = `{"x1": {"xid": "x1", "y": 1}}`, `x__y` = `{"k1": {"kid": "k1"}}`; `none_tags()` | type names `x`, `x__y`; db_field for `x.y` is named `x__y_2` (`type "x"`, `path "y"`); `ontology.validate(o, content_check=None) == []` | F3.91 |
| ST0-154 | B21 ticket fixture used by ST0-139..144 | tables `tickets` = `{"t1": {"ticket_id":"t1","user_id":"u1","org_id":"g1"}}`, `users` = `{"u1": {"user_id":"u1"}}`, `orgs` = `{"g1": {"org_id":"g1"}}` | types `ticket`, `user`, `org`; `ticket.foreign_keys == {"user_id":"user","org_id":"org"}`. This is the exact fixture for ST0-139..144 | F3.19 F3.60 |

## Trace

(Generated from the fact column; lines marked `none` are written by hand.)

F3.3 -> ST0-1, ST0-25
F3.4 -> ST0-20
F3.6 -> ST0-25
F3.11 -> ST0-29
F3.12 -> ST0-2, ST0-30, ST0-36, ST0-145, ST0-146, ST0-147, ST0-148
F3.13 -> ST0-2, ST0-41, ST0-43
F3.14 -> ST0-2, ST0-5, ST0-45, ST0-47, ST0-48, ST0-49, ST0-50
F3.15 -> ST0-3, ST0-4, ST0-5, ST0-47, ST0-54, ST0-55, ST0-56, ST0-57
F3.16 -> ST0-3, ST0-50, ST0-51, ST0-52, ST0-53
F3.17 -> ST0-6, ST0-61, ST0-62, ST0-63
F3.18 -> ST0-63, ST0-64, ST0-65
F3.19 -> ST0-7, ST0-66, ST0-67, ST0-68, ST0-69, ST0-70, ST0-71, ST0-72, ST0-73
F3.24 -> ST0-8, ST0-9, ST0-34
F3.25 -> ST0-13, ST0-34
F3.27 -> ST0-13
F3.37 -> ST0-14, ST0-79, ST0-80, ST0-81, ST0-82, ST0-83, ST0-84
F3.38 -> ST0-14, ST0-15, ST0-85, ST0-86, ST0-87, ST0-88
F3.39 -> ST0-15, ST0-86, ST0-89, ST0-90
F3.41 -> ST0-16, ST0-91, ST0-92, ST0-98
F3.42 -> ST0-7, ST0-16, ST0-99, ST0-100
F3.43 -> ST0-16, ST0-92, ST0-93, ST0-94, ST0-95
F3.44 -> ST0-16, ST0-93, ST0-95
F3.45 -> ST0-96, ST0-97, ST0-98
F3.55 -> ST0-8, ST0-101
F3.56 -> ST0-10, ST0-108, ST0-109, ST0-110, ST0-111, ST0-112, ST0-113, ST0-114, ST0-115, ST0-117, ST0-118, ST0-120, ST0-122, ST0-123, ST0-127
F3.57 -> ST0-11, ST0-128, ST0-129, ST0-130
F3.58 -> ST0-12, ST0-103, ST0-104, ST0-105, ST0-106, ST0-116, ST0-131, ST0-134, ST0-151
F3.59 -> ST0-10, ST0-11, ST0-12, ST0-105, ST0-108, ST0-128, ST0-129, ST0-133, ST0-151
F3.60 -> ST0-17, ST0-139, ST0-140, ST0-141, ST0-142, ST0-143, ST0-144
F3.77 -> ST0-27, ST0-34, ST0-35, ST0-135, ST0-136, ST0-138
F3.84 -> ST0-31
F3.85 -> ST0-24
F3.86 -> ST0-23
F3.87 -> ST0-20, ST0-108
F3.88 -> ST0-21
F3.89 -> ST0-22
F3.92 -> ST0-19, ST0-76, ST0-77
F3.93 -> ST0-19, ST0-24, ST0-32
F3.94 -> ST0-24, ST0-32
F7.48 -> ST0-102, ST0-107, ST0-116, ST0-131
F0.3 -> ST0-29
F2.6 -> ST0-29, ST0-33
F2.7 -> ST0-24, ST0-32
F2.8 -> ST0-8
F2.10 -> ST0-25
F2.45 -> ST0-24, ST0-32
F9.1 -> ST0-33
C3.1 -> ST0-25 (also touched)
C3.3 -> ST0-21 (also touched)
C3.5 -> ST0-85, ST0-86 (also touched)
C3.6 -> ST0-113, ST0-121, ST0-123, ST0-124, ST0-125 (also touched)
C3.8 -> ST0-45 (also touched)
F3.1 -> ST0-1 (also touched)
F3.10 -> ST0-26, ST0-28 (also touched)
F3.2 -> ST0-1 (also touched)
F3.20 -> ST0-4, ST0-54, ST0-58, ST0-59, ST0-87 (also touched)
F3.21 -> ST0-43, ST0-45, ST0-46 (also touched)
F3.22 -> ST0-41, ST0-42, ST0-44 (also touched)
F3.23 -> ST0-42 (also touched)
F3.26 -> ST0-13, ST0-38, ST0-39 (also touched)
F3.32 -> ST0-37, ST0-38 (also touched)
F3.33 -> ST0-39 (also touched)
F3.34 -> ST0-40 (also touched)
F3.35 -> ST0-40 (also touched)
F3.36 -> ST0-74 (also touched)
F3.40 -> ST0-18 (also touched)
F3.46 -> ST0-18, ST0-26 (also touched)
F3.50 -> ST0-134 (also touched)
F3.52 -> ST0-133, ST0-134 (also touched)
F3.53 -> ST0-101 (also touched)
F3.54 -> ST0-102, ST0-107 (also touched)
F3.61 -> ST0-128, ST0-132 (also touched)
F3.7 -> ST0-28 (also touched)
F3.76 -> ST0-27, ST0-137 (also touched)
F3.79 -> ST0-27, ST0-137 (also touched)
F3.8 -> ST0-25 (also touched)
F3.90 -> ST0-74 (also touched)
F3.91 -> ST0-75, ST0-77, ST0-153 (also touched)
F3.19 (review) -> ST0-154; F3.60 (review) -> ST0-154; F3.33, F3.26, G3.18 (review) -> ST0-152 (ruled by UQ-G1-1)
G3.1 -> ST0-79, ST0-145, ST0-149, ST0-150 (also touched)
G3.10 -> ST0-42, ST0-45, ST0-46 (also touched)
G3.11 -> ST0-37, ST0-44, ST0-74 (also touched)
G3.14 -> ST0-118, ST0-119, ST0-126 (also touched)
G3.15 -> ST0-91, ST0-92, ST0-142 (also touched)
G3.16 -> ST0-139, ST0-140, ST0-143 (also touched)
G3.17 -> ST0-1 (also touched)
G3.18 -> ST0-39, ST0-40 (also touched)
G3.19 -> ST0-136 (also touched)
G3.2 -> ST0-41 (also touched)
G3.3 -> ST0-3, ST0-51, ST0-53 (also touched)
G3.4 -> ST0-66, ST0-67, ST0-68, ST0-69, ST0-70, ST0-71, ST0-73 (also touched)
G3.5 -> ST0-4, ST0-58, ST0-59 (also touched)
G3.7 -> ST0-19, ST0-30, ST0-48, ST0-57, ST0-60, ST0-84 (also touched)
G3.8 -> ST0-40 (also touched)
G3.9 -> ST0-21 (also touched)

## Questions

- Q1 (B46): trailing text when N is 0 — `stage0: effect unknown: 0 of 3 write tools: ` with a trailing space, or no space? Cases assert only `startswith(... "write tools:")`.
- Q2 (B10 vs B22): B22 says the earlier tool keeps the plain name; B20 reserves every real name first. In ST0-40 (`getUser`, `get_user`) the real name `get_user` wins and `getUser` becomes `get_user_2`. Cases follow `names.tool_names` (ontology B20); confirm.
- Q3 (B3): no black-box input makes O fail `validate` after a correct build, so the `Stage0Error` from B3 has no case. A seam (patched `ontology.validate`) would be needed.
- Q4 (B9/B11): ST0-41 expects `t_class` for `classes` (keyword, B11 prefix) — derived from B9 + B11, not stated for this word.
- Q5 (B16/B20): where the added `<type>_id` field sits in `fields` (last?) is not stated. Cases only assert it is in `fields`.
- Q6 (B29/B45): detail text for a non-text tag (bool `True`) is not fixed. ST0-107 asserts only the prefix.
- Q7 (B22): how a read tool shows `effect`/`target_*` in `o.to_dict()` (keys absent, or null) is not fixed. Cases use attribute access (`None`) only.
- Q8 (B15): an empty table `{}` and a record `{}`: error or a type with only an added id field? Not covered.
- Q9 (B20/B21): record key `"1"` against integer value `1`: equal or not? Not covered; ST0-71 makes ints non-FK only.
- Q10 (B25): `type` list with two non-null members (`["string","integer"]`): contract says "its non-null member" (single). Not covered; ST0-87 only fixes anyOf with two members as `any`.
- Q11 (B27): ST0-96 assumes a one-word name (`id`) is never tried as a shorter ending. Contract: "two or more words".
- Q12 (B24): path for an array whose items are objects with no `properties`: `p` then nothing, assumed.
- Q13: a domain tool whose safe name is `respond` becomes `respond_tool` with `original "respond"` (ontology B21, O_format "Actions"). The generic tool is also named `respond`. Ontology B16 says a tool `name` equal to another tool's `original` is a problem, so this O fails `validate`, and stage0 B3 then raises `Stage0Error`. Which wins: an exception in B16 for the generic `respond`, or `Stage0Error`? Changes the run shape (build exit 2 vs a normal run) for any domain with a `respond` tool. (blocks: ST0-152)

Review answers to the designer's questions: Q2 settled (see ST0-40: only the B20 reading passes ontology B16). Q4 settled: `classes` -> safe `classes` -> singular `class` (B24 `sses`->`ss`) -> keyword -> `t_class` (B25). Q7 settled: ontology B43 and Files "Tool" say read and respond tools have no `effect`/`target_*` keys on save; ST0-8 now asserts it. Q1, Q5, Q6: the contract does not fix them; prefix/membership asserts stay; not a guard or cost question. Q3: no seam; B3 stays untested except through ST0-152 once Q13 is ruled. Q8-Q12: no case; not a guard, cost or run-shape question.

## Review (Opus)

Counts: fixed 14, added 3, removed 0. ST0-78 was never used (gap in ids, not a removal).

AIR fixture rechecked by hand against B6, B16-B21, B26-B27, B35, B37-B41: 4 types, 14 + 15 + 19 = 48 items, fields, foreign keys, refers_to, owner and the log all hold.

- ST0-8: added saved-form check: read and respond tool dicts lack `effect`/`target_*`; unknown-effect tool has all four as null.
- ST0-29: patch files only during the call, after imports.
- ST0-32: was wrong: forgot `respond__text`; counts now per tool, input made exact.
- ST0-39: removed `respond` from the reserved-names list (it fails `validate`, see Q13); moved to ST0-152.
- ST0-40: exact tool list `get_user_2, get_user, get_user_3, respond` with originals and the reason.
- ST0-44: `café` asserted by prefix `caf`, ASCII and the name regex.
- ST0-48: exact fixture and exact type list `a, b, n1, n2, b_n1, b_n2`.
- ST0-66..69: exact fixtures (`parts`/`links`, `alphas`/`betas`/`gammas`).
- ST0-76: exact schema with `required ["order_id"]` (else the update fails check 5).
- ST0-91: five separate builds (one arg name cannot have five types in one tool).
- ST0-94, ST0-96: exact fixtures.
- ST0-97: was wrong: its first trial was already unique, so it did not test "passed over". Now `big_ref_id` is ambiguous and `ref_id` decides.
- ST0-130: exact input (one MT tool on AIR tables).
- ST0-143: `updateTicket` given `required` so the update is accepted.
- Added ST0-152 (blocked by Q13), ST0-153 (B13 item vs type name), ST0-154 (ticket fixture, exact tables for ST0-139..144).

Open contract gaps: Q13 (respond name vs ontology B16). Field order of the depth-first walk (container then its children right after, as in AIR) is read from B16 "then their children"; not stated as depth-first in words.

## Session C additions (tests in `test_stage0_sc_ar.py`)
| id | rule | input | expected | fact |
|---|---|---|---|---|
| ST0-sc-T5 | B6 | table `t` = `{"a": {"id":1,"addr":{"city":"x"}}, "b": {"id":2,"zip":"y","addr":{"city":"x","street":"z"}}}` | field paths in order `id, addr, addr.city, addr.street, zip` | G3.7 |
