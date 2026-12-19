# PDF review P3: pages 20-39 (sec 5-9, Terms)

Source: `RR/report/report_full.pdf` at 482a7c6. Numbers checked against `RB/session_c/final_report.tex`: run table, 168 checks, allow/block counts, T/F/U blocks, 4782/4/0, stub rate 21.7%. All match. F1, F2, F3, F4, F6, F7, F9, F12 wording on these pages matches `fixes_general.md` section 2. S47 and R10 are both named (p35, sec_8).

| page | fault | kind | sev | owning file | suggested fix |
|---|---|---|---|---|---|
| 22 | "In stand-in runs 1 to 4, stand-in models answered the questions." Runs 1 and 2 never reached replay (exit 3, exit 5). So no run-time question was answered in them. | fact | med | `RR/report/full/sec_6.tex`:20 | "In part 3 and stand-in runs 3 and 4, a stand-in answered the questions (section 8). Runs 1 and 2 stopped before replay." |
| 35-36 | Run-in heading "Open items." sits alone at the bottom of p35. Its table starts on p36. | layout | med | `sec_8.tex`:141 | Make it a `\subsection*` or add `\needspace{6\baselineskip}` before it. |
| 36 | Open item "Tool list in scope questions" uses "scope question". The term is not defined in the body or in Terms. It is also not in `final_report.tex` section 7. | flow | med | `sec_8.tex`:149 | Define it in one sentence, e.g. "a scope question asks whether the step is about this rule's action. Give it the list of O tools." Or drop the row if the report should match `final_report.tex`. |
| 36 | "The code that checks a rule against a step is v4's too." This reads as reused v4 code. Sec 8 says v5 is built from the spec, not from older code. | fact | med | `sec_9.tex`:19 | "The way a rule is checked against a step also comes from v4. The code is new." |
| 37-38 | Terms "floor" says "last successful earlier call of the same tool on the same row". Sec 6 table (p24) has five cases. Create and unknown-effect use any args. Read and reply use a write of any tool. | flow | med | `RR/report/full/terms.tex`:51 | "The point the window never reaches back past: the last successful earlier call that matches the pending action, by the table in section 6." |
| 27 | Bottom half of the page is empty. The next block (database sources paragraph + figure) is kept together and moved to p28. | layout | med | `sec_6.tex` (live-database figure) | Let the paragraph "Where the live database comes from." stay on p27 and the figure follow. Or place the figure after the guard-loop table. |
| 38 | Terms "key arguments ... a question shows the judge". "Judge" is used nowhere else. The body says "the LLM". | style | low | `terms.tex`:53 | "The 0 to 2 call arguments a question shows the LLM." |
| 38 | Terms "fallback window ... Two cases widen it." Wide agent also widens a mention window (p25 table). So it is not only the fallback that widens. | fact | low | `terms.tex`:52 | Add: "Wide agent also widens a window found by a mention." |
| 35 | "That drop is sampling variance, not a fix effect." Stated flat. It is a ruling (R10), not a measurement. | style | low | `sec_8.tex`:121 | "Ruling R10 calls that drop sampling variance, not a fix effect." |
| 35 | "The v4 proof gates and v4 validators of the earlier draft are void, because v4 is deleted." "Earlier draft" is not explained. Sentence is dangling after the checks table. | flow | low | `sec_8.tex`:98 | "The earlier spec draft had v4 proof gates and v4 validators. They are void, because v4 is deleted." |
| 34 | Run table gives run 3 wrong allows "0". `final_report.tex` says "Run 3: none reported". 0 claims more than the source. | fact | low | `sec_8.tex` run table | Write "0 reported" or add a footnote "none reported". |
| 23, 26 | Figures in sec 6 have no number or caption. Text says "The figure shows" and "The figure below". | style | low | `sec_6.tex` figures | Add "Figure N." captions and refer by number. |
| 27 | Merged retry: "Reason: one call alone blocks too often on unclear answers." comes right after the wide-agent sentence. So it reads as the reason for widening. | flow | low | `sec_6.tex` merged retry para | Move the reason sentence right after "A question gets at most 2 LLM calls per check." |
| 37-38 | Terms misses several terms the body defines in italics: match ids, confirmation question, fact part, missing-row value, retry window, wide chat / wide agent, pending (build status), unresolved. | flow | low | `terms.tex` | Add one row each, in report order. |
| 38 | Terms "stub rate ... Above 10%, the build exits 5." Body (p32) says 10% is the default, a build can be given another limit. | fact | low | `terms.tex` stub rate row | "Above the limit (10% by default), the build exits 5." |
| 25 | Bottom third empty, because the window figure (p26) does not fit. | layout | low | `sec_6.tex` | Accept, or move the "A mention window..." paragraphs after the figure. |
| 24 | Match-id table: "when the machine has one" is vague. | style | low | `sec_6.tex` match-id table | "when the system has a word list". |

Counts: high 0, med 6, low 11.
