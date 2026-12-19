# Phase 1: Fable

## Q23. Second example for the question path
Decision: A. Add C1.r6 as a short second example.
- The question path is one of the three places an LLM is used.
- C1.r6 sits on the same action as C3.r5 (update_reservation_baggages). So it is the same call seen twice, not a second story.
- The run-time conversation already holds the user's "Yes, please make those changes". The window and the quote check can be shown on it.
- Keep it small: one box in stage 1, one short paragraph in run time. Label the answer as illustrative, because a fake backend answered.
Confidence: high.
Change my mind: if the short version goes over 6 pages, keep it in the full version only.

## Q24. The baggage block
Decision: A. Mechanics only, on the real case.
- Showing what the guard read and computed is not a claim.
- A made-up case next to a real rule looks staged.
- One caveat sentence: whether the stored cabin was right at that moment is not checked.
- Show that the tool result and a fresh read both still say basic economy.
- Reword outline 6.2: "the call says 0, the guard computes 1". Drop "under-charge"; it is a verdict.
Confidence: medium-high.
Change my mind: if the caveat needs more than one sentence to be honest, switch to B and label the case as made up.

## Q25. Testing in the full version
Decision: A. One paragraph, full version only, no numbers.
- How the code is checked is part of the engineering the user asked for.
- The tripwire on v4 file reads backs the main goal (no hand-made files per domain).
- State what each check shows, not that it passed. "Passed" is a result claim.
Confidence: high.
Change my mind: if the p12 review finds the listed checks do not hold as described, cut the paragraph down to what was verified.

## Q13. Dropped-rule gate
(a) Yes. Any dropped rule fails the run with its own exit code. Files are still written, as with the stub gate.
- A drop is the one fail-open path. A list nobody must read is not a safeguard.
- The outline (7.2, 7.4) already says so.

(b) Yes. Status other than "complete", any lost sentence, or zero compiled rules fails the run. This keeps the earlier council decision: the run still compiles and writes its files, then exits non-zero.

(c) Yes, they count. A respond rule dropped on purpose still leaves replies unchecked. Give it its own reason in the list so a person can tell it apart.

(d) The gate must also:
- Delete the old summary.json and compiled/ at the start of a run (F2).
- Set `failed` from every gate and from validator problems, and list all reasons (F3).
- Gate on the rule-drop count too, not only the `dropped_rules` list (F5).
- Not gate on uncited sentences. Many carry no rule (F4).
- The e2e script should refuse a failed folder (not checked whether it does).

Confidence: high on (a), (b), (d). Medium on (c).
Change my mind on (a), (b): if drops turn out common with the real model, a hard fail stops every run. Then a small stated limit beats zero.
Change my mind on (c): if most real runs have on-purpose respond drops, stub those rules or add an accept flag.
