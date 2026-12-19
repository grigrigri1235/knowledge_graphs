# Phase 3 spec-gap review brief (Session C, 2026-12-19)

Root `/home/azureuser/code_projects`, branch `v5-extract`. RB = `v5_architechture/rule_building/rebuild/`.
You are a reviewer. You write no code and edit no file except your review file.

## Read
- The spec: `v5_architechture/rule_building/report/report_full.pdf`. Read only the pages for your module (find them with `pdftotext` + grep).
- The contract `RB/contracts/<module>.md` and the rulings that touch it in `RB/session_c/ar_rulings_g1.md` / `ar_rulings_g23.md` (grep the module name).
- The module's facts in `RB/facts/` (grep), and the module's rows under "Facts with no case" in `RB/trace.md`.
- Your code slice (given in your prompt). Read other code only to follow a call.
- Prior review of the module (given in your prompt, if any). Do not repeat its items unless the fix is wrong or missing.

## Find
Gaps between spec/contract and code: a behavior the spec asks for that the code lacks or gets wrong, a fail-open path (guard allows when it should block, or a paid call slips through), a crash on valid input, a silent wrong result.
Classify each:
- BLOCKER: wrong block/allow, paid call leak, crash on valid input, silent wrong rule.
- SHOULD: wrong error text or code, missing check with a fail-closed fallback.
- NIT: style. List at most 3.
For each BLOCKER and SHOULD give: id `<slice>-N`, spec page or contract clause or fact id, code file:line, a blind test case (input, expected output or error), a fix sketch in one or two lines.
Check each finding against the code before you write it down. No guesses: if not sure, mark "unverified" and say why.

## Write
`RB/session_c/reviews/<slice>.md`: verdict line (CLEAN / GAPS), then the table of findings.
Run any probe or test only with `~/.venvs/v5/bin/python` (pytest: `cd predicate_correctness && ~/.venvs/v5/bin/python -m pytest ...`). System python has no pytest.
Stay under 80k context. Report at most 100 words: verdict, counts per class, the blocker ids with one line each.
