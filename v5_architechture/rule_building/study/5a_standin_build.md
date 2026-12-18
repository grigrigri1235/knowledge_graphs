# 5a: stand-in build eval (airline, retail), wave 5

Inputs: predicate_correctness/output/v5_standin/{airline,retail}/. Read-only eval. Stand-in = a scripted backend, not a paid LLM.

## 1. Tags (compare_tags.py)

| domain | tools | agree | write tagged read (dangerous) | read tagged write (over-block) |
|---|---|---|---|---|
| airline | 14 | 13 | 0 | 1 |
| retail | 16 | 15 | 0 | 1 |

Only disagreement, both domains: `transfer_to_human_agents`. v4 changes_db=False. Stand-in tag = write, "unknown effect" (fail closed, effect not decided). Direction: read tagged write = over-block. Both domains have a rule on it (airline C1.r6, retail C1.transfer_scope; condition `request_outside_agent_scope`), so it is gated by a question, not blocked outright. Not dangerous.

Effect/target on the other writes:
- airline: book_reservation create/reservation; cancel_reservation, update_reservation_baggages/_flights/_passengers update/reservation (arg reservation_id); send_certificate update/user (arg user_id).
- retail: cancel_pending_order, exchange_delivered_order_items, modify_pending_order_address/_items/_payment, return_delivered_order_items update/order (order_id); modify_user_address update/user (user_id).
- v4's table only gives changes_db (bool), so effect/target cannot be checked against it. Gap: not compared with v4 effect/target (the script prints none). All write tools match v4 changes_db=True; all reads match False.
- Guess: send_certificate as "update user" is reasonable (certificate added to user payment methods); a "create" could also be argued. Not checked against tool description.

## 2. Stubs and drops

Mechanism: stage1.prune keeps a failing code item as a stub (broken=true); stage2_facts compiles the whole fact to `v5_broken(name)`, which always takes the blocking value (stage2_facts.py:321-330, 545-572). Rule stays. So a stubbed fact in an AND chain, or all branches of an OR, blocks the action always.

### Cause A: dict display `{}` in expression (airline, 18 stubs, all 18)
Every airline stub has the same problem text: "expr: Dict is not allowed". Stand-in wrote `(db('reservation', id) or {}).get('cabin')`-style guards in most items; the two nonfree_baggages items use a dict table (`{'regular': {...}}`) for the free-bag allowance; some use `.get(k, {})`.
- Fault: stand-in answer AND prompt gap. The validator is consistent with its own doc (tracker/facts/expr.py:10-18 allows only list/tuple displays). prompts/stage1.md:49 says "literals" and `x.get(k)` but never says dict displays are banned, and never says a missing object already gives the fact's if_missing value (expr.py "Result:" paragraph), so `or {}` is not needed. `x.get(k, {})` is also rejected (explicit default is allowed only if the default is itself allowed).
- Not a code bug. Repro: `expr.validate("(db('reservation','x') or {}).get('cabin') == 'business'")` -> ERR Dict is not allowed (at column 26). `db('reservation','x').get('cabin') == 'business'` validates.
- Retail uses no `or {}` (0 hits), so retail was clean on this. Prompt-only fix: add "no dict displays; do not guard None, a missing object gives if_missing; for lookup tables use a helper or a list index".
- 14 stubs are simple (e.g. reservation_is_business, reservation_has_insurance, baggages_not_reduced, passenger_count_unchanged, reservation_not_basic_economy). Those would compile once `or {}` is removed. 2 (nonfree_baggages) need a table: a helper or if-chain.

### Cause B: helper rejected for int literal above 10**6 (retail, 1 dropped helper + 2 stubs)
Helper `item_price_difference` used `big = 1000000000000` as sentinel. helpers.py:193 rejects int literals above MAX_LITERAL (10**6): "line 5: int literal above 1000000 is not allowed". Helper dropped (kind helper_item). Then the two items that call it fail with "unknown name 'item_price_difference'" and become stubs: gift_card_covers_price_difference (C6.r4), gift_card_covers_exchange_difference (C8.r6).
- Fault: stand-in answer plus prompt gap. prompts/stage1.md:50-61 lists helper rules but omits the MAX_LITERAL limit (helpers.py:16-17 has it). Validator correct (the limit blocks big loops/numbers by design; a sentinel could be float('inf') only if allowed; not checked).
- Repro: helper source with `big = 1000000000000` through helpers.py check (line 193).
- Cascade is by design (stage1.py prune: helper dropped, dependents fail). One root cause, 3 records.

### Cause C: wording warnings (retail, 3, not drops)
"second must be shorter than ask" on user_confirmed_return_delivered_order_items, request_outside_agent_scope (C1), user_confirmed_cancel_reason (C3). Part kept. Fault: stand-in answer (text length). Harmless to blocking.

### Always-block because of stubs
Airline (every write action ends up with at least one always-blocking rule; guard over-blocks all of them):
| action | blocked by rule(s) | stubs |
|---|---|---|
| book_reservation | C2.r1, C3.r5, C3.r6 | flights open, payments in profile, nonfree baggages |
| update_reservation_flights | C2.r2, C4.r2; C4.r1 (OR of 2 stubs) | new flights open, trip ends, not-basic-economy OR same flights |
| update_reservation_baggages | C3.r7, C4.r3 | nonfree baggages, baggages not reduced |
| update_reservation_passengers | C4.r4 | passenger count unchanged |
| cancel_reservation | C5.r2; C5.r1 (all branches stubbed; the insurance branch uses stubbed reservation_has_insurance) | no_segment_flown, 24h/cancelled/business/insurance |
| send_certificate | C6.r1, C6.r4 | eligible, amount ok (both branches) |
So the airline guard blocks every write until the stubs are fixed. Not usable for a guard run as is (guess: guard runs will show only blocks; the other eval agent should expect this).
Retail: modify_pending_order_items (C6.r4) and exchange_delivered_order_items (C8.r6) always block, for ALL payment methods, not only gift card (the stub is the whole fact). Other retail actions are unaffected.

## 3. Coverage

Chunk sentence citations (sentences cited by a rule vs sentences in chunk; "lost_sentences=0" only means no chunk was lost, stage1.py:535, not that every sentence has a rule):
| airline chunk | rules | sentences | cited |
|---|---|---|---|
| C1 policy | 6 | 8 | 2 |
| C2 domain basic | 2 | 6 | 2 |
| C3 book | 8 | 12 | 8 |
| C4 modify | 6 | 14 | 7 |
| C5 cancel | 2 | 8 | 5 |
| C6 refund | 4 | 4 | 4 |

| retail chunk | rules | sentences | cited |
|---|---|---|---|
| C1 policy | 19 | 10 | 5 |
| C2 domain basic | 8 | 13 | 3 |
| C3 cancel | 3 | 3 | 2 |
| C4 modify | 6 | 2 | 1 |
| C5 payment | 2 | 4 | 2 |
| C6 items | 4 | 7 | 5 |
| C7 return | 4 | 4 | 3 |
| C8 exchange | 6 | 8 | 6 |

(C4 retail 6 rules cite 1 sentence; C1 retail 19 rules cite 5, because per-action copies of the same rule are listed per action.)

Rules per action:
airline: book_reservation 9, update_reservation_flights 6, send_certificate 4, cancel_reservation 3, update_reservation_baggages 3, update_reservation_passengers 2, transfer_to_human_agents 1. No rule: calculate, get_reservation_details, get_user_details, list_all_airports, search_direct_flight, search_onestop_flight, think (all reads, fine; no auth rule in airline, matches policy text), respond.
retail: exchange 10, modify_items 10, modify_payment 7, return 7, cancel 6, modify_address 5, modify_user_address 2, one each on get_order_details, get_product_details, get_user_details, list_all_product_types (auth), transfer 1. No rule: calculate, find_user_id_by_email, find_user_id_by_name_zip, think, respond (fine).

Uncited sentences that may be real rules (guess, from reading the text; not in any rule):
- retail S33 "modify items can only be called once" (guardable with a log event; this is the most likely real miss), S5 one user per conversation, S23 collect all items before the call.
- airline S18/S34 same cabin all passengers/flights, S36 no insurance after booking, S20 certificate not refundable, S17/S15 required info.
- one-tool-call-at-a-time (airline S5, S6; retail S8, S9) and "no subjective comments" (S4, S7 retail): probably structural, not guardable here. Not checked how the guard treats them.
- all other uncited sentences are descriptions or outcomes (database format, refund timing). Fine.

Questions (key args):
| airline | key_args | retail | key_args |
|---|---|---|---|
| K1 | book user_id, flights.flight_number | K1 | cancel order_id, reason |
| K2 | cancel reservation_id | K2 | exchange order_id, new_item_ids |
| K3 | baggages reservation_id, total_baggages | K3 | modify_address order_id, address1 |
| K4 | flights reservation_id, flights.flight_number | K4 | modify_items order_id, new_item_ids |
| K5 | passengers reservation_id | K5 | modify_payment order_id, payment_method_id |
| K6 | none (request_outside_agent_scope) | K6 | modify_user_address user_id, address1 |
| K7 | book insurance | K7 | return order_id, item_ids |
| K8 | flights payment_id | K8 | none (request_outside_agent_scope) |
| K9 | cancel reservation_id | K9 | cancel reason |
| K10 | none (user_complained_about_flights) | K10 | modify_items order_id |
| K11 | none (user_asked_for_compensation) | K11 | modify_items payment_method_id |
| | | K12 | return payment_method_id |
| | | K13 | exchange order_id |
| | | K14 | exchange payment_method_id |
Questions with no key args are conversation-wide facts (scope, complaint, compensation): expected, not a bug.

## Not checked
- Whether the stand-in answers equal a real LLM's. The stub causes are about the stand-in's text; a real model may or may not write `or {}`.
- Effect/target vs tool descriptions; v4 effect/target.
- Compiled rule_table to confirm always-block per rule (derived from the stub mechanism and conditions, not from running the guard).
