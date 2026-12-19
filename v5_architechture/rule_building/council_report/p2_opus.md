# Phase 2: Opus

## Q23. Second example
Decision: A. Show C1.r6 as a second rule on the same bag-update call. Label its answer as fake.
- Sonnet: full version only. I keep one box line and one run-time sentence in the short version. Sonnet's own reason applies: without a case, the report seems to have no run-time model call.
- I take Sonnet's fallback: if the short version goes over 6 pages, use B there.

## Q24. Baggage block
Decision: A, mechanics only, with the cabin-change request visible. One caveat sentence. Drop the word "under-charge".
- Add Fable's point: the tool result and a fresh read both still say basic economy.

## Q25. Testing
Decision: A, one paragraph, full version only. Say what each check does and when it fails.
- Sonnet's "proved unchanged" is a result claim. Write "a gate fails if any v4 result changes".

## Q13. Dropped-rule gate
(a) Any drop fails the run, with exit 6. Files are still written.
- Sonnet fails only when an action has no rule left. But a drop leaves its own condition unchecked even when other rules remain. Drop C3.r5, and bag updates still have C1.r5 and C1.r6. So bags go out with no fee check, and that gate stays silent.
- Brittleness: since the files are written, the exit code tells a person to look. It does not stop the work. If drops are common with a real model (not checked), add a per-rule accept list signed by a person. Not Fable's "small limit": a limit ignores which rule went.

(b) All agree: fail on status != "complete", on any lost sentence, or on 0 rules.

(c) They count. "On purpose" only means a drop was chosen over a stub, so that replies are not all blocked. The replies are still unchecked. Leaving these drops out makes the gate silent on a known fail-open. List them apart, under the same exit. If every run has them, use the accept list.

(d) Merged:
- Delete the old summary.json and compiled/ at run start (F2).
- `failed` matches the exit code, and every reason is listed (F3).
- Also gate on the rule-drop count (Fable, F5).
- Uncited sentences only warn.
- e2e refuses a failed folder (Fable; not checked).
- Report 7.4: write "the one open door code can see". A rule never written raises no drop.
