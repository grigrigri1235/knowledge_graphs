# Brief: apply 1e answers (Sonnet)

Read `briefs/common.md` first. Paths relative to `RB/rebuild/`.
The user answered every item of `user_batch/batch_1e.md` with A (`user_batch/answers_1e.md`). You turn each `[pending ...]` tag in your files into decided text.

## Mapping a tag to a batch item
- `batch_1e.md` lists 23 items with `src:` ids. Read it whole (125 lines).
- If the tagged line also carries a fix id (`[A1-X..]`, `[A2-X..]`, `[B-X..]`), then `U<n>` means item n of that slice's `## User items` in `council/fixes_<slice>.md`. Find that item's topic in `batch_1e.md` (src `A1-n`, `A2-n`, `B-n`, or the same topic).
- Otherwise `U<n>` and `X.<n>` mean the ids in `gaps_resolved.md` section A.
- `[pending U<n>]` with a literal `<n>`, or `[pending: top doubt, see report]`: find the topic from the line, map it, or report it.

## Edit
- Replace the pending text with the option A behavior, stated as a testable rule. Keep B numbers. Tag `[1e:<item no>]`.
- If option A needs a B line that does not exist yet, add it as `B<n>a`.
- If you cannot map a tag with certainty, leave it and report it. Do not guess.
Budget under 60k tokens, under 6 minutes. Do not commit.
Reply in 3 lines: tags resolved (count, items), tags left (with line), new B lines.
