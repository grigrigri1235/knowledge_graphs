# Recompile review: report_full.pdf after 482a7c6

Compiled with pdflatex, two passes, from `RR/report`. 39 pages.
Log before fixes: 0 errors, 1 overfull box (35pt, `fig/oslice.tex` l.10, the tool name in the Tool header).
Log after fixes: 0 errors, 0 overfull boxes, no undefined refs.
Pages reviewed: only the changed ones (see `report_pages.md`). Rendered at 60 dpi.

## Fixed in this commit

| page | severity | issue | fix |
|---|---|---|---|
| 5 | med | Overfull box: `update_reservation_baggages` wider than the Tool header box. | `fig/oslice.tex` l.10: name set in 9pt tt (`\code` hardcodes 11.5pt). |
| 4 | med | Bottom third of p4 empty. The O-slice figure was `[H]` and did not fit. | `sec_3.tex` l.32: `[H]` to `[tbp]`. Text now fills p4, figure tops p5. |
| 9 | med | Bottom 40% of p9 empty. The chunk-loop figure was `[H]`. | `sec_4.tex` l.33: `[H]` to `[tbp]`. |
| 12-13 | med | P2 row 1 was still open: label "Question item `user_confirmed_listed_action`:" alone at the foot of p12. The needspace guard does nothing inside a breakable tcolorbox. | `sec_4.tex`: guard replaced by a `minipage` around label and table. Both now on p13. |
| 15 | med | "Helpers." heading and lead line orphaned at the foot of p15, table on p16. | `sec_4.tex` l.379: guard 4 to 7 baselines. Heading moves with its table. |
| 16-17 | low (P2 skipped) | Checks table broke after its first row. | `sec_4.tex`: guard 10 to 16 baselines, `\\*` after the fix-ups group rows. Table starts whole on p17. |
| 26 | med | About 3/4 of p26 empty. The window-rule figure was `[H]`. | `sec_6.tex` l.158: `[H]` to `[tbp]`. Text fills p26, figure on its own page p27. |

## Open (not fixed)

| page | severity | issue | fix |
|---|---|---|---|
| 13-14 | low (P2 skipped, still open) | Function table starts with 2 rows (`db`, `db_all`) at the foot of p13. | Raise the guard at `sec_4.tex` l.287 from 6 to about 10 baselines. Cost: p13 bottom goes empty. Breaking a long table with a repeated head is acceptable. |
| 15 | low | After the Helpers fix, the bottom ~30% of p15 is empty. | Trade-off with the orphaned heading. A text move (e.g. the exceptions paragraph after the helper table) would fill it. Not a few-line fix. |
| 16 | low | After the checks-table fix, the bottom ~35% of p16 is empty. (P2 row "p17 bottom fifth empty" is now gone; the gap moved to p16.) | Same trade-off. Leave, or let the table break after the fix-ups group by lowering the guard to ~12. |
| 18 | low | Checks table ends with one row ("Reply rule") at the top of p18. | Falls out of any p16 change. Otherwise `\\*` before the last row. |
| 18-19 | low | Prompt-vs-code table has uneven gaps after some rows ("A skip is one boolean name", "A tool name inside `events()`"). | Check for `\addlinespace` or blank rows in `sec_4.tex` l.~523. |
| 10 | low | Bottom ~1/3 of p10 empty before the draft-parts table on p11. Was there at 482a7c6 too. | Lower the guard before the draft table, or let it break after the Rule row. |
| 2-3 | low | Stage table (now xltabular) breaks after the Tagger row. Head repeats on p3, so it reads fine. | None needed. |
| 22, 26 | low | Captioned figures in sec 6 are "Figure 1" and "Figure 2". The earlier figures (pipeline, O slice, name order, chunk loop) have no caption or number. A reader may expect earlier figures to count. | Either caption all figures, or leave. |

Content checks on the changed pages: S47 two-action limit and R10 variance are named in sec 8 (p35, "Known limits" boxes). Terms (p36-39) contain the new entries (fact part, missing-row value, match ids, floor, fallback window, key arguments, retry window, wide chat/agent, unresolved, pending (build), stub rate). No repeated paragraphs or dangling refs seen on the changed pages.

Counts: high 0. Med 6, all fixed. Low 9: 1 fixed (P2 checks-table break), 8 open.
