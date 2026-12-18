# P3 — Fable

## 1. Is id-only sound?
Yes. I give up value matching. Exact id strings need no normal forms, so nothing can overfit.

One change: start at the **earliest** mention in the region, not the latest.
- Case: agent proposes with R1 and details. User asks "is R1 refundable?". Agent answers. User says "go". The latest mention is the side question. The window loses the proposal.
- Earliest costs at most 8 messages. The floor already cuts off approvals that were used. So wider is safer here.

Failure modes:
- **Id said long ago, outside the 8:** fallback, block, re-ask. Safe.
- **Several ids in one call:** only the id of the row being written is the anchor. Related ids (the new flight) are details for the judge.
- **Short or common ids ("7", "12"):** match whole tokens only. If the id is under 4 characters, do not search. Use the fallback.
- **Ids the user never sees (internal handles):** fallback every time. Safe, annoying.
- **Non-relational tools:** no foreign keys. The offline schema LLM tags which argument names an existing object (file path, event id, ticket key).

## 2. Creates
Option (c), no value matching: a create still points at existing things through its foreign-key arguments (the product, the flight, the room). Search for those ids. No such id found: option (b).

## 3. Joint rule
Offline, per write tool: mark the **anchor args**. Update/cancel: the id of the written row. Create: the foreign-key args.

Run time, code only:
1. **Floor.** Update/cancel: last executed write with the same anchor id. Create: last executed call of the same tool.
2. **Region.** Last 8 user/agent messages after the floor.
3. **Match.** Whole-token, case-insensitive, exact id string. Skip ids under 4 characters.
4. **Start.** Earliest region message with any anchor id. Pad one message back.
5. **Window.** Start to now.
6. **Judge.** Question holds the full call arguments.
7. **Fallback.** No match: last agent message plus last 2 user turns.

## Main uncertainty
How often agents say ids aloud outside τ-bench. Not tested.
