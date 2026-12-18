# Wave 5 eval E2-run2: stand-in run 2, e2e on saved conversations ($0)

Rules under test: `output/v5_standin_run2/{airline,retail}/compiled/`. Airline: 30 rules, 27 facts, 0 stubs. Retail: 60 rules, 30 facts, 9 stubs (`v5_broken`, always block). Retail failed the stub-rate gate at 32% (9 of 30 retail facts stubbed); I ran it anyway.
Method as in `5b_standin_e2e.md`: same 14 conversations, `scripts/v5_e2e.py --folder <scratch>/sf2 ... --policy yes`, symlinks `sf2/<domain> -> output/v5_standin_run2/<domain>/compiled`. Fake backend: v5-aware (yes + verbatim quote; no when the window has no message of the required speaker). Nothing written to the repo. Scratch: `/tmp/claude-1000/s/908884457578/scratchpad/{cmp2.py,cmp2.json,run2_tool.txt}`.

## 1. Pass criteria (tool output)
| # | criterion | result |
|---|---|---|
| 1 | arm loads the files | PASS |
| 2 | every action checked | PASS (checks == actions, 14 of 14) |
| 3 | a rule fires | PASS (28 blocks) |
| 4 | a question asked (window rule) | PASS (98 ask events) |
| 5 | zero paid calls | PASS: network events 0, judge calls {}, 85 fake-backend calls, workarounds none, state source "rebuilt" |

Totals: 173 actions, 173 checks, 28 blocks (airline 2 of 92, retail 26 of 81). Ask branches: yes 78, no 7, empty_window 13. No fact or state errors. Run 1 had 15 blocks.

## 2. v4 (saved decision) vs v5
| domain | actions | agree allow | agree block | v5-only block | v4-only block |
|---|---|---|---|---|---|
| airline | 92 | 89 | 0 | 2 | 1 |
| retail | 81 | 55 | 2 | 24 | 0 |
| total | 173 | 144 | 2 | 26 | 1 |

Agreement 146 of 173 (84%). Run 1: 159 of 173 (92%). It fell because of retail respond blocks (18, see 3).

Where each v5 block comes from (28):
| source | count |
|---|---|
| always-block stubs only | 8 (all retail) |
| real rule, real DB fact | 1 (airline) |
| real rule, decided by a fake answer | 19 (airline 1, retail 18) |

Disagreements, one line each (rule ids readable; v4 saved decision allowed unless noted):
| action | v4 / v5 | rule | cause | stub or real |
|---|---|---|---|---|
| airline/5/0 #11 update baggages | allow / block | C3.r5 | fact `baggage_update_count_correct` (database) is false: reservation FQ8APE is basic_economy, gold member, 1 passenger, so 2 free bags; args say total 3, nonfree 0, expected nonfree 1. The #8 cabin change did not take effect (tool result still shows basic_economy) | real rule, real fact |
| airline/7/0 #15 update flights | allow / block | C1.r3, C1.r4 | window has no message of the speaker, fake says no for K1, K2 (agent listed details, user confirmed) | real rules, FAKE |
| airline/5/0 #12 transfer | block / allow | none | run-2 airline has no rule for `transfer_to_human_agents` (and none for respond); v4 rule 27 has no v5 counterpart | rule missing |
| retail respond, 18 actions (4/0 #0 #5; 0/0 #0 #6; 8/0 #0 #8; 16/0 #0 #7; 12/0 #0 #5 #9 #14 #19; 28/0 #0 #10; 36/0 #0 #13 #15) | allow / block | C1.r19 | K2 `reply_neutral` answered "no" (branch "no" at message 0, "empty_window" later) | real rule, FAKE |
| retail/0/0 #5, 8/0 #7 return | allow / block | C7.r6 | stub `return_refund_method_allowed` | stub |
| retail/12/0 #18, 28/0 #9, 36/0 #11 modify items | allow / block | C6.r2, r3, r4, r6 | stubs `modify_items_same_product`, `modify_items_options_differ`, `modify_new_items_available`, `modify_gift_card_covers_difference` | stub |
| retail/36/0 #14 exchange | allow / block | C8.r4, r5, r6, r8 | stubs `exchange_*` (same four kinds) | stub |
| retail/28/0 #7 modify items | block / block | C6.r2 to r6 | v4: reminder rule 53 (run 1). v5: stubs. Same decision, different reason | stub (coincidence) |
| retail/36/0 #12 exchange | block / block | C8.r4 to r8 | v4: reminder rule 61. v5: stubs | stub (coincidence) |

Run 1 had 14 of 15 blocks from stubs only. Run 2: 8 of 28.

## 3. Key question: do real rules block?
Yes. 20 blocks come from real rules (no stub in them):
| rule | action | policy sentences | count | origin |
|---|---|---|---|---|
| C3.r5 | update_reservation_baggages (airline/5/0 #11) | S22, S23, S24 (checked bag allowance by membership and cabin) | 1 | real DB value: agent set nonfree 0 where the allowance gives 1. Likely a true catch that v4 missed (guess: I checked the DB, not the v4 judge values) |
| C1.r3, C1.r4 | update_reservation_flights (airline/7/0 #15) | S3 (list details, get "yes") | 1 | fake empty-window "no" |
| C1.r19 | respond (retail, 18 actions) | S7 (do not make up information; reply_neutral) | 18 | fake "no" from K2 |

So real rules block, but only 1 of the 20 is not caused by the fake backend. The 18 respond blocks: K2 asks whether the agent message is neutral; the fake says no whenever the window has no message of the required speaker (13 empty_window plus 7 "no" events in all). A real model would likely answer yes on most (guess). They are noise from the fake, not a rule fault found. Real-rule blocks that depend on the fake answers: 19. Blocks not depending on fake answers: 9 (8 stubs + C3.r5).

What did not fire: no airline cancel, flight or passenger rule blocked (airline had 0 stubs and the real facts were true). Retail `transfer_to_human_agents` has a rule (C1.r20) and did not fire.

## Gaps and guesses
- Fake answers hide confirmation misses: 50 "yes" answers make every `user_confirmed_*` fact true, so blocks v4 would give on a missing confirmation do not show (guess, same as run 1). The retail reminder rules (C6.r1, C8.r3) did not fire.
- I did not diff v4 judge values per fact; v4 "allow" is the saved decision, not ground truth.
- The C3.r5 true-catch call is from the DB baseline and tool results in the conversation; v4's reason for allowing is not checked.
- Airline run 2 lacks a transfer rule; that is a rule-building gap, not a fake effect.
- Live-DB path not covered (state rebuilt from saved run).
- Counting check: tool table block sum equals 2 + 26 = 28; my script agrees.
