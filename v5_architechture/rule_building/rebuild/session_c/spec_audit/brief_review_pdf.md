# PDF review brief (Opus, 2026-12-19)

Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5`. RR = `v5_architechture/rule_building/`, RB = `RR/rebuild/`.

Review `RR/report/report_full.pdf` (39 pages, commit 482a7c6) for your page range only. Read-only except your findings file.
1. Render: `pdftoppm -r 60 -f <first> -l <last> RR/report/report_full.pdf /home/azureuser/.claude/jobs/4ffd2df6/tmp/<id>_p`, Read each PNG. Use `pdftotext -f -l` for exact text.
2. Check per page:
   - layout faults (clipped tables, overlapping figure text, floats far from their text, empty half pages);
   - facts against `RB/session_c/spec_audit/fixes_general.md` section 2 (shared facts) and numbers against `RB/session_c/final_report.tex`;
   - S47 two-action limit and R10 variance are named (sec_8 mainly);
   - readability per `~/.claude/CLAUDE.md` writing style: one idea per sentence, plain words, flat tone; a diagram or table where a reader needs one;
   - the section reads as one piece after many edits (no repeated paragraphs, no dangling "see above", consistent terms with sec 10 Terms).
3. Write `RB/session_c/spec_audit/review_pdf_<id>.md`: table page | fault | kind (layout/fact/style/flow) | severity (high/med/low) | owning file (`RR/report/full/sec_N.tex` or fig) | suggested fix (concrete new text when short).
4. Commit only that file. Never `git add -A`.
Under 100k tokens. Final report at most 40 words: fault counts by severity, commit sha.
