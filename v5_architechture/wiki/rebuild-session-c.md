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

## Part 3 (2026-12-19)
Sources: `RB/session_c/log.md` (part 3), `plan_multicall.md`, `standin_results.md`, `retro_part3.md`, `reviews/review_A3_multicall.md`.
- On 2026-12-19, red tests O14-1 and R4 were test bugs and were fixed (`9f0d33c`).
- On 2026-12-19, the per-call live loop (R5) was built. User approved `plan_multicall.md` (`8c63c0d`). D1 (calls after a blocked call do not run, each gets a "not run" reply) was skipped by the user ("skip yes"). A3 landed at `837a927`. D-R5-130 was a test bug, fixed at `8183f94`: suite 4714 pass, 4 skip, 0 fail. Spec PDFs updated at `e228cb9`.
- A3 review (`reviews/review_A3_multicall.md`): no blocker, 2 "should" and 3 nits (F4-F6). Open as of 2026-12-19, awaiting the user: F1 (bad JSON args in call k>0 crash after earlier calls ran), F2 (cap override never fires when an allowed call precedes the blocked one; decision: keep per call or reset per message), F3 (old guards now run all N calls; decision).
- On 2026-12-19, `replay --domain` was changed to fail on a domain mismatch (B3, `f143803`). Ruling D-RP-B3: tests test_rp_025 and test_rp_088 pinned the old relabel and were wrong. No folder-name heuristic in code.
- Stand-in run, 2026-12-19, $0 (Sonnet builds, Haiku answers questions): build made 25 rules, exit 0. Replay ran 168 checks, 15 blocks: 8 true, 6 false, 1 unclear. 21 of 25 rules never fired. Top 3 fixes (details in `standin_results.md` section 5): (1) cancel_within_24h as DB code, not a question; (2) rule 5 gets the S47 allow branch, sharper K2, wider window; (3) window choice for agent-quoted questions (K3). None applied as of this date.
- Runbook fix `b5e841f`: `TAU_BENCH_DIR` must point to `tau_bench/envs`.
- Lesson: the stand-in analysis agent used 140k tokens. Split block analysis from rule listing.
- Agent-environment findings and fixes: [agent-environment-fixes](agent-environment-fixes.md).
