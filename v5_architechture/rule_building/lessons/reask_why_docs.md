# Why the v4 re-ask exists (docs only)

Paths are under /home/azureuser/code_projects/docs unless stated.

## 1. When and why
- Introduced in v4 (planning), as lesson L1.7 from the v3 live runs.
  v3 had no re-ask: "An unclear answer always blocked."
  (reports/tracker_v4_report.md:428)
- Lesson row: "'Unclear' should not block at once." Fix: "One more ask in other
  words. Transfer and login questions allow and log." (report:972, also :453)
- Origin note, written while reading v3 results:
  "Unclear -> blocking value turns every wording flaw into a block. On a write,
  ask once more (same input or a second wording) before blocking. Count unclear
  answers as a pass-mark item."
  (planning/tracker_v4/reading_notes/tiny_questions.md:100-101)
- Rule 6 of the v4 question rules: "On a write check, an unclear answer gets
  one more ask with a second wording before it blocks."
  (planning/tracker_v4/overview.md:142)
- Spec: D10 (planning/tracker_v4/cases_spec.md:74-78,
  predicate_table.md:97-101). Write: re-ask, then block. Transfer/login
  (K4, K13, K16): re-ask, then allow + log. Reply (K12): re-ask, then block.

## 2. What problem it targets
Mainly the cost of blocks, tied to wording flaws. Not model noise by itself.
- Stated reason: unclear turns "every wording flaw" into a block.
- v3 evidence in the notes: "Unclear -> block" made 60 block causes
  (reading_notes/metrics_costs.md:383). Unclear = 28 K13 block causes
  (reading_notes/facts_rules.md:152). Unclear / failed quotes were 14 % of
  live B3 blocks (facts_rules.md:241).
- Wrong blocks cascade: a call blocked once ran later 59/65; blocked 3+ times
  4/29 (metrics_costs.md:383). 45 of 90 transfer blocks were dead ends
  (report:453).
- v3 went live at about 3.9x the old judge's blocks (report:453).
- The docs do not say "model noise" or "wording too strict" as the cause.
  The second wording is "shorter, plainer" (report:322), so it hints at
  "first wording too long or hard". That is my reading, not a stated claim.
- A failed quote also counts as unclear, so the re-ask also covers bad quotes
  (cases_spec.md:74).

## 3. Measured effect
- No clean measure of the re-ask alone. The dev check counts unclear rate with
  both wordings counted (preregistration_v4.md:121-122), mark: at most 2 %.
- Dev check, 200 saved conversations (report:380-388):
  - after fix round 1: unclear 2.1 % (fail), blocks 3.75x judge (fail)
  - after fix round 2: unclear 0.5 % (pass), blocks 1.16x judge (pass)
- The drop came with other fixes (definitions rewritten, code replacing
  questions). The q_lessons_docs.md:104 note says the same: "The re-ask effect
  is not isolated from the other fixes."
- Cost forecast: "The unclear re-asks add < 1 %" of asks; v3 unclear share K1
  0.3 %, K13 6 %; K13 re-ask is the largest, about +0.1 call per conversation
  (predicate_table.md:592-593). This is a forecast, not a measurement.
- Dev run p12a: 2,726 tiny calls, 44 unclear (metrics_costs.md:281).
- No flip counts in the docs. (The code agent's note says 7 answers changed
  from first to final, all from unclear. See q_lessons_code.md:165.)

## 4. Interaction with other retry logic
- Yes, one: the exit valve D11 (L1.10). After 2 tiny blocks on the same write,
  a transfer to a human is allowed. It is a separate guard against wrong-block
  loops. Re-ask comes first inside one check; the valve counts final blocks.
  (cases_spec.md:80; report:453, :975)
- Order in K13 / K16: exit valve and user-not-found code run before the
  question; unclear then re-asks, then allows + logs (cases_spec.md:277).
- OR rules: an unclear part must not hide the other OR branch (L2.4), so the
  re-ask happens per part (report:341, :984).
- K17 (insurance) does not re-ask the same way: it tries the next older
  candidate, then blocks (report:335). I did not check how this combines with
  the second wording.
- Cache: answers are cached by hash, so a re-ask is a different key (`<id>b`)
  and is paid once (report:260, :983).
- Not found in docs: any agent-side retry interaction (the agent retries after
  a block message; that is the 3.11 block-message lesson, not re-ask).

## 5. Neutral summary
1. Added in v4 from the v3 lesson L1.7: v3 blocked on every unclear, so one
   wording flaw became a block, and wrong blocks looped (3.9x judge blocks).
2. Target: cost of wrong blocks on writes. Second wording is shorter and
   plainer. Docs never claim it fixes model noise.
3. No isolated measure. Unclear went 2.1 % to 0.5 % across fix round 1 to 2,
   mixed with many other fixes. Forecast cost under 1 % of asks.
4. Only stated interaction: the exit valve after 2 blocks, plus allow-and-log
   for transfer questions. Guess: the re-ask matters less than those.
5. Guess: the real win came from rewriting definitions; the code agent saw
   few flips (7), so the re-ask looks low-value but cheap.
