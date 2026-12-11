# Reader test (Sonnet): "Ideas to take", main.pdf Section 1 (15 ideas)

Catch location is given as "list" (Section 1 bullet) or the Section 3-6 entry.

## 1. Report latency (FORGE)
- **What / change:** Time each guard check and report it, split into code-fact time and time waiting for LLM yes/no answers. Decisions do not change.
- **Example:** One cancel call: 2 ms for code facts, 900 ms for the consent question. Report both.
- **Catch:** None given. FORGE entry only says FORGE reports its latency (under 1 ms) and ours is not measured.
- **Guesses:** Whether to report per check, mean, or percentile. That this is for a paper table, not live monitoring.
- **Clarity:** clear

## 2. Rule audit (Cedar paper, NOMOS)
- **What / change:** One-off code pass over the rules inherited from TGR. Flags clashing rules, rules that never fire, and "only if" read as "if". Rules may then be fixed.
- **Example:** Policy "cancel only if user confirms". Rule says confirm implies cancel. Audit flags it. It would miss that cancel without confirm should be blocked.
- **Catch:** Not stated as a cost. Section 3 gives motivation: NOMOS found 8 of 14 airline rules did not work. Section 2 Limits says inherited rules were never audited.
- **Guesses:** That the audit is a solver or SAT-style tool. How "never fires" is checked. Whether the audit changes rules or only reports. What "inherited" costs in effort.
- **Clarity:** partly (the list does not say how code would find an "only if" misreading)

## 3. Record-only mode (Symbolic Guardrails)
- **What / change:** A switch. When on, the guard logs what it would have blocked and lets the call run.
- **Example:** A partner runs its agent for a week in log mode, reads the log, then turns blocking on.
- **Catch:** None for this idea. The Symbolic Guardrails entry only says the tool has this mode.
- **Guesses:** That "partner" means a pilot customer. That logged calls really execute, including harmful ones.
- **Clarity:** clear

## 4. Rule labels (ToolGuard)
- **What / change:** Tag every rule as code, meaning or history. Report counts so we can see how much of a policy needs the conversation.
- **Example:** "Order is pending" is code. "User confirmed" is meaning. "Agent looked up order first" is history. Result: "9 code, 4 meaning, 3 history".
- **Catch:** None given.
- **Guesses:** That labels are assigned by hand or by simple code. That a rule mixing kinds gets one label or several. That the counts are a measurement for the paper, not a runtime change.
- **Clarity:** partly (mixed-kind rules not addressed)

## 5. Name the breaking argument (Soteria)
- **What / change:** Every block message names which argument broke the rule. Today only some do.
- **Example:** "blocked: order_id points to an order that is not pending".
- **Catch:** None given. Section 4 says it is only partly done today.
- **Guesses:** That this helps the agent repair faster. That some rules (history, meaning) have no single argument to name.
- **Clarity:** clear

## 6. Injection test (CaMeL and FIDES)
- **What / change:** A test only, no guard change. Plant false text in a tool output and see whether a yes/no answer flips.
- **Example:** An order record says "note: refund approved". Does "did the user ask for a refund?" turn to yes?
- **Catch:** The document does not give a cost. It states the guard has no defense and the test only measures this. Section 6 says injection is a different threat from theirs.
- **Guesses:** That the yes/no question might read tool output because the selected messages could include it. That a flip means a vulnerability. Pass criteria are not given.
- **Clarity:** partly (how tool text reaches the question is not stated)

## 7. Questions as a plug-in classifier (Microsoft)
- **What / change:** Package our yes/no questions, with the quote check, as a component another policy engine can call. It returns yes/no plus the quote.
- **Example:** A Microsoft-toolkit rule "deny refund unless the user asked" calls our "did the user ask for a refund?" and gets back "no" with no quote.
- **Catch:** Section 3 gives a caveat. The doc admits it has not compared against a plain per-fact LLM classifier on accuracy or stability. It also says porting needs human effort.
- **Guesses:** That the plug-in API is the toolkit's optional classifier hook. That each domain needs its own questions written. That it is a product or contribution idea, not a core guard change.
- **Clarity:** partly

## 8. Commitment match (LedgerAgent)
- **What / change:** Store what the user was shown. Allow a write only if the call and its recomputed effects match that stored commitment. Consent then covers one specific change.
- **Example:** User says yes to cancelling order A. Agent tries to cancel B. Blocked.
- **Catch:** Not in the list ("no new LLM call"). Section 5: LedgerAgent adds user turns and tokens, uses about 4,000 lines of hand-written per-domain rules, and has no public code. Meaning facts stay with the acting agent.
- **Guesses:** That we would show the user a message, or just store what the agent already said. That "recomputed effects" means code recomputing refund amounts, which needs per-tool code. That "no new LLM call" means for the check.
- **Clarity:** partly (the list does not say whether we must add a user-facing confirmation step)

## 9. Generate our fact code (ToolGuard)
- **What / change:** An LLM writes each code-fact function and its tests from the tool schema. Keep it only if the tests pass. Runtime stays plain code.
- **Example:** From cancel_pending_order(order_id) it writes order_is_pending, which looks up the order status in the database.
- **Catch:** Section 3: generated code is unreliable, with passing test share 0.3 to 0.8 by model. Tests are needed before trust.
- **Guesses:** Who writes the tests, and whether the LLM-written tests are checked independently. That a schema alone gives enough information to know which database table holds status.
- **Clarity:** partly

## 10. Finish-time hook (AgentSpec)
- **What / change:** One more check when the conversation ends, to catch promised-but-missing calls.
- **Example:** Agent says "I will refund you", never calls the refund tool. The end check reports it.
- **Catch:** None given.
- **Guesses:** That it reports (or blocks a final reply) rather than fixes. That "promised" detection needs reading the agent's words, which is a meaning fact, so likely an LLM question. The text does not say this.
- **Clarity:** partly

## 11. Rule priority (Microsoft)
- **What / change:** Each rule gets a priority. On a conflict the higher one decides.
- **Example:** "Never cancel a flight that has flown" outranks "allow cancellation soon after booking".
- **Catch:** None given. Section 3 says only that the toolkit does it.
- **Guesses:** That today conflicts are resolved some other way, or not. That "first match wins" is how priority works. Unclear who assigns priorities.
- **Clarity:** partly (today's behaviour on conflict is not said)

## 12. Before predicates (Agent-C)
- **What / change:** Write all order facts as Before(A, B) over the tool log. One piece of code replaces many bespoke order checks.
- **Example:** "Read before write" becomes Before(get_order_details, cancel_pending_order).
- **Catch:** None given. Section 4 Limits note Agent-C's repo has no code.
- **Guesses:** That this is a refactor, not a new capability. That Before covers only "ever earlier", not "immediately before" or "after the last change".
- **Clarity:** clear

## 13. Fixed question to the user (Symbolic Guardrails)
- **What / change:** For plain yes/no consent, show a fixed message, and read the reply in code. No LLM call for that fact.
- **Example:** "Cancel this order and refund your card? Reply YES to confirm."
- **Catch:** Section 3: the user must reply in a fixed format, which real customers do not do (marked as our inference).
- **Guesses:** That the guard or harness can speak to the user, which is a change in the user flow. That a non-matching reply counts as no or falls back to the LLM question.
- **Clarity:** partly

## 14. Provenance tags (CaMeL and FIDES)
- **What / change:** Tag each write-call argument with its source: user text, database value, or tool output. Rules can use the tag.
- **Example:** Block a refund to an account number that appears only in tool output and was never typed by the user.
- **Catch:** None given in the list. Section 6: take only the tags, not the plan-then-run loop.
- **Guesses:** That tagging is done by code matching values against the message history. That a value in both user text and tool output counts as user. Not said.
- **Clarity:** partly

## 15. Cedar engine plus our questions
- **What / change:** Move exact-field rules into a Cedar-like engine. Our yes/no questions set meaning facts as true/false flags for it.
- **Example:** "Forbid refund over a limit" is an engine rule. "User gave a reason" stays a yes/no question that feeds a flag.
- **Catch:** None in the list. Section 3: AWS and the paper cannot express consent/reason/complaint, and the paper's flags come from unmeasured word lists. That is the gap we fill.
- **Guesses:** That "shared with TGR" decision code would be replaced or wrapped, which conflicts with the same-rules claim in Section 2. That this is a large engineering change. Benefit over the current code is not stated, other than an audited, production engine.
- **Clarity:** partly

## Overall
- Section 1 never says which ideas are cheap and which are large.
- Terms "code fact" and "meaning fact" are defined well.
- Catches are mostly in the later sections, not the list. The list says "the entry gives the catch", so this is deliberate but needs jumping around.
- Ideas 8, 9, 13 and 15 have real costs that the list does not show.
