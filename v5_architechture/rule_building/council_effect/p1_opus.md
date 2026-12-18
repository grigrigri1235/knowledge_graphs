# p1 Opus: create vs update (read the code at 9365db7, nothing run)

Q1: (b'). The tagger gets one more field in the same call: effect update / create / other, plus for update the argument that names the changed row. Code only checks that answer against `refers_to`. No code effect guess, no verb list. Anything that fails the check is "unknown".
Q2: Unknown = floor of the same tool with any args (FU11 is right, that floor is always the strictest), keys = every id arg (no owner skip), no `__target` item, so facts about the target row stub to the blocking value. Every unknown is logged and counted in the Stage 0 report.

## Why the label must come from the documentation
- Shape cannot decide this. `modify_order_payment(order_id, payment_method_id)` and a made-up `add_payment(order_id, payment_method_id)` have the same arguments. Only the name and description differ. So (c) cannot work in principle.
- (a) is not just English-only. `CREATE_WORDS` holds "book" and "borrow". These match `book_reservation` (airline) and `borrow_book` (the library test). That is tuning to the test domains. It breaks the no-tuning rule.
- The user's rule fits (b): "what the documentation says the tool does". The LLM already reads exactly that text. The extra field costs nothing (same call, same schema, a few lines of parse code).
- The window does not really need the label. It needs the anchor argument: which arg holds the id of an existing row the call changes. So ask for that argument by name. Code then checks the argument exists, is not a list, and has `refers_to`. `target_type` = that arg's `refers_to`.
- Create: code still finds the made type by junction, only to name it and find the owner arg. If that fails, the type is None and no owner is skipped. That gives more keys, so it fails closed.

## Cases (all from reading, not run)
| case | result | direction |
|---|---|---|
| LLM update, named arg has `refers_to` (`modify_order_payment` -> order_id) | update order via order_id | correct |
| LLM update, arg missing / list / no `refers_to` / not named and several id args | unknown | over-block |
| LLM update, no arg named, exactly one non-list id arg | update via that arg | correct (no guess needed) |
| LLM create (`borrow_book`) | create, keys = id args minus owner (owner only if junction found) | correct |
| LLM create, code junction would say update | create (LLM wins; code has no vote) | at worst over-block, see below |
| LLM other (send, transfer, no row) or unclear | unknown | over-block |
| row missing, duplicated with different effects, bad value, whole answer bad | unknown (same rules as F1a for the tag) | over-block |
| tag read | no effect asked | as GATE A |

I drop option (b)'s "unclear -> code's guess". It brings the junction guess back, the thing R1-5 found wrong. (d) has the same problem: a vote between the LLM and a guess we do not trust adds code and no safety.

## Which wrong answer is dangerous
- Update read as create (R1-5): the floor moves up (any call of the tool), the keys get wider (the primary window gets shorter), and `target_id` is lost, so facts stub to blocking. Over-blocks. Small catch: the retry window starts at the earliest mention, so more keys can make it start earlier. It still never goes before the floor.
- Create read as update: the floor only resets on the same anchor id. Two creates on two different anchors could share one earlier "yes". The judge still sees THIS call's key args (agreed3 D), so the risk is small. It is the same kind of risk as a confident wrong read tag, which GATE A accepted.
- So "unsure" must mean create-style floor, never update-style.

## Q2 details
- Floor: create floor >= update floor (same tool, any id, vs same tool, same id). So the same-tool floor is the strict one. FU11 is right.
- Keys: today effect None gives empty keys, so the window always falls back to the last 2 user turns. With the floor that is safe but blind. Better: keys = all id args. A mention then anchors the window, and a later mention gives a shorter primary window.
- Not the read-style floor (any write on the same ids). It drops approvals that cover a chain like "modify A, then do X on A". agreed3 chose same-tool only.
- Other uses (0a rows 3, 5, 8, 9): no `__target` item. The Stage 1 prompt line says "write: changes data, row not known". Stage 2 start rows are every id arg, as for a read. The validator already allows this (G3 FU6).
- Cost of (b'): prompt lines, answer schema, parser (copy F1a's fail-closed rules), drop `CREATE_WORDS` and `creates_row`, tests. Airline and retail effects should come out the same. Check that by diffing Stage 0 output with the stand-in tags (not checked).
- Generality: it works in any language the model reads. Type names come from the data. There is no hand-made list.
