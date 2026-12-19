# Sonnet, phase 1

## Q23. Second example
Decision: A, a short second example (C1.r6, S3), only in the stage-1 and run-time sections.
- The question path is the part with an LLM in the loop. It is the least obvious part, so a reader needs one case.
- C3.r5 shows code only. Without a second case the report implies the pipeline has no run-time model call.
- Keep it to a few lines and one small diagram of item, window, yes/no. Full version only; the short version names the path in one sentence.
Confidence: medium-high. Would change if the page limit of the short version cannot take it, then B for the short version.

## Q24. Baggage block
Decision: A, mechanics only, with one flat sentence that the cabin change may or may not have taken effect.
- B (made-up case) hides the real block. A reader may trust it less.
- A is true and claims nothing: the guard reads the DB, the DB says basic economy, so it expects 1 paid bag.
- The open question shows the guard depends on stored state, which is itself architecture.
Confidence: medium. Would change if the user wants zero real run data in the report; then B.

## Q25. Testing in the full version
Decision: A, one paragraph, no numbers.
- The user asked for the engineering details. How v4 results are proved unchanged is part of the design.
- The tripwire on v4 file reads shows the new code is separate from v4.
- Not in the short version.
Confidence: high. Would change if the full version runs over length and needs a cut. Testing is the first cut.

## Q13. Dropped rules and the run gate
(a) Decision: yes, but by a rate gate, not any single drop. Fail the run (new exit code) when dropped rules are above a set share of rules, and always list each one. One drop with exit 0 is listed in summary.json. Reason: a single drop on a rare action is a real fail-open, but failing on one would make runs brittle with a real model. Compromise: fail on any drop whose action then has no rule at all (the action is fully unchecked). That is the actual harm.
(b) Yes. A lost chunk fails the run (status not complete, or 0 rules). R14 F1 shows a run with 0 rules and exit 0 loads and blocks nothing.
(c) No. Respond rules dropped by policy are on purpose and are excluded from the count. List them apart, so they stay visible.
(d) Also: delete old summary.json and compiled/ at the start of every run, so a stopped rerun cannot leave a stale OK (R14 F2). Print the gate result on a line. Treat uncited sentences as a warning only.
Confidence: medium on (a) threshold, high on (b), (c), (d). Would change if drops turn out common in real runs; then use the rate only.
