# Review of final_report.tex (Opus, 2026-12-19)

Base: 27331b1. Result: 4 pages, compiles clean (no overfull boxes).

## Checked against sources (all hold)
- Run 1: 0 rules, exit 3, "pending at C3". Source: `v5_rebuild_standin_p4_abort1/airline_build/summary.json`. C1, C2 answered; C3 request only. So the log line "aborted after C2" and the table agree. Both now stated.
- Run 2: 24 rules, 5 stubs, 21.7%, exit 5 (`_p4_run2` summary.json). Notes said rules "not known"; the file shows 24.
- Runs 3/4/4-after-fix: rules 22/25/25, exit 0, replay 168 checks, allow/block 156/12, 157/11, 158/10, 0 errors (summary.json files). Part 3: 25 rules, 153/15.
- Prompt versions s1-3/4/5/5/6 (stage1 C1 request files).
- Lines: 11,541 total, 10 group sums match `wc -l` (groups add to 11,540 + `v5/__init__.py`). 143 entries in tests/v5.
- Tests re-run: 4782 passed, 4 skipped, 26.6 s, gate refused 0.
- Gap totals: 17 blockers fixed; 61 shoulds = 58 fixed + 2 ruled + 1 open (counted from final_notes_gaps.md table).
- Uncited sentences: run 3 = 23, run 4 = 23, part 3 = 21. Moved from "not known" to checked.

## Changes
1. Run 1 row: added "Stopped after C2"; new paragraph explains C3 never answered, so exit 3 and 0 rules.
2. Run 2: source named (summary.json).
3. Wrong claim fixed: "Part 6 ruled run 3 vs run 4 as sampling variance". R10 (ar_rulings_part4.md) compared part 3 (25) with run 3 (22). Run 4 used a new prompt, so run 3 vs 4 is not variance alone.
4. Removed unclear "Run 3 caveat: 'paid' means nothing here."
5. Condition 2: states the plan asked for a re-review of fixes and none ran. Still "met by count only".
6. "Group sums are my adds" replaced with the wc -l check.
7. Tests row: re-run result added.
8. Part 3 blocks: removed unclear "(+rule 5 gaps)".
9. Figure 3 caption: "Runs 4" typo; now "Run 4, before and after the fix".
10. M1 reason: trimmed to the user's words ("a tool result is a fact; facts read records"). Dropped the added "so it is already known".
11. R10 limit: scope "(part 3 vs run 3)" added.
12. "23 uncited sentences" moved from not known to checked.
13. Merge row: run dirs are not all in this worktree. abort1 and run2 are only in the main checkout.
14. Summary: split a two-clause sentence. Figure 2 legend spacing.

## Not verified
- True/false/unclear verdict counts and wrong-allow counts: taken from report_part4/part6 analyses. Not re-judged.
- RV4-2/RV4-3 commits: still inferred.
- O6-2 status, conftest 69e288d effect, part 3 rule gaps in run 4: still not known.
- Known limits box covers S47 + M2=a, R10, 4#8 s18, M1 with reason. It splits across pages 3-4 (warn box p3, other limits p4). Left as is.
