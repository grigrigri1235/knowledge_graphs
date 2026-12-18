# Council brief: which message starts the question window

## Setting
- A guard checks each WRITE tool call of a customer-service LLM agent before it runs (τ-bench style: airline, retail; but the method must be general across tool-using domains, set automatically, no per-domain hand-written pickers).
- Rules are `action IMPLIES condition`. Some facts need meaning ("the user approved this change", "the user gave a valid reason", "the id the user gave is the partner's, not their own"). Each is answered by ONE small, cheap LLM yes/no question with a quote that code checks exists in the text.
- Method spirit: tiny questions over SMALL windows. Never a judge reading the whole chat. Cost per guarded call must stay tiny.
- Tool calls and tool outputs are removed from the window. Only user and agent messages are sent. The question text includes the pending call's arguments.

## Agreed so far
- Code (no LLM) finds the window start by searching for a message that carries the details (arguments) of the pending write call.
- Working proposal: start = the last agent message that mentions the pending call's argument values AND has a user reply after it (so a post-approval "booking HAT170 now" does not cut out the user's "sure"). Window = that message to now. Fallback if no match: last 2 user turns.
- Rejected: whole conversation (anti-spirit); since last write on the same item (too wide in real chats where the item was created long ago).

## Example
```
1-30  create R1, many other things
31 user: hmmm actually, let's change R1 to the 5pm flight
32 agent: R1 -> flight HAT204 at 17:00, fee $50. ok?
33 user: yes
   pending update_reservation(reservation_id=R1, flights=[{flight_number: HAT204, date: 2024-05-20}], payment_id=credit_card_4421, cabin=economy)
```
Window = 32-33.

## The open question: WHAT exactly do we search for in a message?
Sub-questions to address:
1. Which arguments count? All of them, ids only, the values that change the state, the values the user must see (amounts, flights, items)? Write calls have many args (lists of passengers, payment ids, nested objects).
2. How much must match? Every chosen arg, a share, a score with a threshold, the "most" matching message?
3. How to match? Exact string, normalized forms (numbers, money "$50" vs "50.0", dates "May 20" vs "2024-05-20", case), list items, nested fields. Paraphrase ("your 5pm flight") is the known weak spot.
4. Does the user's own message count as the carrier (user states the details, agent just does it)?
5. Different predicates (approval vs reason vs right-role id): one search rule for all, or per-predicate choice made automatically by the rule-extraction LLM offline?
6. Failure modes and which direction they fail (too small window -> "no" -> block, agent re-asks: safe but annoying; wrong message -> stale approval: unsafe).
Must stay: code only at run time, general, automatic, small windows.
