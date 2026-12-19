# Brief: part 6 run 4 analysis (2026-12-19)

Read `brief_analysis_p5.md` (same dir) first: root, rules, inputs, verdict key, scripts (`PC/scripts/block_view.py`, `rule_map.py`). This file only adds run 4.
- Run 4 (R9, prompt s1-6): build `PC/output/v5_rebuild_standin_p5/airline_build/` (exit 0, 25 rules, 0 stubs), replay `PC/output/v5_rebuild_standin_p5/replay/`. Same 15 rows. Haiku stand-ins, new answers.
- Run 3 = `PC/output/v5_rebuild_standin_p4/`. Run 3 verdicts: `analysis_p5_blocks.md` (9 true / 2 false / 1 unclear).
- Pass checks: ruling R9 §9c in `ar_rulings_part4.md`.
- Compiled transfer rule 5 in run 4: condition `(request_outside_scope) OR (user_asks_cancel_reservation AND shown_reservation_has_used_segment)`, folded `C5.r3`, sentences S8+S47. New transfer rule 20 (C4.r6, S37/S38): `request_not_passenger_count_change`.

## Run 4 replay result
168 checks, 157 allow, 11 block, 0 errors, gate_refused 0. Blocks:
6#0 s22 transfer r5; 4#1 s22 transfer r5; 21#2 s20 transfer r5; 19#7 s26 book_reservation r12; 4#8 s18 update_reservation_flights r2 (NEW); 4#8 s22 transfer r5; 8#9 s48 transfer r5; 6#10 s22 update_reservation_flights r2; 6#10 s24 transfer r5; 19#11 s12 transfer r5; 8#12 s24 book_reservation r12+r14.
Run 3 blocks now allowed: 26#4 s12, 26#13 s14 (intended), 29#5 s22 transfer (R9 key guard, a true block lost).

## Tool shapes (added part 7)
- `python3 PC/scripts/block_view.py <replay_dir>` lists blocks. Add `29#5:22 26#4:12` for detail. Add `--vs <other_replay_dir>` for decisions side by side (CHANGED marks a flip).
- `compiled/rule_set.json`: `.rules[]` (each has `.id`, `.condition`); `.sentences[]` is a list of objects with `.id`.
- If a block looks like an engine bug, name the step and stop. Do not read `v5/*.py`.
