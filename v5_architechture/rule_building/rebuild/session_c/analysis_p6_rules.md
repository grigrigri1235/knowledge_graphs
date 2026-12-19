# B2: run 4 rules (2026-12-19)

Part 3 = `v5_rebuild_standin` (25 rules), run 3 = `_p4` (22), run 4 = `_p5` (25). Ids are build-wide. Run 2 has no build dir here (only stage1 answers, R10), so the 4-run table has 3 columns for rules. Not checked: run 2.

## 1. Rule listing diff, run 3 vs run 4

| Rule (meaning) | Action | Run 3 id | Run 4 id | Sentences | Change |
|---|---|---|---|---|---|
| User said yes | book / update_flights / update_baggages / update_passengers | 1-4 | 1-4 | S3 | same; fact `user_confirmed_action_yes` -> `user_confirmed_update` |
| Outside agent tools (+ S47 branch) | transfer | 5 | 5 | S8 (+S47) | **changed.** `(request_outside_scope) OR (user_asks_cancel_reservation AND shown_reservation_has_used_segment)`, folded `C5.r3` |
| Booked flights available | book | 6 | 6 | S12-14 | same |
| same | update_flights | 7 | — | S12-14 | **dropped** |
| At most 5 passengers | book | 8 | 7 | S16 | same |
| Payment mix: 1 cert, 1 card, 3 gift | book | 9 (one rule) | 8, 9, 10 | S19 | **split in 3** |
| Payment methods in profile | book | 10 | 11 | S21 | same |
| Paid bags correct | book | 11 | 12 | S22-25 | same |
| Payment total correct (fares, bags, insurance) | book | — | 13 | S25, S26 | **new** |
| Insurance | book | 12 `agent_offered_insurance` | 14 `user_chose_insurance` | S26 | **changed meaning**: agent asked -> user chose |
| Basic economy no flight change | update_flights | 13 | 15 | S28, S32 | same (`reservation_not_basic_economy OR flights_unchanged`) |
| Origin/dest/trip unchanged | update_flights | 14 | 16 | S29 | same |
| Refund to gift/credit card | update_flights | 15 | 17 | S39 | same |
| Bags not removed | update_baggages | 16 | 18 | S35 | same |
| Passenger count unchanged | update_passengers | 17 | 19 | S37 | same |
| No transfer for passenger-count change | transfer | — | **20** | S37, S38 | **new** (C4.r6, `request_not_passenger_count_change`) |
| Cancel: 24h / airline / business / insured+reason | cancel | 18 | 21 | S42-44 (run 3 also S45) | same shape; S45 no longer cited |
| No used segment | cancel | 19 | 22 | S46, S47 | same |
| Certificate eligible | send_certificate | 20 | 23 | S49, S50, S52 | same |
| Certificate amount | send_certificate | 21 | 25 | S49, S50 | same |
| Complained and asked | send_certificate | 22 | 24 | S51 | same |

- Added in run 4: ids 9, 10 (split), 13, 20. Also S47 on rule 5.
- Dropped vs run 3: update_flights S12-14. Still dropped from part 3: S17 rule, S22-25 on update_baggages, S41 cancel reason.
- Rule 14 on book_reservation: `user_chose_insurance`, with rule 13 (`payment_total_correct`) also citing S26. Rule 12 in the replay's failing_rules is `nonfree_baggages_correct`.

## 2. R10 coverage diff and must-have list

Must-have = rules that decided a row in 0-14 (R10).

| Must-have | Part 3 | Run 3 | Run 4 |
|---|---|---|---|
| S3 confirm on the 4 write tools | yes (1-4) | yes (1-4) | yes (1-4) |
| S8 transfer | yes (5) | yes (5) | yes (5) |
| S26 insurance ask | yes (13, agent asked) | yes (12, agent asked) | **present, other meaning** (14 user chose; 13 total) |
| S42-44 cancel conditions | yes (21) | yes (18) | yes (21) |
| S46 no used segment | yes (22) | yes (19) | yes (22), plus S47 on transfer 5 |

All must-haves exist in run 4. The S26 rule no longer asks "did the agent offer". It asks "did the user choose". Rows decided by it (19#7 s26, 8#12 s24) are **not comparable** to run 3.

Sentence coverage (uncited, from summary.json):

| Build | Count | Uncited |
|---|---|---|
| Part 3 | 21 | S1 S2 S4-S7 S9-S11 S15 S18 S20 S27 S30 S31 S33 S34 S36 S40 S45 S48 |
| Run 3 | 23 | S1 S2 S4-S7 S9-S11 S15 S17 S18 S20 S27 S30 S31 S33 S34 S36 S38 S40 S41 S48 |
| Run 4 | 23 | S1 S2 S4-S7 S9-S11 S15 S17 S18 S20 S27 S30 S31 S33 S34 S36 S40 S41 S45 S48 |

Diff run 4 vs run 3: S38 now cited (transfer rule 20). S45 now uncited. Vs part 3: S17, S41 uncited; S45 uncited again.

Rules in part 3 / run 3 lacking in run 4:

| Rule | Lacking in |
|---|---|
| update_flights S12-14 | run 4 (run 3 had it, part 3 had it) |
| S17 passenger details | run 3, run 4 |
| update_baggages S22-25 | run 3, run 4 |
| S41 cancel reason | run 3, run 4 |
| `agent_offered_insurance` meaning | run 4 |

## 3. R9 §9c checks 1 and 4 (compiled output)

| # | Result | Evidence |
|---|---|---|
| 1 | **pass** | stage1_C5 answer r3: sentences [S47], `exception_of: "C1.r5"`, `exception_subtype: null`. Compiled rule 5 `folded: ["C5.r3"]`, cites S8+S47. |
| 4 | **pass** | Rule 5 (S8, transfer) present. |

## 4. Write-allow audit, run 4 (rows 0-14, transfers skipped)

Run 4 allowed 8 writes among checked calls. None was a run 3 block. No call changed block -> allow.

| conv/step | call | run 3 | run 4 | policy breach? | note |
|---|---|---|---|---|---|
| 6#0 s18 | update_flights | allow | allow | none found | K1 yes; cabin/flights changed, not basic economy |
| 4#1 s16 | update_flights | allow | allow | none found | cabin only (S32), basic-economy false but `flights_unchanged` true |
| 4#1 s18 | update_passengers | allow | allow | none | count same |
| 43#6 s8 | update_passengers | allow | allow | none found | count same |
| 8#9 s26 | cancel K1NW8N | allow | allow | none | `booked_within_24h` true (22.95 h), not flown |
| 6#10 s18 | update_flights | allow | allow | none found | not basic economy |
| 8#12 s22 | cancel K1NW8N | allow | allow | none | same as 8#9 |
| 6#10 s22 | update_flights | block | block | n/a | repeat call, unclear (A1) |

Same 7 allows as the run 3 audit (A2). Not re-read against transcripts; checked from run 4 facts and run 3 audit only.

New write blocks in run 4 (not allows, listed for the lead):
- 4#8 s18 update_flights, rule 2: K1 no (`generic_v5 mention`, no quote). Verdict not checked. Run 3 allowed.
- 19#7 s26 book_reservation, rule 12 `nonfree_baggages_correct`: failed. K3 quote "don't add travel insurance". Run 3 allowed. Verdict not checked.
- 8#12 s24 book_reservation: rules 12 and 14 fail, K3 no. Run 3 blocked on S26 too.

## Summary
- All 5 must-have rules exist in run 4, but S26 changed meaning (agent asked -> user chose), so 19#7 and 8#12 book rows are not comparable. update_flights S12-14 was dropped.
- §9c checks 1 and 4 pass. New transfer rule 20 (S37/S38) and book rules 9, 10, 13 added.
- Write-allow audit: 7 allows, all also allowed in run 3, no breach found. Two new write blocks (4#8 s18, 19#7 s26) are unjudged.
