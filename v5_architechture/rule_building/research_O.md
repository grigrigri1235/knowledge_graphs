# Research for O (facts the guard can read without an LLM)

Scope: read-only look at tau-bench v1 (airline, retail) and the v4 tracker. Paths: TB = `~/venvs/tau-bench/lib/python3.12/site-packages/tau_bench/envs`, PC = `/home/azureuser/code_projects/predicate_correctness`. Guesses are marked "(guess)".

## 1. Database (TB/*/data/*.json)

### Airline
| kind | where | id | fields |
|---|---|---|---|
| user (500) | users.json | dict key `user_id` | name{first_name,last_name}, address{address1,address2,city,country,state,zip}, email, dob, membership in {regular, silver, gold}, payment_methods{id->pm}, saved_passengers[{first_name,last_name,dob}], reservations[ids] |
| payment_method | nested in user | `id` | source in {credit_card, gift_card, certificate}; credit_card: brand,last_four; gift_card/certificate: `amount` (int) |
| reservation (2000) | reservations.json | `reservation_id` | user_id, origin, destination, flight_type in {one_way, round_trip}, cabin in {basic_economy, economy, business}, flights[{origin,destination,flight_number,date,price}], passengers[{first_name,last_name,dob}], payment_history[{payment_id,amount}], created_at, total_baggages, nonfree_baggages, insurance in {yes,no}. `status` is absent until cancel writes "cancelled". |
| flight (300) | flights.json | `flight_number` | origin, destination, scheduled_departure_time_est, scheduled_arrival_time_est, dates{date->day} |
| flight day | nested in flight | date | status in {available, landed, cancelled, on time, flying, delayed}. `available`: available_seats{cabin->int}, prices{cabin->int}. landed/flying: actual_*_time_est. delayed/on time: estimated_*_time_est. cancelled: status only. |
| airport | not in data; tool `list_all_airports` output | code | code, city (tool_table.json, state.py:285-290) |

Nested: payment_method (in user), flight day (in flight), reservation.flights, passengers, payment_history, saved_passengers.

### Retail
| kind | where | id | fields |
|---|---|---|---|
| user (500) | users.json | dict key | name, address{...}, email, payment_methods{id->pm}, orders[ids] |
| payment_method | nested in user | `id` | source in {credit_card, gift_card, paypal}; credit_card: brand,last_four; gift_card: balance (v4 reads `pm['balance']`) |
| order (1000) | orders.json | `order_id` ("#W...") | user_id, address{...}, items[{name,product_id,item_id,price(float),options{k:v}}], fulfillments[{tracking_id[],item_ids[]}], status in {pending 423, delivered 373, processed 102, cancelled 102}, payment_history[{transaction_type in {payment, refund}, amount, payment_method_id}]. Written by tools: cancel_reason, exchange_*, return_* fields. |
| product (50) | products.json | `product_id` | name, variants{item_id->variant} |
| variant | nested in product | `item_id` | options{k:v} (keys differ by product), available(bool), price(float) |
| product_type | tool `list_all_product_types` output | product_id | name, product_id |

Nested: payment_method, variant, order.items, order.address, options (a free-key dict).
Source for kinds: `PC/data/tool_table.json` (kinds block); API: `PC/tracker/state/state.py:232-305` (db_get, db_all, shown_get, shown_all, events_where).

## 2. Tools (TB/*/tools/*.py get_info()). `W` = writes DB (tool_table.json changes_db)

### Airline
| tool | R/W | args (type) | notes |
|---|---|---|---|
| get_user_details | R | user_id (id->DB user) | |
| get_reservation_details | R | reservation_id (id->DB) | |
| list_all_airports | R | none | |
| search_direct_flight / search_onestop_flight | R | origin, destination (airport code), date (free str YYYY-MM-DD) | output lists flights with status available |
| calculate, think | R | expression / thought (free text) | no DB effect |
| transfer_to_human_agents | R(no DB) | summary (free text) | |
| book_reservation | W | user_id (id->DB); origin, destination (code, DB airport); flight_type enum {one_way, round_trip}; cabin enum {basic_economy, economy, business}; flights list[{flight_number, date}] (->flights table, must be `available`, seats); passengers list[{first_name,last_name,dob}] (free; may match user or saved_passengers); payment_methods list[{payment_id, amount}] (payment_id->user pm; amount agent-chosen int); total_baggages int, nonfree_baggages int (agent-chosen, derivable from membership x cabin x passengers); insurance enum {yes,no} | most free values here |
| update_reservation_flights | W | reservation_id (id); cabin enum; flights list[{flight_number,date}]; payment_id (id->user pm) | price comes from DB, not args |
| update_reservation_baggages | W | reservation_id; total_baggages int; nonfree_baggages int (free, derivable); payment_id | |
| update_reservation_passengers | W | reservation_id; passengers list[{first,last,dob}] (free; check vs user/saved or what user typed) | |
| cancel_reservation | W | reservation_id | |
| send_certificate | W | user_id (id); amount number (free, derivable: rate x passengers per policy) | output text only |

### Retail
| tool | R/W | args | notes |
|---|---|---|---|
| find_user_id_by_email / by_name_zip | R | email; first_name,last_name,zip (free, typed by user) | output is a plain user id |
| get_user_details, get_order_details, get_product_details | R | user_id / order_id / product_id (ids->DB) | |
| list_all_product_types, calculate, think, transfer_to_human_agents | R | none / text | |
| cancel_pending_order | W | order_id (id); reason enum {no longer needed, ordered by mistake} | |
| modify_pending_order_address | W | order_id; address1,address2,city,state,country,zip (all free text, typed by user) | |
| modify_pending_order_items | W | order_id; item_ids list[str] (ids in order.items, dups allowed); new_item_ids list[str] (ids in same product's variants, available); payment_method_id (id->user pm) | pairs by position |
| modify_pending_order_payment | W | order_id; payment_method_id (id) | |
| exchange_delivered_order_items | W | order_id; item_ids; new_item_ids; payment_method_id | |
| return_delivered_order_items | W | order_id; item_ids; payment_method_id | |
| modify_user_address | W | user_id; address fields (free text) | |

### Arg classes (the user's worry)
| class | example | how to check without LLM |
|---|---|---|
| ID, in DB | reservation_id, order_id, payment_id, item_ids, flight_number | exists in db; owner = logged-in user; in the right state (pending, delivered) |
| ID, in DB, must also be "given" | user_id | in DB AND appears in user text or worked tool output (v4 `obtained`) |
| enum | cabin, reason, insurance, flight_type | membership in the enum list (from get_info) |
| free value, user-typed | address, names, dob, zip, email | `user_typed(value)` (whole-token match in user messages) |
| free value, derivable | nonfree_baggages, certificate amount | recompute from DB + policy constants (v4 `bags_right`, `amount_fits`) |
| free value, agent-chosen amount | payment_methods[].amount | no ground truth in DB; compare to derived total (guess: needs fare sum helper) |
| list | passengers, flights, item_ids | length, distinctness, element-wise DB check, pair by position |
Where an arg can be checked: against DB (ids, flights, items, payment methods), against "shown" (a value that a worked tool output showed; state.py shown_get), against user text (user_typed), against the policy (enum, constants). Policy constants (e.g. allowance table, 24h, max 5 passengers) are not in any data file: they come from the policy text (guess: part of O or of the rules).

## 3. Tool log (PC/tracker/state/state.py:402-440)
One event per executed call, in order:
`index, step, tool, args, ok, output, match, json_match, changes_db, tool_call_id`. `ok` = output does not start with "Error". Blocked calls are not replayed.
Also: `shown[kind][id]` = newest version of each object seen in worked outputs (+ `shown_meta`: event, step, tool); `today` from policy ("2024-05-15 15:00:00 EST"); `pending` = the call being checked.
The DB copy is rebuilt per check by replaying worked calls with tau-bench's own code (2,891/2,891 replay matches, report 3.2).

Fact kinds v4 builds from the log:
| kind | example | helper |
|---|---|---|
| X was looked up (tool, arg key = value) | reservation looked up before cancel/modify | `looked_up` |
| any worked login call | user authenticated | `events(tool=[...], ok=True)` |
| first login user | who "me" is | `first_login_user` |
| a write happened | changed_or_cancelled, cancel_attempted, cabin after last update | `changed_or_cancelled`, `cabin_now` |
| tool count / order | at least 2 failed logins | `user_not_found` |
Report 3.1: 9 facts use db+log, 1 uses log only.

## 4. Message structure (PC/tracker/view/message_view.py, info_classes.py)
View = ordered entries (ref, role user/agent/tool, text, tool). Code-only reads:
| read | helper |
|---|---|
| value appears in a user message (whole token; order ids with/without "#"; 6 date forms) | `user_typed` |
| value is in user words or a worked tool output (not call args, not agent text) | `obtained`, `obtained_user_ids` |
| user messages, newest first, with window / screens (regex) | `user_messages`, `screened_user_messages`, `screen_reply` |
| agent listing text names each line of the pending call | `listing_ok`, `listing_anchors`, `listing_missing_count` |
| candidate go-ahead messages after a listing; no clash with another method/item/address | `go_ahead_candidates`, `clash_free`, `short_go_ahead` (plain yes by whole-message match) |
| reply holds DB data of another user / id-like values or amounts not typed by user | `reply_holds_other_user_data`, `reply_discloses_user_data` (info classes: user_typed, call_argument, policy_constant, catalog, db_user) |
| reply offer amounts, reply names a DB user | `offer_amount_ok`, `reply_names_other_db_user` |
| user named an airport (code or city) | `user_named_airport` |
Code builds the candidate messages. The yes/no judgement ("did the user agree?") is the LLM tiny question (26 facts).

## 5. The 66 TGR facts (42 airline `a:`, 24 retail `r:`)
Source from `PC/data/facts/facts_{domain}.json` parts[].source. Letters: A arguments, D database, E event(log), S structure, Q question(LLM). Report 3.1 counts: A 9, D 14, D+E 9, E 1, S 7, Q 26. My count by source set of the parts: A 9, D 14, DE 9, E 1, S 5, DS 2, QS 21, DQS 5.
O-kinds column (derived by reading expr helpers; a fact can need several): arg, db, derived (computed from DB/args), log, prov (who-said/typed), msg (message candidates), LLM.

| source set | n |
|---|---|
| A only | 9 |
| D only | 14 |
| D+E | 9 |
| E only | 1 |
| S only | 5 |
| D+S | 2 |
| Q+S | 21 |
| D+Q+S | 5 |

Counts by O-kind (non-exclusive, 66 facts; "arg" counts any read of `args[...]` so it is loose):
| O-kind | facts | note |
|---|---|---|
| arg (read pending call args) | 53 | almost every fact, as the entry point |
| db lookup (db/db_all/owner_of) | 29 | |
| derived value | 24 | price_difference, cabin_now, bags_right, today_minus_hours, flight_on_date, pairs, eligibility, amount |
| log (looked_up, events) | 11 | |
| provenance (user_typed / obtained / named) | 14 | |
| message-text candidates | 28 | |
| needs LLM question (not O-code) | 26 | |
Facts code can fully decide (no LLM): 40. Of these, A-only 9 and D-only 14 are pure arg/DB.

| fact | src | O kinds needed |
|---|---|---|
| a:airline_cancelled_flight_confirmed | DE | arg,db,derived,log |
| a:all_booking_passengers_share_flights_and_cabin | A | arg |
| a:all_pending_flight_segments_have_one_cabin | A | arg |
| a:booking_has_at_most_five_passengers | A | arg |
| a:booking_insurance_decision_established_and_matched | QS | arg,msg,LLM |
| a:booking_payment_method_counts_within_limits | A | arg |
| a:booking_payment_methods_found_in_user_profile | D | arg,db |
| a:booking_required_information_established | QS | arg,derived,prov,msg,LLM |
| a:booking_user_is_gold_member | D | arg,db |
| a:booking_user_is_regular_member | D | arg,db |
| a:booking_user_is_silver_member | D | arg,db |
| a:cancellation_context_established | DQS | arg,db,prov,msg,LLM |
| a:cancellation_is_within_24_hours | DE | arg,db,derived,log |
| a:cancelled_flight_certificate_response_conditions_and_amount_met | QS | arg,derived,prov,msg,LLM |
| a:cancelled_flight_certificate_send_conditions_met | QS | arg,derived,prov,msg,LLM |
| a:compensation_is_prohibited_for_relevant_reservation | S | db,derived |
| a:delayed_flight_certificate_response_conditions_and_amount_met | QS | arg,derived,prov,msg,LLM |
| a:delayed_flight_certificate_send_conditions_met | QS | arg,derived,prov,msg,LLM |
| a:gold_member_booking_baggage_counts_correct | A | arg,derived |
| a:insured_cancellation_condition_met | QS | msg,LLM |
| a:modification_user_and_reservation_ids_established | DS | arg,db,prov |
| a:origin_destination_and_trip_type_preserved | DE | arg,db,log |
| a:passenger_identity_details_established | DS | arg,db,prov |
| a:pending_baggage_total_not_reduced | D | arg,db |
| a:pending_database_change_details_listed_and_explicitly_confirmed | QS | msg,LLM |
| a:pending_flight_segments_are_unchanged | DE | arg,db,log |
| a:pending_flight_update_changes_flights | D | arg,db |
| a:pending_flight_update_is_basic_economy | D | arg,derived |
| a:pending_passenger_count_unchanged | D | arg,db |
| a:pending_response_offers_any_compensation_certificate | QS | arg,msg,LLM |
| a:pending_response_offers_cancelled_flight_certificate | QS | arg,msg,LLM |
| a:pending_response_offers_delayed_flight_certificate | QS | arg,msg,LLM |
| a:regular_member_booking_baggage_counts_correct | A | arg,derived |
| a:request_cannot_be_handled_with_available_tools | QS | derived,prov,msg,LLM |
| a:reservation_has_basic_or_economy_cabin | DE | arg,derived,log |
| a:reservation_has_business_cabin | DE | arg,derived,log |
| a:reservation_has_no_used_flight_segments | D | arg,db,derived |
| a:reservation_has_travel_insurance | DE | arg,db,log |
| a:silver_member_booking_baggage_counts_correct | A | arg,derived |
| a:user_complained_about_relevant_flight_situation | QS | msg,LLM |
| a:user_explicitly_requested_compensation | QS | msg,LLM |
| a:user_selected_eligible_flight_change_payment_method | DQS | arg,db,derived,prov,msg,LLM |
| r:agent_reminded_user_to_include_all_items_for_exchange | QS | arg,msg,LLM |
| r:agent_reminded_user_to_include_all_items_for_modification | QS | arg,msg,LLM |
| r:cancellation_reason_is_allowed | A | arg |
| r:consequential_action_details_listed | QS | arg,msg,LLM |
| r:email_identity_provided_by_user | S | arg,prov |
| r:gift_card_balance_covers_order_total | D | arg,db,derived |
| r:gift_card_balance_covers_price_difference | D | arg,db,derived |
| r:item_replacements_are_available_same_product_different_option | D | arg,db,derived |
| r:name_and_zip_identity_provided_by_user | S | arg,prov |
| r:order_status_checked_delivered | DE | arg,db,log |
| r:order_status_checked_pending | DE | arg,db,log |
| r:payment_method_differs_from_original | D | arg,db |
| r:payment_method_is_gift_card | A | arg |
| r:request_cannot_be_handled_within_scope | QS | msg,LLM |
| r:request_is_for_another_user | DQS | arg,db,derived,log,msg,LLM |
| r:response_performs_task_for_another_user | S | msg |
| r:return_refund_method_is_original_or_existing_gift_card | D | arg,db,derived |
| r:user_authenticated | E | db,log |
| r:user_chose_pending_payment_method | DQS | arg,db,derived,prov,msg,LLM |
| r:user_chose_price_difference_payment_method | DQS | arg,db,derived,prov,msg,LLM |
| r:user_confirmed_cancellation_order_and_reason | QS | msg,LLM |
| r:user_confirmed_return_order_items_and_method | QS | msg,LLM |
| r:user_explicitly_confirmed_pending_action | QS | msg,LLM |
| r:user_specific_information_disclosed | S | msg |
Counter({'arg': 53, 'db': 29, 'msg': 28, 'LLM': 26, 'derived': 24, 'prov': 14, 'log': 11})


## 6. v4 helpers: general vs custom
Registry: `PC/tracker/facts/fact_eval.py:167-231`; modules in BUILTIN_HELPERS (fact_eval.py:213-220). Core lookup functions (expr.py:47-58): db, db_all, shown, shown_all, events, date, len, sum, any, all; values: args, today.

| group | helpers | verdict |
|---|---|---|
| core lookup | db, db_all, shown, shown_all, events(tool,ok), date, len, sum, any, all, args, today | general. Only the kind names in tool_table.json are domain data. |
| list/args utils | list_arg, pairs, distinct, starts_with, pending_tool | general |
| log | looked_up, first_login_user | general (login tool names are domain) |
| text provenance | user_typed, obtained, obtained_user_ids, user_messages, user_messages_with_agent_before, screened_user_messages, screen_reply, short_go_ahead, go_ahead_*, clash_free, listing_anchors, listing_ok, listing_missing_count | mostly general in idea. The id formats, date forms and screens (regexes) are domain-tuned. clash_free names payment/item/address/passenger (retail+airline words) |
| info classes | reply_discloses_user_data, reply_holds_other_user_data, reply_names_other_db_user | general idea, built on id-like value patterns of these two domains |
| LLM | ask, ask_first_yes(_v4) | general (tiny yes/no) |
| DB-derived, retail | price_difference, owner_of (order), user_id_by_email, user_id_by_name_zip, pairs on items | custom to retail (reimplements tool logic) |
| DB-derived, airline | bags_right, cabin_now, flight_on_date, today_minus_hours, trip_fits, amount_fits, n_passengers, eligible_for_compensation, had_flight_status, compensation_users, prohibited_case, changed_or_cancelled, cancel_attempted, named_reservations, user_named_airport, trip_type_stated, anchor_names_route/flights, insurance_candidates, offer_kind, offer_db_kinds, offer_amount_ok, insurance_stated | custom to airline (and to one or two facts each) |
| one-fact customs | another_user_pick, other_person_precondition, user_not_found, reminder_candidates, listing_reason_ok/candidates, prohibited_case | custom, single use |
Rough split (guess from counting the list above): about 25 general, about 40 custom. Seen from the facts: the 23 A-only/D-only facts need only the general core plus 6 small derived helpers.

## 7. Hard cases and open questions for O
1. Derived values. price difference (retail, rounding as the tool does), fare difference and total (airline: sum of flight prices x passengers), cabin after last update, baggage allowance (membership x cabin x passengers). Are these O items, or does O only expose raw fields and rules compute? v4 chose custom helpers.
2. Time. "within 24h of booking" uses created_at and policy `today`. Flight status/time depend on `today`. `today` is a policy constant, not in DB.
3. Policy constants (max 5 passengers, allowance table, rate x passengers for certificates, allowed reasons) live in the policy text. Does O hold them as constants? (enums come from get_info; the rest do not.)
4. Nested and list args: passengers[], flights[], payment_methods[], item_ids/new_item_ids paired by position, dups allowed. Needs quantifier forms (all/any/len/pairs). Item/option sub-objects have product-specific keys.
5. Free args (address, name, dob, amount): no DB truth. Only provenance (user_typed / shown) or derivation can validate. Amount in book_reservation payment_methods has no check in tool code beyond balance (guess; verify).
6. "Given" vs "true": id exists in DB but the user never gave it (`obtained`). Needs the message view, so O needs a message-provenance kind, not only DB.
7. Tool-specific output: some read tools return plain text only (find_user_id_*, search results); `shown` kinds for flights are partial (flight list, dates).
8. Absent-vs-null fields: reservation `status`, flight day fields vary by status. v4 treats missing as blocking value.
9. Generality: tool_table.json (kinds, id_from, changes_db) was written by hand from tool code. Other domains need this table, plus a replayable DB. Without a DB copy, DB items fall back to "shown" only (guess).
10. The grey zone: S facts (user_typed etc.) are code but depend on regexes; the 26 Q facts have code candidates plus an LLM yes/no. Decide whether Q-type facts become non-code predicates in O (the plan says yes).
11. Scale: 16/15 tools, ~6 object kinds per domain. A rule of thumb (guess): O = per-kind fields + per-write-tool arg checks (id exists / enum / typed / derived) + log "looked_up" + message provenance + small set of derived values. Which derived values go in O up front vs added by step 3 is open.
