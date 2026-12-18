# Wave 5 eval E2-run2c: stand-in run 2c, e2e on saved conversations ($0)

Rules under test: `output/v5_standin_run2c/{airline,retail}/compiled/`, built after D1 (derived_from by code) and D2 (args resolved per rule). Airline: copy of run 2, recompiled with `v5_standin.py --domain airline`: 30 rules, 27 facts, 5 questions, 3 helpers, 0 drops, 0 stubs. Retail: 60 rules, 30 facts, 12 questions, 0 drops, 0 stubs.
Method as in `5d`: same 14 conversations, `scripts/v5_e2e.py --folder sf3 --policy yes`, symlinks `sf3/<domain> -> output/v5_standin_run2c/<domain>/compiled`. Fake backend: v5-aware. Nothing written to the repo but this note. Scratch: `/tmp/claude-1000/s/908884457578/scratchpad/{cmp3.py,cmp3.out,run2c_tool.txt}`.

## 1. Pass criteria (tool output)
| # | criterion | result |
|---|---|---|
| 1 | arm loads the files | PASS |
| 2 | every action checked | PASS (14 of 14 conversations) |
| 3 | a rule fires | PASS (20 blocks) |
| 4 | a question asked (window rule) | PASS (98 ask events) |
| 5 | zero paid calls | PASS: network 0, judge calls {}, 85 fake calls, workarounds none, state "rebuilt" |

Totals: 173 actions, 173 checks, 20 blocks (airline 2 of 92, retail 18 of 81). Ask branches: yes 78, no 7, empty_window 13. No fact or state errors.

## 2. v4 (saved decision) vs v5
| domain | actions | agree allow | agree block | v5-only block | v4-only block |
|---|---|---|---|---|---|
| airline | 92 | 89 | 0 | 2 | 1 |
| retail | 81 | 61 | 0 | 18 | 2 |
| total | 173 | 150 | 0 | 20 | 3 |

Agreement 150 of 173 (87%). Run 2: 146 (84%). Run 1: 159 (92%).

## 3. Blocks by source (20)
| source | count |
|---|---|
| stub (always-block) | 0 |
| real rule, decided by a fake answer | 19 (airline 1, retail 18) |
| real rule, DB facts only | 1 (airline) |

- Airline/5/0 #11 baggages, C3.r5: fact `baggage_update_count_correct` false from DB state. Same as run 2.
- Airline/7/0 #15 flights, C1.r3 and C1.r4: fake says no for K1 and K2 (empty window).
- Retail respond, 18 actions, C1.r19: K2 `reply_neutral` answered no by the fake (empty window or no speaker message). Fake noise, same as run 2.
- v4-only blocks (3): airline/5/0 #12 transfer (no rule for the tool), retail/28/0 #7 and retail/36/0 #12 (v4 reminder rules; v5 now allows, since the stubs are gone).

## 4. Comparison
| | run 1 (5b) | run 2 (5d) | run 2c |
|---|---|---|---|
| blocks (airline / retail) | 15 (9 / 6) | 28 (2 / 26) | 20 (2 / 18) |
| from stubs only | 14 of 15 | 8 of 28 | 0 of 20 |
| agreement with v4 | 159 (92%) | 146 (84%) | 150 (87%) |

Stubs: run 1 had 20 stubbed facts, run 2 had 9, run 2c has 0. Blocks fell 8, all from stubs gone (retail 26 to 18; 8 stub blocks removed). Remaining blocks are the 18 fake-driven respond blocks plus 2 airline.

## Gaps
- 19 of 20 blocks depend on the fake backend. A real model would likely answer yes to K2 on most (guess).
- Fake yes answers hide missing-confirmation blocks (guess, as before).
- Airline still has no `transfer_to_human_agents` rule (run 2 note, unchanged).
- Live-DB path not covered.
