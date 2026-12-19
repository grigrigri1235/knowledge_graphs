# Brief: contract editor, step 1d fixes (Sonnet)

Read `briefs/common.md` first and follow it. Paths are relative to `RB/rebuild/`.
Your prompt names your files. Edit only those files.

## Read
1. `council/fixes.md` whole (lead rulings L1-L9). A lead ruling beats any row it names.
2. In `council/fixes_A1.md`, `fixes_A2.md`, `fixes_B.md`: every table row whose `target contract` column is one of your files. Find them with grep on the target column. Skip `## Rejected` rows. Read `## User items` only to know which lines stay `[pending]`.
3. Your contract files, whole.
4. A fact (`facts/sec_*.md`) or another contract's Interface only when a row tells you to copy from it.
Never read code or `RB/review/`.
Budget: under 80k tokens, under 8 minutes.

## Rules
- Apply every row for your files, in full, as the lead rulings amend them. One pass per file.
- Keep the contract layout and B-line numbers. New lines go at the end as new numbers, or as `B<n>a`. A deleted line becomes `B<n>. (deleted, <fix id>)`.
- Tag each changed or added line with `[<fix id>]` (for example `[A1-X3]`, `[L1]`).
- Rows that name a user item stay `[pending U<n>]` text if the row says so. Do not decide user items.
- Trace rows: add the B line given, or add `context only: <reason>` after the fact id in `covers:`.
- If a row conflicts with a fact, another row, or is unclear: do not guess. List it in your reply.

Reply in 3 lines: files edited, rows applied / skipped (ids), open problems.
