# Sonnet, round 3, phase 1

## 1. Is id-only sound?
Yes for updates and cancels. It is exact, has no normal forms, and the judge still sees all args. Failure modes:
- **Post-approval mention.** Agent says "updating R1 now" right after "yes". Padding one message back from the latest mention then catches "yes". But two agent messages in a row that mention R1 (a status line, then the call) cut off the "yes". Fix: ignore trailing agent mentions with no user message after them, so the latest mention must be followed by a user turn. Then pad one back.
- **Old mention only.** R1 said long ago, then "actually change the 5pm one". The latest mention is far back, so the window is wide, but the cap of 8 limits it. If nothing is in the cap, fallback, block, re-ask. Safe.
- **Short or common ids** ("1", "A2", "5"). Match as a whole token, casefold. Under 3 chars or all digits under 4 digits: do not search, go to fallback.
- **Several ids.** Search only the id of the entity the call modifies (the FK that is the call's target). Other ids (payment, new flight) are not search keys.
- **New related id** (new flight HAT204 proposed). Not a key by the rule above. But a later mention of it is still inside the window, since the window runs to now.
- **Not relational.** No FK found: treat the call like a create (below).

## 2. Creates
Use the FK values of the entities the new item points at (flight ids, product ids, customer id). They exist already, so exact id matching works. Search: latest agent message, followed by a user turn, that mentions at least half of those ids. Customer-wide ids do not discriminate, so drop ids that appear in more than half of the messages. If none is left or none matches, use (b): the last agent message that has a user reply after it, through now, plus one user turn back. This keeps one rule family. Value matching (a) is not needed.

## 3. Recommendation
1. Key ids K = the call's FK args that name the modified entity (update, cancel), or the referenced entities (create). Drop common ones.
2. Search the last 8 user/agent messages after the floor (last executed write on that entity) for any k in K as a whole token.
3. Take the latest hit that has a user message after it. Start one message earlier. Window runs to now.
4. No hit: last agent message that has a user reply after it, through now, plus one user turn back.
5. The question carries the full call args. The judge checks values.

Uncertainty: how often the agent names the id in chat. Real agents often say "your Boston trip". Then step 4 fires often, so window quality there rests on step 4 alone. Not measured.
