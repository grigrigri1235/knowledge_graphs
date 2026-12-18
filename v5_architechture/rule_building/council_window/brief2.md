# Council brief 2: id-only matching (the user's new proposal)

The user read agreed.md and pushes back:
- Matching detail values in text (dates, money, flight names, paraphrase) is fragile. Many variations. Easy to overfit to τ-bench. We want a general method.
- User sides with Fable on 70% if value matching is kept at all.
- NEW proposal: match only the foreign key / item id. Step 0: the schema's foreign keys say which argument is the item id (works for relational schemas; good enough for now).

Proposal for updates/cancels of an EXISTING item:
- Search the last 8 user/agent messages after the floor (last executed write on that item) for the exact id string (e.g. R1).
- Window = latest message mentioning it, padded one message back, up to now.
- The question still contains the call's full arguments; the judge checks the details. Code finds WHERE, the judge checks WHAT.
- If the id is never said ("my Boston trip"): fallback (last agent msg + last 2 user turns) -> likely "no" -> block -> agent re-asks. Safe.

Open: CREATES (new item, no id yet). Options:
 (a) 70% value matching for creates only;
 (b) fixed last few messages (e.g. last 2 user turns + agent message between);
 (c) your idea.

Questions:
1. Is id-only matching sound and general for updates/cancels? Failure modes (ids said once long ago, several ids in one call, ids that are short/common strings, a newly-proposed related id e.g. the new flight id)?
2. What should creates use?
3. Final joint recommendation, concrete enough to code.
Keep it general (any tool-using domain), small windows, cheap.
