# 5c: stand-in run 2 build eval (airline, retail)

Inputs: predicate_correctness/output/v5_standin_run2/{airline,retail}/ against run 1 (v5_standin/, study 5a). Read-only eval. Stand-in answers are written by an agent reading the prompt, not by a paid model.

## 1. Retail: 9 stubs, one cause

All 9 drop records (stage1/drops.jsonl, kind stub) carry the same problem:
`derived_from [<tool>__<arg>, ...] must equal the O names the expr uses []` (ontology.py:987-990).

| action | stubs | rules |
|---|---|---|
| modify_pending_order_items | modify_items_same_product, _options_differ, modify_new_items_available, modify_gift_card_covers_difference | C6.r2, r3, r4, r6 |
| return_delivered_order_items | return_refund_method_allowed | C7.r6 |
| exchange_delivered_order_items | exchange_items_same_product, _options_differ, exchange_new_items_available, exchange_gift_card_covers_difference | C8.r4, r5, r6, r8 |

What happened. The stand-in wrote the expr with `args['order_id']`, `args['item_ids']` and so on, as the new language section says (VALUES = args, today). Then it listed the matching call_arg items (`modify_pending_order_items__order_id`...) in `derived_from`. The checker counts only bare O names as "used". `args[...]` is not an O name, so used = [] and the lists differ. Repro (retail O0, ~/venvs/tau-bench/bin/python):
- `ontology._check_expr('x', "all(db('variant', n)['available'] for n in args['new_item_ids'])", o)` gives used = set().
- Same expr with the bare name `modify_pending_order_items__new_item_ids` gives used = {that name}.
Run 1 used bare names, so it passed. Airline run 2 also uses `args[...]` (about 40 items) but wrote `derived_from = []`, so it passed. Retail C5 did the same (2 items, `[]`, fine). So the stand-in was inconsistent: 9 items listed the names, about 40 did not.

Fault:
- Prompt gap (main). prompts/stage1.md:121 says "derived_from lists exactly the O names the expression uses" and :53 says `args` is available. It never says that `args['k']` is not an O name and that derived_from is then empty. It also does not say which to prefer, `args['k']` or the bare call_arg name. A careful reader can do what the stand-in did.
- Stand-in answer (secondary): inconsistent across items.
- Possible code problem, design question, not a bug: the check is strict where it could be lenient. The code could compute derived_from itself, or accept call_arg names that the expr reads through `args['arg']`. Side effect to know: an item that reads `args[...]` has no edge to the call_arg item, so the "call_arg only for its own tool" rule (stage1.md:41) cannot see it. Not checked how the compiler scopes such items.
- Not involved: B5 field-name check (warnings.field = 0 in both domains, no field problem anywhere); L2 helper cap (helper item_swap_check was kept; the run 1 cause B is gone); the "Dict is not allowed" cause is gone (run 2 drops: 0 code_item drops, 0 helper drops). The 3 wording warnings ("second must be shorter than ask", C3 and C7) are stand-in text length, harmless.
- Stub rate 32.1% (9 of 28 added items) fails the 10% gate (B4 works as built). rules_reaching_stub 15% (9 of 60).

Always blocks now (each of these rules has a bare stub as its whole condition): every modify_pending_order_items call (4 rules), every exchange_delivered_order_items call (4 rules), every return_delivered_order_items call (1 rule), for all payment methods. Other retail actions are unaffected. The other eval agent's guard runs on retail will show blocks on these three actions.

## 2. Airline: why questions fell 11 to 5 and facts 36 to 27

Counts from the answers: run 1: 28 rules, 11 question items, 23 code, 1 helper. Run 2: 30 rules, 5 question items, 21 code, 3 helpers. Facts 36 to 27 is the same move (summary counts also include items outside the answers; not itemised).

Where the 6 questions went:
- 5 per-action confirmation questions (user_confirmed_booking/cancellation/baggage_update/flight_update/passenger_update, all S3) became 2 shared ones (agent_listed_action_details, user_confirmed_listed_action), reused by 10 rules (C1.r1-r10). Net 5 to 2. This is a merge, not a loss. It also splits S3 into its two parts (list details, get yes), which is closer to the sentence.
- user_gave_payment_method (S39/S40) is gone. S39 stays covered by `flights_unchanged OR flights_payment_card_or_gift` (reads args['payment_id']). S40 ("agent should ask for the payment method") has no rule. Guess: no loss that matters, S39 is the checkable part.
- user_complained_about_flights and user_asked_for_compensation merged into user_complained_and_asked_compensation (2 to 1; it now needs both facts true as one answer, slightly looser).
- request_outside_agent_scope is gone, with its rule (S8 transfer if and only if out of scope). This is a loss. Airline now has no rule on transfer_to_human_agents (tagged write, unknown effect), so the guard has nothing to say about it. Run 1 gated it by the question; retail run 2 still does. Cause: the stand-in, not the prompt. Not a bug.

Where the facts went:
- Code items: C2 two items to one (all_flights_available); C3 seven to five (the three payment-limit items certificates/credit/gift became one item payment_mix_within_limits calling new helper payment_mix_ok; free_bags_per_passenger helper added for baggage count); C4 six to six, same ideas. C5/C6 similar count. The policy logic moved into helpers (1 to 3) and into args-reading exprs, so policy content did move into code, it was not dropped.
- C6 now has a log-event condition get_reservation_details__ok_call (r4) and reservation_changed_or_cancelled; both new. Guess: r4 forces a prior reservation lookup before a certificate, which no policy sentence says. Not checked against S49-S52; could over-block.

Sentence coverage (sentences cited by any rule):
- Run 1 only: S8 (transfer scope), S25 ("each extra baggage is 50 dollars", a price statement, not a rule), S40 (ask for payment method).
- Run 2 only: none.
- Run 1: 28 sentences cited; run 2: 25. Retail: 27 and 27; run 1 only S20 (order statuses, a description), run 2 only S7 (no subjective comments, rule on `respond` with reply_neutral).
- Airline run 2 has no stubs, 0 drops, 0 warnings. Every airline write action has rules and none is always-blocked.

Verdict (guess): the drop is mostly merging plus real consolidation. One real policy loss, S8/transfer. The 36 to 27 fact drop is not a policy loss.

## 3. Tags (measure/compare_tags.py --o0 ... --domain ...)

| domain | tools | agree | write tagged read (dangerous) | read tagged write (over-block) | run 1 |
|---|---|---|---|---|---|
| airline | 14 | 13 | 0 | 1 | 13/14 |
| retail | 16 | 15 | 0 | 1 | 15/16 |

Same single disagreement as run 1: transfer_to_human_agents (v4 changes_db False; stand-in write, unknown effect). Airline change: send_certificate is now write with unknown effect (run 1: update/user, tagged). It still agrees with v4 (write). Effect unknown means no target row, so db_field items for it cannot bind to a target (not checked how the window treats it). Retail tags identical to run 1. Effect and target not compared with v4 (it has only changes_db).

## Not checked
- Whether a real LLM would hit the args/derived_from trap. The prompt allows the stand-in's reading, so likely yes.
- Compiled rule_table to confirm always-block (derived from the stub mechanism and the bare conditions).
- Airline item semantics beyond names (counts only); the C6 get_reservation_details__ok_call rule.
