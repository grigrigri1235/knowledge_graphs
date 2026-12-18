# Sonnet, phase 2

## (1) Adopted
- Rarity weights (both): they find the values that matter with no tag. My content/plumbing tag is dropped. It was one more LLM guess.
- Aliases from tool outputs (both): fixes the opaque-id case I called a gap. Pure data, any JSON output.
- Delta/target/background roles (Opus): better than my one "content" tag. It gives the floor and the must-set.
- Floor = last executed write on the same target (Opus), as a limit only, never as the start. It stops one approval from covering two executions. It does not widen windows.
- Cap of 8 messages (Fable): keeps cost bounded.
- Judge is shown the pending args and the list of args not covered by the window (Fable). It turns a partial match into a visible gap, which is my main unsafe case.
- Candidates counted only if a user message is at or after them (all three).

## (2) Still disagree
- Share vs must-all. Both of you use a weighted share with a global theta. A share lets an old offer with the same object and a different delta win. I keep: every delta leaf must be covered (after aliases and rarity). Share applies only to the rest. Reason: a changed value must never match an old message. The cost is more fallbacks, which are safe.
- Fable's "shortest suffix covering 0.7". Coverage across messages is fine, but the 0.7 is a magic number. I use: shortest suffix covering all delta leaves.
- Opus's "earliest carrier" for reason predicates. It can reach far back, the case the user rejected. I accept an earlier start only inside the 8-message cap and after the floor.

## (3) Joint rule
Offline, once per write tool: LLM labels args target / delta / background. Per predicate: anchor = latest (consent) or earliest-in-cap (reason, provenance). The search code is shared. If labels are missing: all leaves are delta.

Runtime:
1. Flatten args to leaves. Drop booleans, nulls, schema enums.
2. Weight = 1 / (messages and tool outputs containing it). Aliases: sibling short values of the tool-output record that holds the leaf.
3. Normalize by schema type or value shape: numbers, parsed dates and times, casefolded strings. No fuzzy match.
4. Candidates = last 8 user/agent messages, after the floor. Tool outputs are never sent.
5. Window = shortest suffix of candidates that covers all delta leaves, with a user message at or after the start. If it starts on a user message, add the agent message before it. If a leaf is in no candidate, the window is not formed.
6. Earliest-anchor predicates: start at the earliest message in the cap that covers any delta leaf, plus one user turn back.
7. No window: last agent message and last 2 user turns. The judge gets the uncovered-args list.

Main uncertainty: whether agents state delta values verbatim. Test on a non-booking domain.
