# Tracker v4: the v4 guard offline on the 200 development conversations (fake, policy unclear)

> **Development check, not a result.** In-sample: the facts and questions were designed on these conversations.

Written by `tracker/scoring/offline/v4_offline_eval.py` on 2026-12-07 23:10 UTC. Run `v4dev_fake_unclear_20261207T230934Z`; judge calls refused 0; network events 0; missing answers 0; guard errors 0.

| count | n |
|---|---|
| asks | 5,935 |
| checks | 2,164 |
| frozen blocks | 40 |
| main blocks | 441 |
| main fact errors | 0 |
| main message fallbacks | 0 |
| main state errors | 0 |
| main vs stand-in decisions differ | 427 |
| saved blocks | 32 |
| stand-in blocks | 32 |
| stand-in state errors | 0 |
| v4 escapes | 0 |
| v4 fast path (K1 plain yes by code) | 80 |
| v4 re-asks | 2,940 |
| v4 tiny blocks | 215 |
| v4 unclear allowed | 110 |
| write checks | 241 |

## Missing lines named at the main arm's blocks (by line kind)

| line | n |
|---|---|
| cancel reason | 9 |
| payment method | 3 |
| payment method for the price difference | 1 |
| checked bags | 1 |

## Blocks by tool (main arm)

| tool | blocks |
|---|---|
| book_reservation | 8 |
| cancel_pending_order | 24 |
| cancel_reservation | 11 |
| exchange_delivered_order_items | 24 |
| modify_pending_order_address | 8 |
| modify_pending_order_items | 52 |
| modify_pending_order_payment | 5 |
| respond | 226 |
| return_delivered_order_items | 22 |
| update_reservation_baggages | 14 |
| update_reservation_flights | 41 |
| update_reservation_passengers | 6 |

## Decision audit by outcome (write checks, p4 buckets; τ-bench's labels)

| bucket | saved | frozen | v4 |
|---|---|---|---|
| too strict | 0 | 2 | 155 |
| delayed | 16 | 16 | 21 |
| unclear: done before | 0 | 0 | 8 |
| unclear: near block | 4 | 4 | 19 |
| unclear: other block | 1 | 1 | 7 |
| block, tool refuses | 0 | 0 | 5 |
| right allow | 191 | 189 | 23 |
| unclear: near allow | 18 | 18 | 3 |
| allowed unwanted | 6 | 6 | 0 |
| allow, tool refuses | 5 | 5 | 0 |

Changed decisions (v4 vs saved) by class: suspect 71, undecided 356

Rows: `output/refactor_baseline/runs/20261207T230523Z_full/g1_fake_unclear/offline_fake_unclear_rows.jsonl` (sha256 `87470a86bb759276ca941a000ba3f263bee2203095be8ef15f0804905e5454d5`), 2164 rows; 67.6 s wall, 4 workers.
