# Decision: drop policy for failed draft parts

Category: Decisions. Related: [no fix loop](dec-no-fix-loop.md), [council on failed parts](council-drops.md), [sub: stage1](sub-stage1.md).

## Built behaviour (P7, 2026-12-18) - decided by the user as "no fix loop"
- A validation problem tied to one part (rule, code item, question item, subtype, helper) drops that part and every draft part that names it. It then re-validates until clean. A condition is never edited to save a rule.
- Anything else (top-level problems, bad JSON, a problem on an O name) drops the whole chunk.
- Every drop goes to `drops.jsonl`, with counts in `summary.json`.
- A backend error aborts the run. A missing answer is not a bad draft.
- If all rules of a chunk drop, the surviving items still apply.

## Approved change (council, 2026-12-18, APPROVED by the user; was PENDING)
`council_drops/agreed.md` proposes stubs that fail closed instead of silent drops. See [council on failed parts](council-drops.md). Until the user approves, the P7 behaviour above is the only decided one.

## Why it matters
The P11a review (finding 5, 2026-12-18): a dropped rule means the guard allows that action. See [review gaps](prob-review-gaps.md).

## Update 2026-12-18
The user APPROVED `council_drops/agreed.md`. Implementation was in progress the same day. The P7 drop behaviour above is SUPERSEDED once the stubs land. Not checked: whether it was finished.
