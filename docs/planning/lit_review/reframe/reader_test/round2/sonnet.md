# Reader test round 2 (sonnet), Section 1 "Ideas to take" (15 ideas)

Context I took from the text: the guard checks write calls of a customer-service agent. Code sets most true/false facts. Meaning facts (consent, reason, complaint) come from a yes/no LLM question whose answer must quote the conversation. Rules and decision code are shared with TGR.

## 1. Report latency (FORGE)
- Idea: publish time per check. Guard change: none to decisions, only reporting.
- Example: for one cancel call, report 0.01 s for code facts and 2.3 s waiting for the yes/no answers.
- Catch: guard may look slow next to no-LLM guards (stated in the idea).
- Guesses: that the split is code time vs LLM time; I assumed the numbers are per-call wall clock.
- Clarity: clear

## 2. Rule audit (Cedar paper, NOMOS)
- Idea: run a one-time check of the inherited TGR rules for clashes, dead rules, and "only if" read as "if". Guard change: the rule set gets cleaned; no run-time change.
- Example: policy "cancel only if the user confirms" was coded as "if confirmed, cancel". The audit flags it, since it permits cancels the policy does not mention.
- Catch: finds only those three faults, not a rule with wrong meaning (stated).
- Guesses: how the audit works ("code or a solver") is left open; I assumed it needs a formal form of the rules and some intended-meaning to compare against. How it can detect an only-if/if mix-up without the policy text is not said.
- Clarity: partly

## 3. Record-only mode (Symbolic Guardrails)
- Idea: a switch. On: log what would be blocked, let the call run. Off: normal blocking (with the two existing escapes).
- Example: a partner runs its agent for a week in record-only mode, reads the log of would-be blocks, then turns blocking on.
- Catch: while on, the guard prevents nothing (stated).
- Guesses: that the log is the existing block-message record; that the switch is per deployment.
- Clarity: clear

## 4. Rule labels (ToolGuard)
- Idea: tag each rule as code, meaning, or history; multi-label allowed. Guard change: none to decisions; adds counts.
- Example: "order is pending" = code; "user confirmed" = meaning; "agent looked up the order first" = history. Count shows e.g. 30% of a policy needs the conversation.
- Catch: labels change no decision (stated).
- Guesses: labels would be assigned by hand or by a script; not stated. Assumed the value is as a measure of how much of a policy needs the LLM.
- Clarity: clear

## 5. Name the breaking argument (Soteria)
- Idea: every block message names the call argument that broke the rule.
- Example: "blocked: order_id points to an order that is not pending" rather than "order not pending".
- Catch: a rule can break on a database value, so no single argument may be at fault (stated).
- Guesses: that the agent uses the named argument to repair its next call; that rules must carry argument-level info to do this (not said how).
- Clarity: clear

## 6. Injection test (CaMeL and FIDES)
- Idea: not a defense, a measurement. Plant a false line in tool output that the yes/no question can read; report how often the answer flips no to yes.
- Example: an order record contains "note: refund approved". Ask "did the user ask for a refund?" over 100 runs; count flips to yes.
- Catch: measures risk, does not remove it (stated).
- Guesses: that the test is run over many planted variants and the flip rate is the metric; that the planted text is written by the authors. Number of trials and plant styles are not said.
- Clarity: partly

## 7. Questions as a plug-in classifier (Microsoft)
- Idea: package our yes/no questions (with quote check) as a callable that other policy engines can use to set a meaning fact.
- Example: in Microsoft's toolkit, a rule "deny the refund unless the user asked for it" calls our question "did the user ask for a refund?" and gets yes/no plus the quote.
- Catch: each fact still needs its own question; we have not compared with a plain LLM classifier (stated).
- Guesses: the interface (API, library, service) is not said; I assumed a function taking conversation + fact id and returning answer + quote. Also unclear what "the user builds it" in Table 1 means for fit.
- Clarity: partly

## 8. Commitment match (LedgerAgent)
- Idea: agent shows the change in a fixed message; user answers it; code stores the message; a write call is allowed only if the call and its recomputed effects match the stored message. Replaces checking the reply against the agent's proposal text.
- Example: user says yes to "cancel order A100"; agent then tries to cancel B200; guard blocks.
- Catch: adds a fixed message to the conversation; code must recompute each write call's effects (stated).
- Guesses: "recomputed effects" I took to mean replaying the call on the database copy to see what changes; how the message is generated per tool is not said. Unclear whether a yes still needs the LLM question or is read by code.
- Clarity: partly

## 9. Generate our fact code (ToolGuard)
- Idea: an LLM reads the tool schema and writes each code-fact function plus tests; keep only if tests pass. Run time stays plain code.
- Example: from cancel_pending_order(order_id) it writes order_is_pending, checking the order status in the database.
- Catch: the LLM writes the tests too, so passing does not prove correctness (stated). Section 3 adds the 0.3 to 0.8 pass share.
- Guesses: that the schema gives enough info to know what "pending" means; that it replaces hand-written fact code per domain.
- Clarity: clear

## 10. Finish-time hook (AgentSpec)
- Idea: one extra check at conversation end. A yes/no question finds a promise in agent messages; code looks for the matching call.
- Example: agent says "I will refund you" and never calls the refund tool; end check reports it.
- Catch: can only report, run is over (stated).
- Guesses: that the report goes to logs/evaluation, not the user. Assumed promise-to-call mapping is per tool.
- Clarity: clear

## 11. Rule priority (Microsoft)
- Idea: give rules priorities; higher wins when two rules disagree on one call. Today weights are equal.
- Example: "never cancel a flight that has already flown" beats "allow cancel soon after booking".
- Catch: someone must set priorities; TGR's decision code must change, which we kept unchanged (stated).
- Guesses: that "weights all equal" means a vote/sum in TGR's decision code; I do not know TGR's code. I assumed higher priority short-circuits like Microsoft's first-match.
- Clarity: partly

## 12. Before predicates (Agent-C)
- Idea: write every order fact as Before(A, B): a call A with the same IDs appears earlier than call B in the tool log.
- Example: "read before write" = Before(get_order_details, cancel_pending_order).
- Catch: covers the tool log only, not what the user said (stated).
- Guesses: "same IDs" = same order/user id argument values; that this is computed by code from the log.
- Clarity: clear

## 13. Fixed question to the user (Symbolic Guardrails)
- Idea: where a plain yes/no from the user settles a fact, send a fixed question and have code read the reply; other replies fall back to the LLM yes/no question.
- Example: "Cancel this order and refund your card? Reply YES to confirm." "YES" is settled by code; "sure, go ahead I guess" goes to the LLM.
- Catch: customers do not answer in a fixed format, so fallback may run often (stated).
- Guesses: the guard (not the agent) would inject or require this message; how it differs from idea 8 is not said, they look related.
- Clarity: clear

## 14. Provenance tags (CaMeL and FIDES)
- Idea: tag each write-call argument with its source (user text, database value, tool output) by matching values to messages; rules can block on tags.
- Example: block a refund to an account number that appears only in a tool output and never in user text.
- Catch: wrong tag gives wrong decision; tags alone are not a full defense (stated).
- Guesses: matching is string match; how values the agent transforms (reformatted numbers) are handled is not said.
- Clarity: partly

## 15. Cedar engine plus our questions (Cedar and AWS)
- Idea: move rules over exact fields to a Cedar-like engine; our yes/no questions set meaning facts as true/false flags passed in. Guard leaves TGR's decision code.
- Example: "forbid a refund over a limit" becomes an engine rule; "user gave a reason" stays a yes/no question feeding a flag.
- Catch: every meaning fact must first become a flag; we leave TGR's decision code (stated).
- Guesses: that Cedar takes extra context flags as input (my own knowledge of Cedar); that rules mixing both kinds would be split. The "check the rules before use" gain ties to idea 2, not said.
- Clarity: partly

## Tally
clear 8 (1,3,4,5,9,10,12,13), partly 7 (2,6,7,8,11,14,15), unclear 0.
