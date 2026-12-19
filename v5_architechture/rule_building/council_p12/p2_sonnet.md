# Sonnet, phase 2

## Q1: A plus runtime belt. Accept Fable and Opus.
Mixed-sign use of one question is a stub too (Fable). Unknown polarity is a stub (Opus). Both close paths I had not named.

## Q2(c): yes, drop and list. Accept Fable.
Respond rules only. Stage 2 drops must reach the list the gate reads, or the exit code stays 0 (P12-75). I add this as part of the decision.

## Q3: C plus Opus's prompt line. Accept Opus.
`finally: return 0` and a pre-check returning 0 both pass C. C alone is not enough. Ban `finally` explicitly if `try` is refused as a whole (it is, so the statement goes). The prompt line covers the pre-check case.

## Q4: yes. Accept Opus's wider rule.
Any call 2 that is not a quoted yes keeps "no" (unclear, failed quote, error). on_unclear still applies when call 1 is itself unclear. Fable agrees.

## Q5: A in two batches. Accept Opus.
Batch 1 keeps requests byte-identical, then recompile a scratchpad copy of run 2c as a check. Batch 2 is the prompt edits and P12-14. Name commit 179957e in the report. Never recompile saved folders in place.
