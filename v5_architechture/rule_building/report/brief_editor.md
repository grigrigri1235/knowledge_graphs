# Brief for the report editors (session 3, 2026-12-18)

Folder: /home/azureuser/code_projects/v5_architechture/rule_building/report/. Read `brief_writers.md` first: its style rules and leave-out list bind you too. Load the `write-claude-leads` skill: grounding, format choice, and cutting. Budget about 100k tokens.

## Full editor
Build `report_full.tex`: the preamble pattern of `../plan.tex` with `../style/v5doc.sty`, then `\input{full/sec_0}` .. `\input{full/sec_9}`. Figures are in `fig/`.
Then edit the section files in place, as one voice:
- Remove every repetition across sections. Keep each point at its first and best place.
- Resolve every `NEEDS-TERM` mark: move the definition to the term's first use, or reword so the term is not needed yet.
- Resolve every `[TODO: source?]` from `design_sheet.md`. If the sheet has no answer, cut the claim.
- Add a transition where the reader cannot see why a block comes next. Cut any block that does no new job.
- Keep the `% block <id> [S|F]` comments. The short version is built from the [S] blocks.
Compile with pdflatex (twice). Render with `pdftoppm -r 110 -png` into /tmp/claude-1000/s/033045483522/scratchpad/full_png/ and look at every page with the Read tool. Fix overflow, bad breaks and clipped figures.

## Short builder
Build `report_short.tex` from the edited `full/sec_*.tex`: keep only the [S] blocks, at most 6 pages. Put the short text in `short/sec_<n>.tex` (copies). Do not edit `full/`. Where cutting the [F] blocks leaves a gap in the argument, repair it with the fewest words. Keep the sentences of the full version where they still work, so both versions read as one text. Compile, render into .../scratchpad/short_png/, look, and fix.

## Fixing after a review
A review file `review_<version>_r<n>.md` lists blockers with fixes. Apply every blocker fix in the source files, recompile, and look at the pages again. A fix in `full/` that also touches an [S] block must be copied to `short/`, and the reverse.

Final message, at most 5 lines: the PDF path, page count, and anything you could not fix.
