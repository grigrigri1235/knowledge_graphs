# Council brief 3: the window FLOOR (measured problem)

Read agreed2.md (incl. the USER DECISION at the end) and ../measure/window_rates.md first.

## What the floor is
Before picking a question window, code sets a floor: the search for the item's id never goes before the last EXECUTED write on the same id. Purpose: one user approval should cover one execution, so an old "yes" is not reused for a later, different change.

## What we measured ($0, 200 saved v4 conversations)
- Retail writes: 0.6% fallback. Airline writes: 27% fallback (22 of 82).
- All 23 write fallbacks have the same cause: the user approves several changes in one go ("yes, make those changes"), e.g. reservation FQ8APE: update passengers, then baggages, then flights. After the first write runs, the floor sits after the approval, so writes 2 and 3 cannot see it -> fallback window -> judge likely says "no" -> block -> agent must ask again.
- No paraphrase cases ("my Boston trip") were seen.

## Proposal on the table
Floor = last executed call of the SAME TOOL on the same id (instead of any write on that id). Then one approval can cover passengers + baggages + flights (different tools). A second change by the same tool still needs a new approval. The judge still sees the key args, so it can check whether the approval covered THIS change. Same rule creates already use.
Risk: a broad early "yes" covers more writes; the judge's key-arg check is the only limit.

## Asked
1. Is the proposal sound and general (any domain)? Failure modes?
2. Better alternatives? (e.g. no floor at all inside the 8-message cap; floor only when the same tool AND same key-arg values repeat; let the question itself handle multi-change approvals)
3. One recommendation, concrete enough to code. Keep windows small, general, cheap, safe direction preferred.
