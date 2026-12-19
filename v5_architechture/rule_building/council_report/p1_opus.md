# Phase 1: Opus

## Q23. Second example for the question path
Decision: A, as a second rule on the same call, not a second story.
- C1.r6 is on the same action as C3.r5. The same conversation holds the user's "Yes, please make those changes". So one call shows both kinds: a code item reads the DB, a question item asks the LLM. The spine stays one example.
- Stage 1: the C1.r6 question item beside the C3.r5 code item, one box. Run time: its window, and that a yes needs a word-for-word user quote. Full version adds the window figure.
- Show no answer (a fake gave it). Skip K1, K2b.
- Not checked: whether K2 was asked at check 11, and its window. Take it from the saved run, or label it hand-built.
Confidence: medium-high. Changes my mind: the window at check 11 lacks the user's yes. Then B.

## Q24. The baggage block
Decision: A, mechanics only, with the cabin-change request kept visible.
- Remove the verdicts "the block on the under-charge" (outline 6.2) and "under-charges" (example file).
- Cutting the upgrade request from a real conversation is worse than B. So say it: the user also asked for a cabin change, but the stored cabin is basic economy. The guard reads the DB as stored, so it expects 1 paid bag.
Confidence: medium-high. Changes my mind: the user wants no puzzle in the short version. Then B there, labelled made up.

## Q25. Testing in the full version
Decision: A, one paragraph, full only. Say what each check does and when it fails. Never say it passes.
- The v4 tripwire enforces the goal in 1.3 (three inputs only). So it is architecture.
- "Proof gates that show v4 results do not change" is a result claim. Reword: "a gate fails if any v4 result changes".
- R14 F8 lists failure exits no test covers. So imply no full coverage.
Confidence: high. Changes my mind: the paragraph cannot avoid implying a pass.

## Q13. Should a dropped rule fail the run?
(a) Yes, every dropped rule, new exit 6. Files still written, as with the stub gate (exit 5). A drop is the one known fail-open. No override for now. Not checked: drop rate with a real model. If drops are common, add a per-rule accept list signed by a person, never a count limit.

(b) Yes. Gate on status != "complete" and lost_sentences too, not only dropped_rules (R14 F1, F5). agreed.md's "run continues" means Stage 2 still compiles, not exit 0. A lost chunk loses all its rules.

(c) Yes, same exit. Their broken fact is already a stub, so the stub gate counts the fact. The respond rule itself is still lost, so replies go unchecked for it. summary.json lists it with reason "respond rule reads a broken fact".

(d) Same fix:
- `failed` matches the exit code. summary.json gets `exit_code` and every fail reason (F3). Exit 6 wins over 5 and 1: it marks a fail-open.
- Delete old summary.json and compiled/ at run start (F2).
- Read summary keys directly, not `.get(..., [])`. Fail on 0 compiled rules.
- No gate on uncited sentences until F4 is fixed. Report-only.
- Flip `code == 0` in test_forced_drop. Add lost-chunk and rerun-into-PENDING tests.
- Report: a rule never written raises no drop (wiki case 2). So outline 7.4's "the one open door" overstates. Write "the one open door code can see". Blocks 7.2 and 7.4 wait for the gate.
Confidence: high on (a), (b), (d). Medium on (c).
