# questions: notes (case reviewer)

AMENDMENT 1: set-answer result. B17 says "Result outcome = `set_answer`", but `QOutcome` has no such value, B18a changed set answers to `block`/`allow`, and `answer` is undefined. Questions cannot map block/allow to yes/no because it never knows the blocking value. Suggested fix: a set answer `block` gives outcome `unclear_block`, answer None, detail `set answer`; `allow` gives `unclear_allow` (fact_eval then reads `entry["allow"][fact]`, the non-blocking value; no allow entry → unclear_block). Both keep branch `set_answer`, calls (), quote None. This reuses the existing fact_eval mapping, so polarity stays right. Alternative: add `set_block`/`set_allow` to QOutcome and a fact_eval row. Also note fact_eval B19 step (1) uses `ctx.set_answers` itself, so it may never pass `set_answer` to `ask`; the two contracts should say which one does it. Blocks: outcome/answer asserts of QS-045, QS-046, QS-051.

AMENDMENT 2: B27 tolerates "one surrounding ``` fence; nothing else". Models often write ```json. Read literally, that reply is invalid → unresolved → may end unclear and block. Suggested: also tolerate a `json` info string on the opening fence. Blocks: none now (a QS-131b case would be added after the ruling).

LEAD 1: required entry keys. Suggested: `id`, `question`, `quote_from`, `key_args`, `facts` required, checked at the start of `ask` after the set-answer value check. `second` missing is treated like empty `second` (error only at call 2). `on_unclear`, `allow` not required (B10, B13). No case depends on this beyond missing `id`/`question`.

LEAD 2: order of `QuestionEntryError` (missing key) vs set answer and backend None. Suggested: entry key check first, then B42 order. Untested.

LEAD 3: `respond` with reply_text "" and a non-empty window: whether the `pending reply:` block appears with an empty body. Suggested: no block (same as None), matching B14 "non-empty reply text". Untested.

LEAD 4: detail for plain `on_unclear: block` and for a malformed `allow` (non-bool value, list). Contract fixes only "no allow entry" and "bad on_unclear". Suggested: "" for plain block, "no allow entry" for malformed allow. Untested beyond outcome.

## Lead rulings (2026-12-19)
- AMENDMENT 1 and 2 moved to `amendment_requests.md` (G3-A1, G3-A2) for the main session. Tests for QS-045/046/051 assert everything except outcome/answer; add a comment `# outcome pending G3-A1`. No fence-with-json case yet.
- LEAD 1-4: accepted as suggested. No new cases.
