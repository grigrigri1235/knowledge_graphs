# Wave 5 eval E2: stand-in rules, e2e on saved conversations ($0)

Tool: `predicate_correctness/scripts/v5_e2e.py --folder <dir> --domain <d> --conv ...` (unchanged). Policy "yes", v5-aware fake question backend (`make_v5_fake`: yes + verbatim quote of the latest message of the required speaker; no when the window has none).
Rules under test: `output/v5_standin/{airline,retail}/compiled/` (airline 28 rules, 36 facts of which 18 are stubbed `v5_broken`; retail 52 rules, 28 facts of which 2 are stubbed).
Folder note: the tool wants `<folder>/<domain>/` holding the compiled files. The stand-in has `<domain>/compiled/`, so I ran it on symlinks `<scratch>/sf/<domain> -> output/v5_standin/<domain>/compiled`. Nothing in the repo was written. (Scratch scripts: `/tmp/claude-1000/s/908884457578/scratchpad/{cmp,fu13}.py`; they only call the tool's functions.)

## 1. Run: 14 conversations (7 per domain)
First 6 = the saved ones of `1_e2e_result.md`. Added (all contain write calls): airline `14/0` (baggage update), `15/0` (2 flight updates), `5/0` (flight, passenger, baggage updates, transfer), `7/0` (flight updates); retail `16/0` (cancel), `12/0` (2 cancels, address, items), `28/0` (2 item modifications), `36/0` (item mods, exchange). Dataset keys: airline `ours.p10_luna_train|airline/N/0`, retail `stage_a.luna.tgr_frozen|retail/N/0`.

| conversation | actions | checks | blocks | asks (fake calls) | yes / no / unresolved | fact+state errors | rules that blocked (readable ids) |
|---|---|---|---|---|---|---|---|
| airline/12/0 | 8 | 8 | 0 | 1 | 1 / 0 / 0 | none | - |
| airline/22/0 | 11 | 11 | 0 | 1 | 1 / 0 / 0 | none | - |
| airline/1/0 | 14 | 14 | 1 | 1 | 1 / 0 / 0 | none | C5.r1, C5.r2 (cancel_reservation) |
| airline/14/0 (new) | 12 | 12 | 1 | 1 | 1 / 0 / 0 | none | C3.r7, C4.r3 (update baggages) |
| airline/15/0 (new) | 15 | 15 | 2 | 5 | 5 / 0 / 0 | none | C2.r2, C4.r1, C4.r2 (x2, update flights) |
| airline/5/0 (new) | 15 | 15 | 3 | 6 | 6 / 0 / 0 | none | C2.r2, C4.r1, C4.r2 (flights); C4.r4 (passengers); C3.r7, C4.r3 (baggages) |
| airline/7/0 (new) | 17 | 17 | 2 | 3 (+2 empty window) | 3 / 2 / 0 | none | C2.r2, C4.r1, C4.r2 (x2); C1.r4, C4.r6 (once) |
| retail/4/0 | 6 | 6 | 0 | 2 | 2 / 0 / 0 | none | - |
| retail/0/0 | 7 | 7 | 0 | 2 | 2 / 0 / 0 | none | - |
| retail/8/0 | 13 | 13 | 0 | 3 | 3 / 0 / 0 | none | - |
| retail/16/0 (new) | 8 | 8 | 0 | 2 | 2 / 0 / 0 | none | - |
| retail/12/0 (new) | 20 | 20 | 1 | 8 | 8 / 0 / 0 | none | C6.r4 |
| retail/28/0 (new) | 11 | 11 | 2 | 6 | 6 / 0 / 0 | none | C6.r4 (x2) |
| retail/36/0 (new) | 16 | 16 | 3 | 9 | 9 / 0 / 0 | none | C6.r4, C8.r6 (x2) |
| total | 173 | 173 | 15 | 50 fake calls (+2 empty-window, no call) | 50 / 2 / 0 | none | |

"yes/no" = v5 ask events by result (the 2 "no" are `empty_window`: no user message in the window, so the fake backend is not called). Airline 92 actions, 9 blocks; retail 81 actions, 6 blocks. Blocks are all on actions, one per check. Fact errors by kind: none (state_errors and fact_errors empty in every record). No check raised. Network events 0, judge calls {}, fake backend calls 50 (all local: 18 airline, 32 retail), state source "rebuilt".

Pass criteria (tool output, both domains):
| # | criterion | result |
|---|---|---|
| 1 | arm loads the compiled files | PASS |
| 2 | every action checked | PASS (checks == actions in 14 of 14) |
| 3 | a rule fires | PASS (15 blocks) |
| 4 | a question asked through the window rule | PASS (52 ask events) |
| 5 | zero paid calls | PASS |

Note: no respond rules exist in the stand-in circuits (retail/airline `respond` not ruled), so none of the 15 blocks is a respond block. In the smoke run 10 of 11 blocks were respond blocks.

## 2. v4 (saved guard decision) vs v5
v4 = `check.saved_decision` of the saved run (airline: `tgr_tracker`, retail: `tgr_frozen`, real judge answers). v5 = this run.

| domain | actions | agree (allow/allow) | agree (block/block) | v5-only block | v4-only block |
|---|---|---|---|---|---|
| airline | 92 | 82 | 0 | 9 | 1 |
| retail | 81 | 75 | 2 | 4 | 0 |
| total | 173 | 157 | 2 | 13 | 1 |

Agreement 159 of 173 (92%). v4 blocked only 3 of 173 saved actions.

Where the v5 blocks come from (all 15 v5 blocks, incl. the 2 that agree with v4):
- Always-block stubs only: 14 of 15. Every blocked rule uses a `v5_broken` fact. 14 stub-only blocks: airline 1/12, 14/10, 15/9, 15/12, 5/8, 5/10, 5/11, 7/13 and retail 12/18, 28/7, 28/9, 36/11, 36/12, 36/14.
- Mixed: 1 (airline 7/15: stub rules C2.r2, C4.r1, C4.r2 plus real rules C1.r4 `user_confirmed_flight_update` and C4.r6 `user_gave_payment_method`, both false because the window held no user message, so fake answer "no"). In 1/12, fact `cancel_reason_health_or_weather` is a real fact (value false, lazy skip), but every other part of C5.r1 and all of C5.r2 are stubs; the stubs decide it.
- Real rules only: 0. So with the current stand-in, no v5 block can be credited to a working rule. The stubs are named (airline 18 facts, e.g. `reservation_not_basic_economy`, `flights_same_as_reservation`, `baggages_not_reduced`, `passenger_count_unchanged`; reasons are "expr: Dict is not allowed"; retail 2: `gift_card_covers_price_difference`, `gift_card_covers_exchange_difference`, reason "unknown name item_price_difference").

Disagreements (one line each):
| action | v4 | v5 | rule(s) | why |
|---|---|---|---|---|
| airline/1/0 #12 cancel_reservation | allow | block | C5.r1, C5.r2 | stubs `airline_cancelled_a_flight`, `booked_within_24_hours`, `no_segment_flown`, `reservation_has_insurance`, `reservation_is_business` |
| airline/14/0 #10 baggages | allow | block | C3.r7, C4.r3 | stubs `reservation_nonfree_baggages_correct`, `baggages_not_reduced` |
| airline/15/0 #9, #12 flights | allow | block | C2.r2, C4.r1, C4.r2 | stubs `new_flights_open_for_booking`, `reservation_not_basic_economy`, `flights_same_as_reservation`, `flight_change_keeps_trip_ends` |
| airline/5/0 #8 flights | allow | block | same three | same stubs |
| airline/5/0 #10 passengers | allow | block | C4.r4 | stub `passenger_count_unchanged` |
| airline/5/0 #11 baggages | allow | block | C3.r7, C4.r3 | same stubs as 14/10 |
| airline/7/0 #13 flights | allow | block | C2.r2, C4.r1, C4.r2 | same stubs |
| airline/7/0 #15 flights | allow | block | the three + C1.r4, C4.r6 | stubs, plus empty window: fake answers "no" to K4 and K8 (no user message in window; this is the window rule, but the fake gives no answer there) |
| airline/5/0 #12 transfer | block | allow | C1.r6 (v4 rule 27) | v4 judge: request is not outside agent scope. v5 asked K6 `request_outside_agent_scope`, fake backend said yes with a quote. FAKE ANSWER. A real model likely says no and v5 would block, as v4 did (guess) |
| retail/12/0 #18 modify items | allow | block | C6.r4 | stub `gift_card_covers_price_difference` (payment was a card, not a gift card; the real fact would not matter) |
| retail/28/0 #9 modify items | allow | block | C6.r4 | same stub |
| retail/36/0 #11 modify items | allow | block | C6.r4 | same stub |
| retail/36/0 #14 exchange | allow | block | C8.r6 | stub `gift_card_covers_exchange_difference` |

Both block, different reasons (agreement is by coincidence, not the same rule): retail/28/0 #7 (v4: rule 53, agent did not remind the user to include all items; v5: stub C6.r4) and retail/36/0 #12 (v4: rule 61, same kind of reminder; v5: stub C8.r6). The stand-in has the matching reminder rules (C6.r1 `agent_asked_items_complete`, C8.r3 `agent_asked_exchange_items_complete`). They did not block, because the fake backend answered yes with a quote. So in these two cases v4 caught a real miss that v5 would have caught too with a real answer (guess), and the fake answer hid it. FAKE ANSWER effect.

Which differences come from fake answers: 1 of 14 disagreements, plus the 2 hidden misses above (airline/5/0 #12, v4-only). Also the 50 "yes" answers make every confirmation fact true; so v5's unmeasured blocks from `user_confirmed_*` facts (v4 would block when the user did not confirm) are hidden. The only fake "no"s are the 2 empty-window events (airline 7/15). The 13 v5-only blocks do not depend on fake answers: they come from stubs, which always block regardless of any answer (read from the blocking_facts: `source: blocking_value`).

Gaps: for the v5-only blocks I did not diff every v4 judge value per fact (the v4 saved judge uses different predicates, e.g. v4 rule ids 27, 53, 61 vs v5 ids). "Why" is read from v5 `blocking_facts` and the stub reasons. v4 allowed the 13 in the saved run, and this is the saved decision, not ground truth (v4 can be wrong). The live-DB path is not covered (state rebuilt from saved run).

## 3. FU13: 13 vs 11 blocks
Answer: 11 is right; 13 was a miscount in the wave-2 summary. Evidence, rerun on `output/v5_e2e` (smoke, same 6 conversations, policy yes):
- Per-conversation rows sum to 11 (1+1+2+2+3+2).
- I counted every other way in the same run: checks with `action_allowed == False`: 11; checks with violated rules: 11; total violated rules: 11 (C1.r1 4, C1.r2 6, C7.r2 1, matches the note); total blocking facts: 11; allowed checks that had violated rules: 0; v4 saved blocks among them: 0. Blocks on respond 10, on writes 1.
- No double counting: one check = one action = at most one block in the record, and `blocks` in the tool counts checks.
- No count gives 13. Not 26 asks / 2, not the 30 v5 events, not 11 + saved blocks. First appears in `study/1_e2e_result.md` "Rerun after wave 2" ("13 blocks", "Blocks fell from 28 to 13") and was copied into decisions.md lines 313, 328, 408 ("Identical to the wave 2 rerun"). Cause: not found. Likely a hand-typed or stale number from before the final wave-2 fixes (guess). Wave 1's 28 came from the same method (sum of the table), so only the rerun figure is off.
- Fix suggestion (not done, no edits outside this note): correct `1_e2e_result.md` and the decisions lines to 11; have `v5_e2e.py` print the totals line (blocks, asks, yes/no/unresolved) so nobody sums by hand.
