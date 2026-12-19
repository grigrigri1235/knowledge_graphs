# Session C handoff (written 2026-12-19, lead near 110k context)

Read first: `RB/briefs/phase2_common.md`, `RB/session_c/plan.md` (user approved), then grep `RB/session_c/log.md` (dated history). RB = `v5_architechture/rule_building/rebuild/`.
Cost rules (user): hand off at 120k lead context; reports at most 100 words; launch agents in batches; one review per module; no re-review. NEW (incident 2026-12-19): at most about 8 agents running at once. 17 at once hit the 5-hour usage limit.

## Done (commits on v5-extract, from 968c079 to 8d344ee)
- Step 0: BLD_22/58/59/121 green. Suite 4474 pass, 4 skip at ab1924e.
- Step 1: trace.md, disputes.md merged. AR rulings in `session_c/ar_rulings_g1.md`, `_g23.md`. Contracts and amendments.md edited. 29 ruling tests (`test_*_sc_ar.py`). Formula bad_record fix (ab1924e).
- User batch: Q4 ANSWERED 2026-12-19: C without simulation. In live runs the guard checks each call right before it runs, against the live DB as it is after the earlier calls of the same message ran. Do: guard/state contract amendment → blind test (two writes in one message, call 2 sees call 1's effect) → fix. First check that the vendor loop runs calls one at a time so the guard can sit between them; if not, tell the user.
- Step 2: e2e cases `RB/cases/e2e.md` (51), kit `tests/v5/e2e_kit.py`. Slice A 16/17 (E2E-016 fails, code likely wrong). Slice D 19/19 (check for loose asserts). Slice B+C 9/15: call-arg code facts give unbound_name (023 027 028 029 032); key_args not keyed by Arg.path (030).
- Step 3 reviews done: O1 O2 O3 O4 O5 O7 O9 F1 F2 F3 F4 F5 F6 (files `session_c/reviews/`). Findings summary per review in log.md.

## Running when this was written
Resumed in the old session; their output lands in `session_c/reviews/<id>.md` or the named test file. Check the files, not the agents:
Done since: paid_gate tests (14/16 fail, builder next), O6, O8, O10, O14. O11b CLEAN, O13 done (blocker O13-1 needs a lead rule). O15 done. No agents running.
Not started again: O11 helpers, O12 conversation+window. Start them fresh with the prompt pattern in `session_c/brief_review.md`.
A review file missing or without a verdict line means that agent died: rerun it fresh.

## Next steps
1. Finish the reviews above.
2. Fix batch, one module per agent pair: Sonnet blind test writer from the review file (BLOCKER and SHOULD), then builder (Opus for paid_gate, guard, formula; Sonnet otherwise). Lead grep after each builder commit: no `tests/` paths. Blockers so far: F4-1 replay/guard dir, F4-2 + O4-1 `respond` (lead ruling pending: likely keep B39, narrow B16 exemption to the generic respond tool), F5-1 paid_gate tripwire, O5-1 Stage 1 prompt (fix in prompt only), O7-1..4 draft_checks raises on model faults, E2E-016, F1-1 = F2-2 reserved helper names (min max abs round exists; fix in `ontology/names.py` RESERVED), F2-1 NaN/inf into a helper not blocked.
2b. O10-1/O10-2 need an AR ruling first (stage2 B19 vs fact_eval B21 conflict). Rule, amend, then test + fix.
3. Lead decisions logged: O4-3 add unique real-name check (fail closed); F3-1 catch RecursionError as FormulaSyntaxError; F6-1 downgraded to SHOULD.
4. Find the test that makes a network call (conftest refused socket=1).
5. Stand-in run (plan step 3), only after paid_gate fixes land. Then report (plan step 4). Wiki page `v5_architechture/wiki/rebuild-session-c.md` + index line.
