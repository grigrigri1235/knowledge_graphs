# P2 — Fable

## Adopted
- **Sonnet: content/plumbing tag**, once per tool, offline, from the schema. It removes values the person never sees (payment handles, tokens). Cleaner than my "achievable set", and a human can check it.
- **Opus: the floor.** Never search before the last executed write on the same target value. One approval covers one execution. It only narrows.
- **Opus: at least one non-target leaf must match.**
- **Sonnet: one user message before the start**, for every predicate. Reasons sit just before a proposal.
- **Both: one global threshold**, tuned on two domains, not per domain.

## Still disagree
- **Sonnet's "every leaf in one message".** Details are often split over two or three messages, and one paraphrased leaf kills the match. I keep coverage over the window. The judge is told which leaves the window does not cover, which meets Sonnet's safety goal.
- **Opus's "earliest" anchor.** It can open a wide window. The fixed one-user-turn pad does most of that job at a fixed cost.
- **No cap** in either. A hard cap is what keeps cost tiny in the bad case.

## Joint rule
Offline, once per write tool, from the schema: tag each arg `target`, `content` or `plumbing`. Untagged means `content`.

Run time, code only:
1. **Leaves.** Flatten args. Drop booleans, nulls and `plumbing`. No tags: keep all.
2. **Match.** Normalize by schema type (number, date/time, string casefold). Add aliases: sibling values of the tool-output record that holds the leaf.
3. **Weight.** 1 / (number of user/agent messages containing the leaf). Common values fade.
4. **Region.** The last 8 user/agent messages, and not before the floor (last executed write with the same target value). Agent messages after the last user message stay in but do not count.
5. **Window.** The shortest suffix of the region whose counting messages cover >= θ of the weight findable in the region, with at least one non-target leaf. θ starts at 0.7.
6. **Pad.** If the start is a user message, add the agent message before it. Then add the one user message before the start.
7. **Judge.** The question lists the pending args and names the leaves not covered in the window.
8. **Fallback.** Nothing findable: last agent message plus last 2 user turns. The block tells the agent which details to restate.

## Open
Carrier-found rate on a second, non-booking domain. Not tested.
