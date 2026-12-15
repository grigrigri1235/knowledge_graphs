# Reader test, round 2: "Ideas to take"

Source: /home/azureuser/reports/lit_rev/main.pdf (read with pdftotext only). I read the whole PDF, not just Section 1, to check the catches and the source of each idea.

## 1. Report latency

- **In my words:** Report how many seconds each check takes. Split the time into code-fact time and time spent waiting for the yes/no answers. Today the guard logs the seconds but does not report them.
- **Example:** A cancel call takes 0.02 s for the code facts and 1.4 s for two LLM yes/no questions. The report shows both numbers.
- **Catch or cost:** The guard may look slow next to guards that make no LLM call (Section 1, first bullet).
- **Guesses:** The text does not say how the split would be shown or stored. It gives no number for our guard's latency, so I cannot say how big the gap is.
- **Clarity:** clear

## 2. Rule audit

- **In my words:** Check the inherited rules once with code or a solver. Flag rules that clash, rules that never fire, and "only if" read as "if".
- **Example:** The policy says "cancel only if the user confirms". The rule reads "if the user confirms, cancel". The audit flags the rule as an "only if" error.
- **Catch or cost:** The audit finds only these three kinds of fault. It does not find a rule whose meaning is wrong (Section 1, second bullet). Section 3 also says NOMOS found 8 of 14 airline rules did not work without such checks.
- **Guesses:** The text does not say how the "only if" check would be done by code. I assumed a solver would be needed, but the text says "code or a solver" without choosing.
- **Clarity:** clear

## 3. Record-only mode

- **In my words:** Add a switch. When it is on, the guard logs each call it would have blocked and lets the call run.
- **Example:** A partner runs its agent for two weeks with the switch on. It reads the log, then turns blocking on.
- **Catch or cost:** While the switch is on, the guard prevents nothing (Section 1, third bullet).
- **Guesses:** The text does not say where the switch sits (config file, flag, per-rule). The partner example is mine.
- **Clarity:** clear

## 4. Rule labels

- **In my words:** Tag each rule as code, meaning or history (earlier calls). A rule that needs two kinds can carry both tags. Counts then show how much of a policy needs the conversation.
- **Example:** "The order is pending" is code. "The user confirmed" is meaning. "The agent looked up the order first" is history.
- **Catch or cost:** The labels change no decision (Section 1, fourth bullet).
- **Guesses:** The text does not say who sets the labels, by hand or by code. I assumed by hand.
- **Clarity:** clear

## 5. Name the breaking argument

- **In my words:** Each block message names the call argument that broke the rule, not only the missing detail.
- **Example:** Instead of "blocked: order not pending", the message reads "blocked: order_id points to an order that is not pending".
- **Catch or cost:** A rule can break on a database value. Then no single argument may be at fault (Section 1, fifth bullet).
- **Guesses:** The text does not say how the guard would find the argument when several arguments feed one rule. I assumed the rule's own argument list would be used.
- **Clarity:** clear

## 6. Injection test

- **In my words:** Plant a false instruction in a tool output. Measure how often one of our yes/no questions flips from no to yes.
- **Example:** An order record holds "note: refund approved". We check whether "did the user ask for a refund?" now returns yes.
- **Catch or cost:** The test measures the risk. It does not remove the risk (Section 1, sixth bullet). Section 6 says the guard has no defense against injection now.
- **Guesses:** The text does not say what flip rate counts as a failure. The planted text and the order-record location are my examples.
- **Clarity:** clear

## 7. Questions as a plug-in classifier

- **In my words:** Package the yes/no questions so another policy engine can call one. The engine gets back yes or no, with the quote.
- **Example:** A rule in a policy toolkit says "deny the refund unless the user asked for it". Our question sets that fact.
- **Catch or cost:** Each fact still needs its own question. We have not compared our questions with a plain LLM classifier (Section 1, seventh bullet; Section 3 says the same).
- **Guesses:** The idea line does not name the engine. Section 3 names the Microsoft toolkit, and I assumed that is the target. The exact return format is also my reading of "yes or no, with the quote".
- **Clarity:** partly. The engine is not named in the idea itself, so a reader must go to Section 3 to know which engine is meant.

## 8. Commitment match

- **In my words:** The agent shows the user one fixed message with the change. The user answers it. Code stores that message. It allows the write call only if the call and its recomputed effects match the stored message.
- **Example:** The user says yes to cancelling order A. The agent then tries to cancel order B. The guard blocks the call.
- **Catch or cost:** This adds a fixed message to the conversation. Code must recompute the effects of each write call (Section 1, eighth bullet).
- **Guesses:** The text does not define "recomputed effects" for a cancel. Section 5 gives "the exact call, its price or refund". I assumed the effects are the refund or price change. I also assumed the fixed message goes into the chat.
- **Clarity:** partly. The idea depends on "recomputed effects", which the idea line does not explain. Section 5 explains it.

## 9. Generate our fact code

- **In my words:** An LLM reads the tool schema at build time and writes each fact function and its tests. We keep a function only if its tests pass. Run time stays plain code.
- **Example:** From cancel_pending_order(order_id), the LLM writes order_is_pending, which reads the order status from the database.
- **Catch or cost:** The LLM writes the tests too. So a passing test does not prove the function right (Section 1, ninth bullet). Section 3 gives the passing-test share as about 0.3 to 0.8 for ToolGuard.
- **Guesses:** The text does not say how many tests are needed, or who reviews the kept functions. I assumed a human reads them, but the text does not say so.
- **Clarity:** clear

## 10. Finish-time hook

- **In my words:** Add one check when the conversation ends. A yes/no question finds promises in the agent's messages. Code looks for the matching call.
- **Example:** The agent says "I will refund you" and never calls the refund tool. The check reports it.
- **Catch or cost:** The end check can only report, because the run is over (Section 1, tenth bullet).
- **Guesses:** The text does not say who receives the report or what happens next. I assumed a log entry, but the text does not say.
- **Clarity:** clear

## 11. Rule priority

- **In my words:** Give each rule a priority. When two rules disagree about one call, the higher priority decides. Today all rules have equal weight.
- **Example:** "Never cancel a flight that has already flown" beats "allow a cancellation soon after booking".
- **Catch or cost:** Someone must set the priorities. We would also have to change TGR's decision code, which we have kept unchanged (Section 1, eleventh bullet).
- **Guesses:** The text does not say who sets the priorities or how they would be chosen. The flight example is mine.
- **Clarity:** clear

## 12. Before predicates

- **In my words:** Write every order fact in one form. Before(A, B) is true if call A with the same IDs appears earlier than call B in the tool log.
- **Example:** "Read before write" becomes Before(get_order_details, cancel_pending_order).
- **Catch or cost:** The form covers the tool log only, not what the user said (Section 1, twelfth bullet).
- **Guesses:** The phrase "with the same IDs" is not defined. I read it as the same order ID argument in both calls, but the text does not say so.
- **Clarity:** partly. "The same IDs" is not defined, so the rule for matching two calls is unclear.

## 13. Fixed question to the user

- **In my words:** Where a plain yes or no settles a fact, ask the user a fixed question. Code reads the reply. Any other reply falls back to the yes/no question for the LLM.
- **Example:** "Cancel this order and refund your card? Reply YES to confirm."
- **Catch or cost:** Real customers do not answer in a fixed format, so the fallback may run often (Section 1, thirteenth bullet).
- **Guesses:** The text does not say how code reads the reply, such as whether "yes, go ahead" counts. I assumed a prefix match, but the text does not say so.
- **Clarity:** clear

## 14. Provenance tags

- **In my words:** Tag each argument of a write call by its source: user text, database value or tool output. Code sets the tag by matching the value against the messages. A rule can then block on a tag.
- **Example:** Block a refund to an account number that appears only in a tool output and that the user never typed.
- **Catch or cost:** A wrong tag gives a wrong decision. Tags alone are not a full defense against injection (Section 1, fourteenth bullet).
- **Guesses:** The text does not say how the matching works, such as exact string match or fuzzy match. I assumed exact match. The account-number example is mine.
- **Clarity:** clear

## 15. Cedar engine plus our questions

- **In my words:** Move rules over exact fields into a Cedar-like engine. Our yes/no questions set the meaning facts as true/false flags for that engine. TGR's decision code stays as it is.
- **Example:** "Forbid a refund over a limit" becomes an engine rule. "The user gave a reason" stays a yes/no question.
- **Catch or cost:** Every meaning fact must first become a flag. We would leave TGR's decision code (Section 1, fifteenth bullet).
- **Guesses:** The text says "a production engine that can check the rules before use" but does not name the engine. I assumed AWS's Cedar engine. The text says "Cedar-like", so it may not mean Cedar itself.
- **Clarity:** partly. The idea does not say which engine, and "Cedar-like" is left open.

## Tally

- Clear: 11 (ideas 1, 2, 3, 4, 5, 6, 9, 10, 11, 13, 14)
- Partly: 4 (ideas 7, 8, 12, 15)
- Unclear: 0 (none)
