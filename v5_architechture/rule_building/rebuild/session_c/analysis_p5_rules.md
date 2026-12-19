# A3: rule listing diff, part 3 vs run 3

Sources: `compiled/rule_set.json`, `facts.json`, `questions.json`, `summary.json` of both builds. Stage1 C5 answer for run 3. Ids are the rule `id` field (build-wide number). Part 3 = `v5_rebuild_standin`, run 3 = `v5_rebuild_standin_p4`.

## Table

| Rule (by meaning) | Action | Part 3 id | Run 3 id | Sentences | Change |
|---|---|---|---|---|---|
| User said yes to listed details | book_reservation | 1 | 1 | S3 | same (fact renamed `user_confirmed_action_yes`; K1 second text reworded) |
| same | update_reservation_flights | 2 | 3 | S3 | same |
| same | update_reservation_baggages | 3 | 2 | S3 | same |
| same | update_reservation_passengers | 4 | 4 | S3 | same |
| Transfer only if request outside agent tools | transfer_to_human_agents | 5 | 5 | S8 | changed condition: `request_outside_agent_scope` → `request_outside_agent_tools`. K2 now has key_args `transfer_to_human_agents__summary`, quote_from `either` (was `user`) |
| All booked flights available | book_reservation | 6 | 6 | S12-14 | same |
| same | update_reservation_flights | 7 | 7 | S12-14 | same |
| At most 5 passengers | book_reservation | 8 | 8 | S16 | same |
| Passenger details complete (name, DOB) | book_reservation | 9 | — | S17 | **dropped** (S17 now `no_rule`) |
| Payment mix limits (1 cert, 1 card, 3 gift) | book_reservation | 10 | 9 | S19 | same |
| Payment methods in profile | book_reservation | 11 | 10 | S21 | same |
| Paid bags = total minus free | book_reservation | 12 | 11 | S22-25 | same |
| Agent asked about insurance | book_reservation | 13 | 12 | S26 | same (K3 reworded) |
| Paid bags = total minus free | update_reservation_baggages | 14 | — | S22-25 | **dropped** |
| Basic economy cannot change flights | update_reservation_flights | 15 | 13 | S28, S32 | same |
| Origin, destination, trip type unchanged | update_reservation_flights | 16 | 14 | S29 | same |
| Refund method gift/credit card | update_reservation_flights | 17 | 15 | S39 | same |
| Bags not removed | update_reservation_baggages | 18 | 16 | S35 | same |
| Passenger count unchanged | update_reservation_passengers | 19 | 17 | S37 (+S38 in part 3) | changed: S38 no longer cited |
| User gave a cancel reason | cancel_reservation | 20 | — | S41 | **dropped** (S41 now `no_rule`) |
| Cancel allowed: within 24h OR airline cancelled OR fare allows | cancel_reservation | 21 | 18 | S42-44 (+S45 in run 3) | **changed condition**. Part 3: `cancel_within_24h` (question K5) OR `airline_cancelled_flight` OR `fare_allows_cancel` (business or insurance=yes in DB). Run 3: `cancel_booked_within_24h` (DB code) OR `cancel_airline_cancelled_flight` OR `cancel_cabin_is_business` OR (`cancel_has_insurance` AND `cancel_reason_meets_insurance_condition` K4). Insurance branch now needs a health or weather reason |
| Whole trip, no used segment | cancel_reservation | 22 | 19 | S46, S47 | same (condition renamed `cancel_no_segment_flown`, same DB code) |
| Certificate: eligible user | send_certificate | 23 | 20 | S49, S50, S52 | same |
| Certificate: amount ok | send_certificate | 25 | 21 | S49, S50 | same |
| User complained and asked compensation | send_certificate | 24 | 22 | S51 | same (K6 → K5, wording `complained_and_asked`) |

## Answers

**1. Fix 1 (24 h cancel).** Yes. Run 3 rule 18 uses fact `cancel_booked_within_24h`. Its only part is source `database`, no question: `hours_since(db('reservation', args['reservation_id'])['created_at']) <= 24`. Part 3 used question K5 (`cancel_within_24h`, asked of the chat). K5 is gone from run 3.

**2. Fix 2 (transfer, S46/S47).** No rule carries S46 or S47 as an exception or allow branch for `transfer_to_human_agents`. Rule 5 cites S8 only, with the single condition `request_outside_agent_tools`. It has no OR branch. The stage1 C5 answer shows S46 and S47 only on the cancel rule (`exception_of: null`). They sit in cancel rule 19 (`cancel_no_segment_flown`), same as part 3 rule 22. Circuit for transfer is `["5"]` in both builds. The stage-2 fold path for transfer exceptions had no input to fold. Fix 2b/2c show up elsewhere: K2 got `key_args` and `quote_from: either`.

**3. Fix 3 (wider window).** Window settings are not stored in compiled output. Only `quote_from` is. The window is picked at replay time.
- Agent-quoted questions (get `widen`, W2): K3 `agent_offered_insurance` only. Same in part 3 (K3 was already `agent`) but part 3 had no widen code.
- Changed: K2 `user` → `either`. K2 is a record-free pending write (transfer), so it gets the `wide_chat` window (fix 2c). Not W2.
- Replay evidence (run 3 checks.jsonl, `window_type`): `wide_agent` on K3 at 19#7 s26 (yes) and 8#12 s24 (no). `wide_chat` on K2 at 11 transfer checks (6#0, 4#1, 21#2, 36#3, 26#4, 29#5, 4#8, 8#9, 6#10, 19#11, 26#13). Part 3 K2 checks show `generic_v5`.

**4. S8 and uncited sentences.** S8 transfer rule kept (rule 5, S8, condition reworded, still `on_unclear: allow`).

| Chunk | Part 3 uncited | Run 3 uncited | Diff |
|---|---|---|---|
| C1 | S1 S2 S4 S5 S6 S7 | same | none |
| C2 | S9 S10 S11 | same | none |
| C3 | S15 S18 S20 | S15 S17 S18 S20 | +S17 |
| C4 | S27 S30 S31 S33 S34 S36 S40 | + S38 | +S38 |
| C5 | S45 S48 | S41 S48 | S45 now cited, S41 now uncited |

Net: 15 → 17 uncited. S17, S38, S41 lost coverage. S45 gained.

**5. Counts.**

| | Part 3 | Run 3 |
|---|---|---|
| Rules | 25 | 22 |
| Stubs | 0 | 0 |
| Dropped rules / helpers (summary field) | none | none |
| Lost sentences | none | none |
| Unchecked reads | 5 | 4 |

The `dropped_rules` field is empty in both. The three rules missing in run 3 (old 9, 14, 20) are not "dropped" by the build check. They are rules the stage1 model did not write. Old rule 14 (baggage update fee) was simply not emitted again. Old 9 and 20 left S17 and S41 as `no_rule`.

## Summary
- 25 → 22 rules, 0 stubs. Missing in run 3: passenger details (S17), baggage-update fee (S22-25), cancel reason (S41).
- Cancel rule now uses `hours_since(created_at) <= 24` in DB code. It adds a business-cabin and insurance-plus-health/weather branch.
- Transfer rule 5 kept (S8 only). S46/S47 are not on it. Widen applies to K3 only (`wide_agent`). K2 got `wide_chat`.
