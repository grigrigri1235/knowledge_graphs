# p1 Sonnet

Q1: (d). The tagger says read / update / create in the same call, from name, description and schema. Code only finds the target arg by foreign key and checks the LLM claim. Disagreement or no claim = "unknown". Drop CREATE_WORDS as a decider.
Q2: Unknown must get the tool-wide floor (last ok call of the same tool, any row) and the union of both key sets. Yes, FU11's fix is right, and it should apply to all unknown cases, not only "no type hint".

## Why the asymmetry decides Q2
- Update floor = last ok call of this tool on this id. Create floor = last ok call of this tool on any row.
- The tool-wide floor is the same or later than the per-id floor. A later floor gives a smaller window. So the tool-wide floor never shows more old approvals than the per-id floor.
- Wrong guess "update" for a real create: the new row has no id yet, so the per-id floor finds nothing. The floor is None and an old approval for the previous create stays visible. FAIL OPEN.
- Wrong guess "create" for a real update: the floor is later than needed. An approval given before the last call of this tool on another row is dropped. OVER-BLOCK. The user is asked again. FAIL CLOSED.
- So when unsure, say "create". That is what the tool-wide floor does. It is a rule on the failure direction, not a domain rule.
- FU11 as written (floor None for no hint) is fail open in the one case it targets. The tool-wide floor fixes it. Cost: the floor is only a bound on stale approvals, so extra asks are rare (two calls of one tool in a short span).
- Keys: for unknown use the union of the id args and the foreign keys. More keys can only start the window earlier at a mention, so check this against window.py. If that is not the safe side, use the primary window and no retry. Not checked in code, only read.

## Why (d) over the others
- (a) verb list: English only, and it already needed a patch (the junction special case). It fails when a name is "book_x" or in another language. A wrong "update" is fail open. Reject as the decider.
- (b) LLM alone: reads the docs, which is what the user said matters ("what the documentation says the tool does"). Works in any language. Cost: zero extra calls, one more field in a call that already runs. Risk: the LLM can say "update" for a create, and nothing checks it. Also R1-2 showed the tagger output can be duplicated or garbled.
- (c) code only from argument shape: `modify_order_payment(order_id, payment_method_id)` shows shape does not settle it. Two ids can mean update order or create a link row. No semantic signal. Fully general, but wrong in the exact case from the review.
- (d) uses both signals. They fail in different ways, so agreement is strong evidence. Cheap and general.

## Rule for (d), plain
1. Tagger answers `read | update | create`. Missing, duplicate, malformed, or unknown word = write with effect unknown (same fail-closed rule as R1-2).
2. If tagger says update: code needs a non-list arg that refers to a type. If several, pick the one the schema/description names (types_in_text), else unknown. No such arg = disagreement = unknown.
3. If tagger says create: target type from the code's existing logic. If the code finds no foreign-key shape for a new row, still accept create. Create is the safe side, so no check is needed.
4. If tagger says update and the code's shape guess says create (the junction case): do not auto-pick. Mark unknown. Log it. Unknown is handled by Q2, so no person is needed.
5. No type hint at all (R1-8 case): effect unknown, as now.

## What can go wrong
- LLM says create for a real update: over-block only. Acceptable.
- LLM says update for a real create and the code finds an id arg that is not a row of this tool's type (e.g. a parent id): the code cannot tell. FAIL OPEN. This is the one hole. Mitigation: if the update target arg is also the owner of a junction row type that the tool name does not name, mark unknown. Not proven; medium confidence.
- Over-block cost grows when many tools are unknown. Report the count in the Stage 0 log so a run with many unknowns is visible. No fix loop.
- Tagger prompt must not carry domain tool names (R1-11). The new field needs a short generic definition: update = changes a row that exists before the call; create = adds a row.

## Generality
(d) with the unknown rule uses no domain data and no language list. The only added piece is one field and one asymmetry argument. Remove CREATE_WORDS, or keep it only to log a disagreement, never to decide.

## Not checked
No tests run. Window key behavior for unknown was read, not run.
