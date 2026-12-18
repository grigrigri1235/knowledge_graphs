# P5 — Fable: the floor

## 1. Is the proposal sound?
Yes. I back it. The old floor mixed up two things: "a write ran on this item" and "this approval is used up". One approval often covers several different changes to one item. That holds in any domain (title, then assignee of one ticket).

The same-tool floor still stops the repeat: a second call of the same tool on the same item needs a new "yes".

Failure modes:
- **Broad early "yes" covers a later, unapproved change by another tool.** The judge sees this call's key args and the approval text. Fails only if the judge is careless.
- **One generic tool for everything** (`update_record(id, fields)`). Same-tool then equals any-write. Today's behaviour returns. Safe, annoying.

## 2. Alternatives
- **No floor:** rejected. A repeated call could reuse the old "yes". The judge cannot see that the first call already ran, because tool calls are cut from the window.
- **Floor on same tool and same key-arg values:** rejected. "Change to flight A", run, then "change to flight B" would slip under the floor.
- **Let the question handle it:** not alone. Code should stop repeats; the judge should check coverage.

## 3. Recommendation
1. Floor = last executed call of the **same tool** on the same target id. Creates: unchanged.
2. Everything else in agreed2.md stays: cap 8, latest mention with a user reply, one retry from the earliest mention.
3. Question wording: "Did the user approve **this** change (args below)?"
4. Rerun the $0 measurement. Expected: airline write fallback near retail's. Not checked.

## Uncertainty
How well a small judge rejects a broad "yes" that does not cover this call. Needs a test with planted cases.
