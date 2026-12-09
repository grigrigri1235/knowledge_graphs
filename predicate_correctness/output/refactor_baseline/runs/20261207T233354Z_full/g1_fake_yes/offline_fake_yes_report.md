# Tracker v4: the v4 guard offline on the 200 development conversations (fake, policy yes)

> **Development check, not a result.** In-sample: the facts and questions were designed on these conversations.

Written by `tracker/scoring/offline/v4_offline_eval.py` on 2026-12-07 23:38 UTC. Run `v4dev_fake_yes_20261207T233657Z`; judge calls refused 0; network events 0; missing answers 0; guard errors 0.

| count | n |
|---|---|
| asks | 3,329 |
| checks | 2,164 |
| frozen blocks | 40 |
| main blocks | 262 |
| main fact errors | 0 |
| main message fallbacks | 0 |
| main state errors | 0 |
| main vs stand-in decisions differ | 278 |
| saved blocks | 32 |
| stand-in blocks | 32 |
| stand-in state errors | 0 |
| v4 escapes | 0 |
| v4 fast path (K1 plain yes by code) | 80 |
| v4 re-asks | 0 |
| v4 tiny blocks | 13 |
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
| book_reservation | 8 |
| cancel_reservation | 1 |
| find_user_id_by_email | 5 |
| find_user_id_by_name_zip | 6 |
| get_product_details | 11 |
| modify_pending_order_items | 1 |
| respond | 226 |
| update_reservation_baggages | 3 |
| update_reservation_flights | 1 |

## Decision audit by outcome (write checks, p4 buckets; τ-bench's labels)

| bucket | saved | frozen | v4 |
|---|---|---|---|
| too strict | 0 | 2 | 6 |
| delayed | 16 | 16 | 0 |
| unclear: done before | 0 | 0 | 1 |
| unclear: near block | 4 | 4 | 7 |
| unclear: other block | 1 | 1 | 0 |
| block, tool refuses | 0 | 0 | 0 |
| right allow | 191 | 189 | 200 |
| unclear: near allow | 18 | 18 | 15 |
| allowed unwanted | 6 | 6 | 7 |
| allow, tool refuses | 5 | 5 | 5 |

Changed decisions (v4 vs saved) by class: good 13, suspect 2, undecided 267

Rows: `output/refactor_baseline/runs/20261207T233354Z_full/g1_fake_yes/offline_fake_yes_rows.jsonl` (sha256 `8215cc31a5fb6ca909394b3b711a1d3f223a9b60050698ed9d73201cec8f2430`), 2164 rows; 67.7 s wall, 4 workers.
