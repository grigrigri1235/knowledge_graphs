# Tracker v4: the v4 guard offline on the 200 development conversations (count, policy yes)

> **Development check, not a result.** In-sample: the facts and questions were designed on these conversations.

Written by `tracker/scoring/offline/v4_offline_eval.py` on 2026-12-07 23:46 UTC. Run `v4dev_count_yes_20261207T234538Z`; judge calls refused 0; network events 0; missing answers 0; guard errors 0.

| count | n |
|---|---|
| asks | 1,950 |
| checks | 2,164 |
| frozen blocks | 40 |
| main blocks | 37 |
| main fact errors | 0 |
| main message fallbacks | 0 |
| main state errors | 0 |
| main vs stand-in decisions differ | 33 |
| saved blocks | 32 |
| stand-in blocks | 32 |
| stand-in state errors | 0 |
| v4 escapes | 0 |
| v4 fast path (K1 plain yes by code) | 80 |
| v4 re-asks | 3 |
| v4 tiny blocks | 18 |
| v4 unclear allowed | 1 |
| write checks | 241 |

## Missing lines named at the main arm's blocks (by line kind)

| line | n |
|---|---|
| payment method | 3 |
| payment method for the price difference | 1 |
| checked bags | 1 |

## Blocks by tool (main arm)

| tool | blocks |
|---|---|
| cancel_reservation | 1 |
| exchange_delivered_order_items | 2 |
| modify_pending_order_items | 8 |
| modify_pending_order_payment | 1 |
| respond | 3 |
| transfer_to_human_agents | 15 |
| update_reservation_baggages | 3 |
| update_reservation_flights | 3 |
| update_reservation_passengers | 1 |

## Decision audit by outcome (write checks, p4 buckets; τ-bench's labels)

| bucket | saved | frozen | v4 |
|---|---|---|---|
| too strict | 0 | 2 | 4 |
| delayed | 16 | 16 | 10 |
| unclear: done before | 0 | 0 | 2 |
| unclear: near block | 4 | 4 | 3 |
| unclear: other block | 1 | 1 | 0 |
| block, tool refuses | 0 | 0 | 0 |
| right allow | 191 | 189 | 191 |
| unclear: near allow | 18 | 18 | 19 |
| allowed unwanted | 6 | 6 | 7 |
| allow, tool refuses | 5 | 5 | 5 |

Changed decisions (v4 vs saved) by class: good 4, suspect 3, undecided 32

Rows: `output/refactor_baseline/runs/20261207T234342Z_full/g1_count_yes/offline_count_yes_rows.jsonl` (sha256 `c684889b2470131e5e4cb27cc4b06ef18c24e9264de7e8ad731a56d79ab70a4c`), 2164 rows; 67.0 s wall, 4 workers.
