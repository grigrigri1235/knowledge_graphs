# Sonnet, phase 1

Based on the review text and agreed.md. I did not read the cited code.

## Q1 (no lets the step through)
Decision: A, plus the runtime belt.
Reason: Only A closes all three paths, including (c).
The runtime code can then assume "no" blocks.
Cost is small: 0 of 22 sites are affected today.
B leaves (c) open. C leaves everything open.
Confidence: medium-high.
Would change my mind: if the model often writes NOT forms and rewording fails to fix them, so many rules stub.

## Q2(c) (respond rule with stubbed fact)
Decision: yes. Stage 2 drops and lists it.
Reason: agreed.md already chose drop for respond rules with a broken fact, because a stub blocks every reply.
The same reasoning holds in Stage 2.
Stage 1 and Stage 2 should not differ.
With Q2(b), the drop fails the run, so it is not hidden.
Confidence: high.
Would change my mind: a case where dropping a respond rule removes a safety check that blocking all replies would have kept.

## Q3 (helper catches its own errors)
Decision: C. Refuse `try` in helpers. `raise` stays.
Reason: A raised error already gives the blocking value.
A catch can only keep that result or move it toward allow.
A is only a prompt line, so the model can ignore it.
B needs a check that a handler ends in `raise`, which is more code and has no gain over C.
Two tests flip, which is cheap.
Confidence: medium-high.
Would change my mind: a real helper that needs try for a valid reason, such as parsing optional input. 0 of 7 saved helpers use it.

## Q4 (no, then unclear, on allow-when-unclear)
Decision: yes. After a "no" on call 1, an unclear call 2 gives "no".
Reason: reask_proposal.md already says to make this case block.
Call 1 saw a real "no". An unclear wider read is weaker evidence than that.
Confidence: high.
Would change my mind: data that call 2's unclear answers are mostly noise on long windows and cause many wrong blocks.

## Q5 (stale stand-in answers)
Decision: A. Edit now, keep the run folders as the record at 179957e, do not recompile them.
Reason: The report claims nothing from stand-in numbers.
Waiting only delays fixes.
A new run needs fresh answers anyway.
Condition: record the commit in the report notes, so the folders are not mistaken for current output.
Confidence: high.
Would change my mind: the report needs to cite or re-render numbers from those folders.
