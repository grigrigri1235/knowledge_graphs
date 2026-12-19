# Rebuild Session C (end-to-end lane + phase 3), part 1

Category: History. Related: [rebuild-p2-g1](rebuild-p2-g1.md), [rebuild-p2-g2](rebuild-p2-g2.md), [rebuild-p2-g3](rebuild-p2-g3.md), [pref-delegation](pref-delegation.md).
Sources: `v5_architechture/rule_building/rebuild/session_c/log.md`, `handoff.md`, `reviews/`.

- On 2026-12-19 the user approved `session_c/plan.md`. As of `v5-extract@2df71cd`: build tests green, per-group files merged, ARs ruled (G1 13, G2/G3 24), contracts amended, e2e lane written (51 cases; A 16/17, B+C 9/15, D 19/19).
- On 2026-12-19, spec-gap reviews found blockers that 4400+ blind tests missed: replay/guard out-dir seam (F4-1), reserved helper names fail open (F1-1/F2-2), NaN into helpers (F2-1), paid_gate tripwire blind (F5-1), draft_checks raises on model faults (O7), Stage 1 prompt cross-chunk parent (O5-1). The e2e lane found call-arg code facts unbound and key_args not keyed by Arg.path. Lesson: seams between groups are where the bugs sit; each side's fakes hid them.
- On 2026-12-19, 17 agents at once hit the 5-hour usage limit; 13 stopped mid-work. Lesson: at most about 8 agents running at once.
- Fable reviewers ran 110-145k tokens on 450-780 line slices. Lesson: Fable slices nearer 300 lines.
- User question Q4 (two calls in one live message) sent 2026-12-19, not answered as of this page.

## Part 2 (2026-12-19)
- On 2026-12-19, all 21 Session C reviews finished and 14 fix rows were built, blind tests first (tracker `RB/session_c/fix_batch.md`, log `RB/session_c/log.md`).
- On 2026-12-19, a likely fail-open path was found and closed: a code part whose source is a question ran as the question alone (ruling R6, `RB/session_c/ar_rulings_c3.md`; fix at `v5-extract@3b82584`).
- On 2026-12-19, the user's Q4 answer (per-call live check) was ruled into guard B24/state B5a (R5). As of `v5-extract@080250e` the guard blocks a check holding 2+ calls as `several_calls`.
- On 2026-12-19, three agents failed to run pytest (venv only). The fix brief got a bold pytest line.
- Handoff: `RB/session_c/handoff_part3.md`.
