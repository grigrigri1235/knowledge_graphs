# Brief: contract editor, step 1b merge (Sonnet)

Read `briefs/common.md` first and follow it. Paths are relative to `RB/rebuild/`.

- Read `seam_decisions.md` section `## Decisions` whole, then the `### <file>` sections under `## Edits per contract` for your files.
- Apply every listed edit to your contract files, in full. Apply the whole list for each file in one pass. Do not edit other files.
- Keep the contract layout (Interface, Behavior, Files, Errors, Not in scope, Seam requests, covers). Keep B-line numbers stable. New lines go at the end as new numbers, or as `B<n>a`.
- Replace the `## Seam requests` section with `## Seam requests: settled by S<ids>`, plus anything still open.
- Tag each changed or added line with `[S<n>]`.
- If an edit conflicts with a fact or is unclear, do not guess. List it in your reply.
- Read no code, no `RB/review/`.

Reply in 3 lines: files edited, edits applied / skipped, open problems.
