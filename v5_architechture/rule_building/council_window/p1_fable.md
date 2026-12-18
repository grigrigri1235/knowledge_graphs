# P1 — Fable

## Main idea
Find the shortest recent window that **covers** the call's key values. Details are often split over several messages.

## The rule
Inputs: tool schema, call, chat. Nothing is written per domain.
1. **Targets.** Flatten the pending call's args to leaf values. Drop booleans, nulls and schema enums. Keep the args the rule names (see 5); default is all.
2. **Aliases.** Find the earlier tool-output record that holds the target value. Its sibling leaf values are aliases. Agents repeat tool output (a name, a time), not raw ids. Built from data, no field names.
3. **Variants.** By value type only: number (50, 50.0), date and time (a few standard renderings), string (lowercase, strip punctuation). Type comes from the schema or from parsing the value. No fuzzy matching.
4. **Candidates.** The last 8 user/agent messages. Agent messages after the last user message stay in the window but never count for coverage.
5. **Achievable set.** Targets (or aliases) found in the counting candidates. Weight = 1 / (number of user/agent messages in the whole chat containing it). A value said everywhere weighs little. Targets not found in the candidates drop out of the total.
6. **Window.** The shortest suffix whose counting messages cover >= 0.7 of achievable weight. If it starts on a user message, pull in the agent message before it.
7. **Judge.** The question always lists the targets not covered in the window.
8. **Fallback.** Achievable set empty: last 2 user turns. A block tells the agent "restate X, Y and ask". The next attempt matches.

## Trace on the brief example
Candidates 26-33. Achievable: R1, HAT204 (+17:00 from the flight record). Date and card are absent, so they go to the judge's list. Message 32 covers all. Window = 32-33.

## Sub-questions
1. All non-enum leaves. Rarity picks the state-changing values with no hand-made list.
2. A weighted share (0.7) over the window, not one message.
3. See steps 2-3.
4. Yes, user messages count for coverage. The approval question decides whether a bare instruction is enough.
5. One search rule. The offline rule-extraction LLM only picks target args per rule. Approval: all. Right-role id: that one arg. Reason: the target-object id.
6. Failure modes:
   - Too small (paraphrase missed): "no", block, re-ask. Safe, annoying.
   - Too big (a rare value sits 7 messages back): cost only, capped.
   - Stale approval: an old proposal in the last 8 differs in one arg nobody restated. Step 7 shows the judge that gap.
   - Details stated only before the last 8: blocks. Safe.

## Main uncertainty
The 0.7 threshold, the cap of 8 and the alias step are untested. Free-text args (an email body) have no token to match and need the fallback. Not known: how often agents name values found in neither args nor tool outputs (computed totals). The reason predicate fits worst: its anchor is only an object id, so the window can miss a reason given earlier.
