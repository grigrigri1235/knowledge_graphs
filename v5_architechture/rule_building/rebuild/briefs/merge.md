# Brief: council merge, step 1d (Opus medium)

Read `briefs/common.md` first and follow it. Paths are relative to `RB/rebuild/`.
Your prompt names one slice (A1, A2 or B). You merge that slice's two council files into one fix list. Sonnet editors apply it later. They see only your list and the contracts, so every fix must be concrete.

## Read
- `council/<slice>_fable.md` and `council/<slice>_opus.md`, whole.
- `editor_open.md`: only the rows for contracts in your slice (slice table in `briefs/council.md`).
- `trace.md`: only to find the owner of each fact in the `trace` row of `editor_open.md`. Handle only facts whose owner contract is in your slice.
- Contract files and `facts/sec_*.md`: open only the B lines and facts you need to settle a disagreement or write a fix. Do not read whole contracts.
- Never read code, `RB/review/`, or other slices' council files.
Budget: under 80k tokens. Under 8 minutes. If you run out, write what you have and list what is left.

## Rules
1. Fable wins a disagreement. If Fable and Opus give different fixes for the same problem, take Fable's. Note the Opus id as merged.
2. Same problem found by both: one fix row, both ids.
3. Found by one only: keep it unless you can show it is wrong from a fact. If you reject it, put it under `## Rejected` with the fact that shows it.
4. Documented limits (a fact states the limit) are not bugs. Reject fixes that "fix" them.
5. A hole caused by what the model writes is fixed in the Stage 1 prompt only, never by a code default. Turn such a fix into a row whose target is `stage1` (prompt asset) or reject it.
6. A fix may target a contract outside your slice (for example a guard line). Keep it; the target column routes it.
7. Slice B only: rule on B-F5, B-F8 and B-F15, which `B_fable.md` left "not checked". Open the cited lines and decide.
8. Real behavior choices the spec does not settle go under `## User items`, each with one recommendation. Keep only true user choices; decide the rest yourself.
9. Trace facts: for each missing fact in your slice, add a fix row: a new B line (text given), or `context only: <reason>` in `covers:`.

## Output: `council/fixes_<slice>.md`
Header: slice, files read, anything not checked.
Then one table, sorted by target contract, then B line:
`| fix | from | target contract | B line | edit (exact new text or exact change) | severity |`
- `fix` id: `<slice>-X<n>`.
- `from`: council ids merged (for example `A1-F1, A1-O3`), or `editor_open`, or `trace`.
- `edit`: what the editor writes. Quote the new B text when it is short. No "consider" or "clarify".
Then `## Rejected` (id, reason with fact id), `## User items` (numbered, each with a recommendation), `## Cross-slice` (fixes that need another slice's agreement, one line each).

Reply in 3 lines: counts (fixes, rejected, user items), worst blocker, any cross-slice conflict.
