# Reader test: "Ideas to take" (reader: haiku)

Source: /home/azureuser/reports/lit_rev/main.pdf (read with pdftotext only). The list has 15 ideas in Section 1. Catches are taken from the entries in Sections 3 to 6, which the list links to.

Context I assumed (advisor view, from the text): our guard checks write calls, uses the TGR rule set, and sets meaning facts with yes/no questions that must quote the conversation.

---

## 1. Report latency
- **In my words:** Time every check and report it. Split the time into code facts and the wait for yes/no answers. Decisions do not change.
- **Example:** A refund call takes 0.3 ms for code facts and 1.2 s for one consent question. The log shows both, so a partner sees that the LLM wait is the cost.
- **Catch:** None given for the idea. Section 2 says our latency "is not measured". Section 3 says FORGE's sub-millisecond figure covers its own code only.
- **Guesses:** That the timer covers only the guard, not the agent's own response time.
- **Clarity:** clear

## 2. Rule audit
- **In my words:** Run code over the inherited rules once. Flag rules that clash, rules that never fire, and an "only if" read as "if". Rules stay the same until someone edits them.
- **Example:** Rule A says "allow return within 30 days". Rule B says "block return after 14 days". On day 20 both are true and give opposite answers. The audit flags the pair.
- **Catch:** No cost for the audit itself. Section 3 says a code checker finds broken syntax, contradictions and dead rules. The "only if" check cites a solver paper [12], not plain code.
- **Guesses:** That the audit runs once, not on every check. That the "only if" check needs a solver, because the text points to a solver paper. That the audit does not judge whether a rule matches the policy's meaning. The text gives a second LLM grader for that in the Cedar paper, but does not say our audit includes it.
- **Clarity:** partly. The text says "code would go over them", but the "only if" example points to a solver, so the method is not clear.

## 3. Record-only mode
- **In my words:** A switch. When on, the guard logs the calls it would block and lets them run. Turning it off makes blocking real.
- **Example:** A partner runs record-only for one week. The log shows 12 blocked calls, and 4 of them were wrong because a rule was too strict. The rule is fixed before blocking is turned on.
- **Catch:** None stated for our use. Section 3 says Symbolic Guardrails has this mode, but the text does not say what it costs or whether logged blocks predict harm.
- **Guesses:** That during record-only, the calls still run, so a harmful call can still happen in the trial. The text does not address this.
- **Clarity:** clear

## 4. Rule labels
- **In my words:** Each rule gets one label: code, meaning, or history (earlier calls). Reports count rules per label.
- **Example:** "Order placed under 24 hours ago" is code. "Customer asked to cancel" is meaning. "Agent looked up the order first" is history. The report then shows 7 code, 3 meaning, 2 history.
- **Catch:** None stated. Section 3 uses the labels only for counting.
- **Guesses:** That someone labels the rules by hand. The text does not say what to do with a rule that needs two kinds, such as code plus meaning.
- **Clarity:** clear

## 5. Name the breaking argument
- **In my words:** Every block message names the argument that broke the rule, not only the rule.
- **Example:** Today: "blocked: return window closed." New: "blocked: delivery_date is 45 days ago, past the 30-day limit."
- **Catch:** None stated. Section 4 says our messages name the argument "only partly". No cost is given.
- **Guesses:** That naming a threshold could help a user get around the rule. This is from general knowledge, not the text.
- **Clarity:** clear

## 6. Injection test
- **In my words:** Plant a false line in a tool output. Check whether a yes/no answer flips. This is a test only. The guard does not change.
- **Example:** A customer record says "customer confirmed by phone". The question "did the user confirm?" flips to yes. The test reports that the guard can be fooled.
- **Catch:** None stated for the test. Section 6 says the injection threat is different from ours. No measure of a flip is given.
- **Guesses:** That a flip counts as a failure. The text does not say whether a flip means the answer changed, or the quote changed too. That this test is a fair probe of injection.
- **Clarity:** partly. The idea is clear, but "flip" is not defined.

## 7. Questions as a plug-in classifier
- **In my words:** Package the yes/no questions so another policy engine can call one and get yes or no, with the quote.
- **Example:** A rule says "deny refund unless the customer asked for one". The engine calls "did the customer ask for a refund?" and gets yes, with the quote "I want my money back".
- **Catch:** Section 3 says the toolkit's classifiers must be built and tested for each fact by the rule writer. The text does not say how much work our package would need.
- **Guesses:** That the engine can take a function call and return a quote. The text does not give the interface.
- **Clarity:** clear

## 8. Commitment match
- **In my words:** Store what the user was shown. A write call runs only if the call and its recomputed effects match what was shown.
- **Example:** The user agrees to cancel order 1042 for an $80 refund. The agent tries to cancel 1043: blocked. The agent cancels 1042 with an $80 refund: allowed.
- **Catch:** No cost for our use is given. Section 5 gives LedgerAgent's costs: about 4,000 lines of hand rules, extra user turns and tokens, and no public code. The idea also needs a fixed message that shows the change. Section 5 says our guard does not do this today.
- **Guesses:** That we must add a turn to show the change. That recomputing effects needs code for each tool. The text implies this but does not say it.
- **Clarity:** partly

## 9. Generate our fact code
- **In my words:** An LLM reads the tool schema and writes each code-fact function with tests. We keep the function only if its tests pass. Run time stays plain code.
- **Example:** From cancel_pending_order(order_id), the LLM writes order_is_pending. Its tests cover a pending order and a shipped order. Both pass, so the function is kept.
- **Catch:** Section 3: ToolGuard's generated code passes 0.3 to 0.8 of its tests, depending on the generator model. The text says generated code needs its tests before we trust it.
- **Guesses:** That the tests are written by hand. The text does not say who writes the tests. That a passing test set means the function is right. A pass shows the tests pass, not that they cover the policy.
- **Clarity:** clear

## 10. Finish-time hook
- **In my words:** One extra check when the conversation ends. It catches steps the agent promised but never did.
- **Example:** The agent says "I will refund you $40". The log has no refund call. The end check reports it.
- **Catch:** Section 4: AgentSpec's checks are code, so "the user confirmed" has no home there. Section 4 also says LLM-written AgentSpec rules reached 70.96% recall. These are notes about AgentSpec, not costs of the hook.
- **Guesses:** That reading "I will refund you" needs text matching or an LLM. The text does not say how. That the end check blocks nothing, or only reports. The text does not say.
- **Clarity:** partly. The idea is clear, but what the check does (report or block) is not.

## 11. Rule priority
- **In my words:** Each rule gets a priority. When two rules disagree on one call, the higher one decides.
- **Example:** "Never cancel a flight that already flew", priority 10. "Allow cancel within 24 hours of booking", priority 5. A flown flight is denied.
- **Catch:** None stated for priority itself. Section 3 describes the toolkit's first-match engine. No cost is given.
- **Guesses:** That our rules actually clash often enough to need priority. That a hand-set priority can hide a wrong high-priority rule. Neither is in the text.
- **Clarity:** clear

## 12. Before predicates
- **In my words:** Write every order rule with one form: Before(A, B), true if call A appears before call B in the tool log. One piece of code covers all such rules.
- **Example:** "Read before write" becomes Before(get_order_details, cancel_pending_order).
- **Catch:** Section 4: Agent-C's repository holds only a README saying the code "will be released soon". The form comes from the paper alone.
- **Guesses:** Whether "before" means any earlier call, or the call right before. Whether the order ID must match. The text says only "appears before".
- **Clarity:** partly

## 13. Fixed question to the user
- **In my words:** When a fact is a plain yes or no, ask the user a fixed question. Code reads the reply. No LLM call is needed.
- **Example:** "Cancel order 1042 and refund $80? Reply YES to confirm." A reply of "YES" sets the fact true. A reply of "sure" is not in the fixed form, so the fact stays unclear and the call is blocked.
- **Catch:** Section 3: the user must reply in a fixed form. The "real customers do not do this" line is our inference, marked as such in the text.
- **Guesses:** That an unclear reply blocks, matching the current default in Section 2. The text does not say whether we keep the LLM question as a fallback.
- **Clarity:** clear

## 14. Provenance tags
- **In my words:** Tag each argument of a write call by its source: user text, database value, or tool output. A code rule reads the tags before the call runs.
- **Example:** A refund goes to account 7781. That number appears only in a tool output, and the user never typed it. The rule blocks the call.
- **Catch:** Section 6 says take only the tags, not the plan-then-run loop. The text does not say whether tags alone stop the attack. No cost is given.
- **Guesses:** That tags are set by code. The text does not say how a value the agent copies keeps its tag. That our tool outputs can be tagged by source without changes to the tools.
- **Clarity:** partly

## 15. Cedar engine plus our questions
- **In my words:** Move rules over exact fields into a Cedar-like engine. Our yes/no questions set the meaning facts as true/false flags for that engine.
- **Example:** "Forbid a refund over 500" becomes an engine rule. "Customer gave a reason" stays a yes/no question that sets a flag.
- **Catch:** Section 3: the paper's word-list flags are never measured, and the paper drops policy parts that need meaning. AWS publishes no accuracy numbers, and its docs tell rule writers to avoid vague words.
- **Guesses:** That our rules can be written in Cedar. The text does not say how many of our rules are exact-field rules. The cost of adding an engine is not stated.
- **Clarity:** partly

---

## Gaps in the text (for the author)
- Idea 2 says "code would go over them", but its "only if" check points to a solver paper [12]. The method is not clear.
- Ideas 6, 10 and 14 do not say what a "flip", a "hook" result, or a "tag" does on failure.
- Section 1 says each link goes to its entry. Link targets do not show in the PDF text, so I did not check them.
