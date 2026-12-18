# P3 — Opus: id-only matching

## 1. Is id-only sound for updates and cancels?
Yes. Code only has to find WHERE the talk about this item starts. The judge checks WHAT, because the question carries the full args. The window always runs from the start to now, so a match that comes too early only makes the window wider, and the 8-message cap keeps that small. The risk is a start that comes too late. Those cases need guards:

- **The id is said only after the "yes".** Example: the agent proposes without naming the id, the user says "sure", and the agent says "updating R1 now". The latest mention is then the post-approval message, and the proposal is cut out. Guard: agent messages after the last user message never count as the start (this was already agreed).
- **Several ids in one call.** Match only the *target* id: the arg that is the primary key, or the foreign key to the row being written. Other ids (owner, payment, new flight) do not set the start. The judge sees them in the args.
- **Short or common ids** ("1", "A"). Match as a whole token only. If the id is under 3 characters or is a dictionary word, treat it as not said and use the fallback. Safe.
- **Id said once, long ago.** It falls outside the cap, so the fallback is used. Safe.
- **Newly proposed related id** (the new flight). It is not the target, so it is ignored for the start.

So id-only fails mostly toward a block. I support it.

## 2. Creates
Option (c): run the same rule on the create's *referenced* ids, the foreign keys of the new row (flight, product, slot). Skip the owner id, because it is said once at the start of the chat. Start = the latest mention of any referenced id, under the same guards. If none is found, use (b).

I reject (a). It brings back the fragile value matching the user wants gone.

## 3. Joint rule
0. **Offline, from the schema:** for each write tool, mark the target arg (the primary key or foreign key of the written row) and, for creates, the referenced foreign-key args. The owner foreign key is excluded.
1. **Floor:** the last executed write on the same target id (for creates, the same args).
2. **Candidates:** the last 8 user and agent messages after the floor. Agent messages after the last user message are excluded as a start.
3. **Start:** the latest candidate that has a target id (or a referenced id) as a whole token, padded one message back.
4. **Window:** start to now. Tool calls and tool outputs are removed.
5. **Fallback:** the last agent message before the last user message, plus the last 2 user turns.

## Main uncertainty
How often agents in other domains name the id in the proposal. This is not checked. If they rarely do, the fallback (b) does most of the work.
