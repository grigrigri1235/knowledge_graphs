# P5 — Opus: the floor

## 1. Is the same-tool floor sound?
Yes, and it is general. One approval often covers a bundle of changes to one item, made by different tools. That is normal in any domain: update the address and then the items, or edit a ticket's title and then its assignee. A second call of the same tool on the same item is a new change of that kind, so it should need a new "yes".

Failure modes:
- **Broad early "yes".** The judge only gets the args, so it must find THIS change in the message the user said yes to. If the bundle did not list it, the judge should say "no". The question text must say this outright.
- **Same tool called several times under one approval** (add_item ×3 on one order). The 2nd and 3rd calls hit the floor, so the call is blocked and the agent asks again. That is safe but annoying. I accept it.

## 2. Two more problems in the measurement (both general)
- **Failed writes set the floor.** In M05KNL (7/1), the write was "not completed", yet it still moved the floor. Only a *successful* execution may set the floor. Success means the tool output carries no error flag, or as a backup does not start with "Error".
- **A user message that says the id is skipped.** In 7/0|15 and 7/1|21, the last user message names M05KNL, but the case still fell back. Likely cause: the rule "latest mention with a user reply after it". A user message cannot have a user reply after itself. Fix: a mention in a user message counts by itself. Only agent mentions need a later user reply. This was agreed in round 1 and was lost.

## 3. Recommendation
- **Floor:** the last *successful* call of the same tool on the same target id. Creates keep their current floor.
- **Start:** the latest mention after the floor. A user mention counts by itself. An agent mention counts only if a user message follows it. Pad one message back. The retry from the earliest mention stays as the user decided.
- **Question text:** "Did the user approve this specific change (args below), not only some change?"
- **Next step:** rerun window_rates. The expected result is that the airline write fallback drops from 27% to near 0. If it does not, check the remaining cases one by one.
