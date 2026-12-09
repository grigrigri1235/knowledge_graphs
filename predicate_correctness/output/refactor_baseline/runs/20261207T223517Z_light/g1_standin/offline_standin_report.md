# Tracker v4: the v4 guard offline on the 200 development conversations (standin)

> **Development check, not a result.** In-sample: the facts and questions were designed on these conversations.

Written by `tracker/scoring/offline/v4_offline_eval.py` on 2026-12-07 22:39 UTC. Run `v4dev_standin_20261207T223757Z`; judge calls refused 0; network events 0; missing answers 0; guard errors 0.

| count | n |
|---|---|
| asks | 0 |
| checks | 2,164 |
| frozen blocks | 40 |
| main blocks | 32 |
| main fact errors | 0 |
| main message fallbacks | 0 |
| main state errors | 0 |
| saved blocks | 32 |
| v4 escapes | 0 |
| v4 fast path (K1 plain yes by code) | 80 |
| v4 re-asks | 0 |
| v4 tiny blocks | 20 |
| v4 unclear allowed | 0 |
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
| exchange_delivered_order_items | 3 |
| modify_pending_order_items | 9 |
| respond | 2 |
| transfer_to_human_agents | 9 |
| update_reservation_baggages | 4 |
| update_reservation_flights | 4 |

## Decision audit by outcome (write checks, p4 buckets; τ-bench's labels)

| bucket | saved | frozen | v4 |
|---|---|---|---|
| too strict | 0 | 2 | 2 |
| delayed | 16 | 16 | 14 |
| unclear: done before | 0 | 0 | 1 |
| unclear: near block | 4 | 4 | 3 |
| unclear: other block | 1 | 1 | 1 |
| block, tool refuses | 0 | 0 | 0 |
| right allow | 191 | 189 | 190 |
| unclear: near allow | 18 | 18 | 19 |
| allowed unwanted | 6 | 6 | 6 |
| allow, tool refuses | 5 | 5 | 5 |

Changed decisions (v4 vs saved) by class: good 2, suspect 2, undecided 2

Rows: `output/refactor_baseline/runs/20261207T223517Z_light/g1_standin/offline_standin_rows.jsonl` (sha256 `c59687f9eaa527075f37d06745fc0f3edb8def44647188a225379a1ce40a787b`), 2164 rows; 105.8 s wall, 4 workers.
