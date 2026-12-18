# Council result 2: id-only window start. Supersedes the value-matching part of agreed.md.

Offline: schema foreign keys say which argument is the id of the row being written (target). Non-relational tools: the schema LLM tags it.

Run time, code only:
1. Floor: the last executed write on the same target (creates: the last executed call of the same tool).
2. Search the last 8 user/agent messages after the floor. Tool calls/outputs removed.
3. Keys: updates/cancels -> the target id. Creates -> the new row's other foreign keys (product, flight...), owner id skipped. Other ids (payment, new flight) are not keys; the judge checks them.
4. Exact whole-token match. Ids under 4 chars or equal to a dictionary word count as not said.
5. Start = EARLIEST mention in that span, padded one message back. Agent messages after the last user message never set the start. Window runs to now.
6. Question contains the call's full arguments; the judge checks the details.
7. Fallback (no mention): last agent message + last 2 user turns -> likely "no" -> block -> agent restates and asks again (safe).
No value matching anywhere.

Open: how often agents say ids aloud outside τ-bench (fallback rate). Cap 8 is a starting guess.

Vote on start point (round 3 phase 2): votes crossed. Opus + Sonnet switched to EARLIEST; Fable switched to LATEST mention with a user reply after it, plus one retry from the earliest mention only if the judge says "no". Result 2-1 for earliest.

USER DECISION: Fable's mixed call. Start = LATEST id mention (in the cap, after the floor) that has a user reply after it, padded one back. If the judge says "no" and an earlier mention exists in the cap, ask once more from the EARLIEST mention. Still "no" -> block.
