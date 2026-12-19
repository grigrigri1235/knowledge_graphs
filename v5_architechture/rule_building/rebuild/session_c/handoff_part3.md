# Session C handoff, part 3 (written 2026-12-19, lead at about 120k context)

RB = `v5_architechture/rule_building/rebuild/`. Branch `v5-extract`, main checkout.
Read first: `RB/briefs/phase2_common.md`, `RB/session_c/plan.md` (user approved), `RB/session_c/fix_batch.md` (tracker + status table), `RB/session_c/brief_fix.md` (test writer + builder rules). Dated history: `RB/session_c/log.md` (grep "part 2").
Cost rules (user): hand off at 120k lead context. Reports at most 100 words. At most about 8 agents at once. One review per module, no re-review.

## Done in part 2 (b9163b8 .. latest)
- All 21 reviews done (O11, O12 added). Files in `RB/session_c/reviews/`.
- Rulings: `ar_rulings_c2.md` (R1-R5), `_c3.md` (R6-R9), `_c4.md` (R10-R12). Lead rulings in log.md (SC-O5-6, SC-O2-1/2, F2-3, O8-4, O11-2 skip, O13-2, test-wrong calls). No user-batch item.
- Fixed and lead-grepped (no `tests/` in builder commits): FX-RP, FX-DC, FX-FM, FX-S1, FX-S0, FX-CW, FX-HL, FX-ON, FX-ST, FX-S2, FX-E2E, FX-PG, FX-GD, FX-FE, E2E-015 (bc56db8).
- R6 closed a fail-open path in fact_eval (3b82584).
- Q4 told to user: old tgr loop keeps only call 1 (`vendor/tgr/repro_online/episode.py:75-76`); tau2 orchestrator runs calls one at a time. R5 per-call live check is pinned by `test_R5_second_call_check_sees_effect_of_first`.
- C3.1 stand-in runbook: `RB/session_c/standin_runbook.md` (0e4da3d), not run yet.

## Running when written
None. Guard R4 (FX-GD part 2) landed in f3fd904 (lead committed it; builder left it uncommitted); full run then: 4693 pass, 4 skip, 2 fail (both test bugs, see Open 1 and 1b).

## Open
1. `test_fact_eval_sc_review.py::test_o14_1_inner_carries_nested_question_fact` fails (committed red). After R2+R6 a bare question name inside a code expr becomes the outer fact's own question part, so `inner` stays empty. Likely fix (test side): nested code fact `g` with a question part, used bare in `f` → `f.inner` holds `g` with `question` set, `allowed_unclear` False. Check the 4 guard R4 tests make the same assumption.
1b. `test_guard_sc_review.py::test_R4_log_only_decision_unchanged`: test bug, calls `make_guard` twice with the same tmp_path (FileExistsError at test_guard_a.py:207). Use `tmp_path / "2"`.
2. Full suite after the above: expect green. Last lead run before FX-FE/FX-GD2: 10 fail, 4656 pass (all since fixed or ruled).
3. Owed: `RB/amendments.md` rows for lead rulings not yet in it (grep log.md "Lead"); `fix_batch.md` status rows for FX-E2E-015.
4. Stand-in run (plan C3.2-C3.4) per runbook. Stage 1 PROMPT_VERSION is `s1-3`, so old cached answers miss. Verify the --tasks filter (may pick about 30 rows, not 10).
5. Report (plan step 4), wiki page `v5_architechture/wiki/rebuild-session-c.md` (part 2 section added; extend with stand-in results), `next_time.md`.
6. Retro owed (chief-of-staff rule, about 1 in 5). Candidates: FX-PG builder (124k), ruler 1 (108k), FX-ON builder (stubbed pytest instead of the venv), FX-CW writer (said no pytest). Brief fix already made: bold pytest line at top of brief_fix.md.

## Suggested skills
- `chief-of-staff` (keep running the batch), `handoff` at the end.
- Builders on e2e or seam failures: `diagnosing-bugs`. Test writers: `tdd`.
- Report: `write-claude-leads` only if the user wants to steer the text.
