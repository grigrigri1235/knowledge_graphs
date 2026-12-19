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

## Part 4/5 (2026-12-19)
Sources: `RB/session_c/log.md` (parts 4, 5), `handoff_part5.md`, `report_part4.tex`, `ar_rulings_part4.md` (R9-R11), `retro_part5.md`.
- On 2026-12-19, the three stand-in fixes from part 3 were built. Fixes 1 (hours_since code for 24h) and 3 (window choice) took. Fix 2a (S47 on the transfer rule) did not: in runs 2 and 3 (2 of 2) the C5 stand-in put S47 on the cancel rule, not on the transfer action.
- Stand-in runs, 2026-12-19: run 1 aborted after C2 (C1 dropped the S8 transfer rule, likely prompt-caused, n=1). Run 2 built exit 5 with a 21.7% stub rate (bare key_args), fixed by R8 (`v5-extract@34cbbc2`). Run 3 built exit 0, 22 rules, 0 stubs.
- Replay of run 3, 2026-12-19: 12 blocks, 9 true, 2 false, 1 unclear. Part 3 had 15 blocks, 8 true, 6 false, 1 unclear. Rules went from 25 to 22.
- Rulings R9-R11 (Fable, all minor, `ar_rulings_part4.md`): R9 one more prompt round for S47, R10 rule count change is variance, R11 the 36#3 allow rests on one Haiku answer, no action. M1 (tool output in the window) is major and parked for the user.
- Work ran in worktree `.claude/worktrees/session-c-p5`, because background jobs cannot edit the main checkout.
- Commits on `v5-extract-p5` (`grigrigri1235/knowledge_graphs@...`): retro_part5 fixes (block_view, rule_map, brief lines) `18fe15d`; report `8421f39` (`report_part4.tex`); replay run 3 analysis, R9-R11, retro `dc0c170`.


## Part 6/7 (2026-12-19)
Sources: `git log 7d63336..HEAD`, `RB/session_c/replay_fix_diff.md`, `retro_part6.md`, `report_part6.tex`, `analysis_p6_blocks.md`.
- 2026-12-19, 19#7 s26 false block: runtime bug. `formula.evaluate` accepted only bools. The integer helper `free_baggage_allowance` gave `not_bool`, so r12 blocked every book call. Fix `v5-extract-p5@77c128e` (bare names allowed in `fact_eval`). No new build.
- Replay re-run `v5-extract-p5@a0705d1`, 2026-12-19: 168 checks, 158 allow, 10 block. Only 19#7 s26 changed (`replay_fix_diff.md`).
- 2026-12-19, 4#8 s18 false block: Fable ruled note-only. Cause is build/Haiku variance on an old gap (the confirm question shows no call args). Not M1 or M2. Open item.
- Retro part 6: `v5-extract-p5@9998c4a`. Env fixes in [agent-environment-fixes](agent-environment-fixes.md).
- Report: `RB/session_c/report_part6.pdf` (`v5-extract-p5@0168016`, `v5-extract-p5@5846d5a`).
- Parked as of 2026-12-19: M1, M2 (Fable pick b); merge `v5-extract-p5` into `v5-extract` (ff-only) and push, both by the user.
## User decisions M1, M2 (2026-12-19)
- M1 defer: a tool result is a fact, and facts read records directly. No change.
- M2 option a: leave it. No code or prompt change; prompt s1-6 stays (`v5-extract-p5@356d2ef`, commit "Session C part 7: user decisions M1 defer, M2 a" follows it).
- Supersedes "Parked as of 2026-12-19: M1, M2" above. Merge and push still wait for the user.
## Known limits
- Rule building is not perfect. A sentence about two actions (S47: cancel not allowed, transfer needed if a segment was flown) is not reliably split into one rule per action. Run 3: 2 false transfer blocks (26#4, 26#13). Run 4: 29#5 wrong allow (fact reads any shown record). Open by user decision M2 a. Name it in the final report.
## Phase 3 final report (2026-12-19)
- Notes piles: `session_c/final_notes_gaps.md` (`v5-extract-p5@85274f4`): 17 blockers found, 17 fixed; 61 shoulds, 58 fixed, 2 ruled not a bug, 1 open (O6-2). `session_c/final_notes_build.md` (`@e1fc510`): suite 4782 pass, 4 skip, 0 fail, $0.
- Report `session_c/final_report.pdf`: draft `@27331b1`, Opus review 14 fixes `@b606fb8` (`session_c/review_final_report.md`). Condition 2 stated as "met by count only": one review per module, no second review of fixes.
- Lesson: an agent told to add a line to `index.md` appended it to every history line. Fixed `@63313e5`. Give index edits as the exact line.
## Part 9: spec fix (2026-12-19)
- 2026-12-19: LOG edits landed: L1 `v5-extract-p5@36ed6ae` (7 edits), L2 `@0a12854` (13 edits). SHEET edits landed: S1 `@ce17edc` (22), S2 `@c8041cd` (23). 0 skipped.
- 2026-12-19: P1 review rows `@e6f8863`. P3 rows landed inside `@c5b113e`, a lead `commit -a` that also took a fixer's unfinished edits. The message is wrong for them. See [agent-environment-fixes](agent-environment-fixes.md).
- 2026-12-19: wave 6 `@79d0029`. `drift_base.txt` is `c8041cd`. `contract_drift.sh` exit 0.
- 2026-12-19: recompile of `report_full` `@6ff2a31`. 39 pages, 0 errors. 1 overfull fixed, 6 medium fixed. 9 low: 1 fixed, 8 open (`SA/review_recompile.md`, `SA/report_pages.md`).
- 2026-12-19: retro `@16461e1` (`RB/session_c/retro_part9.md`). Brief fixes `@54b0850`.
- Still waiting on user as of 2026-12-19: U1 (git hook against drifting commits; Fable says no). U2 (recheck sheet status tags; Fable says defer; candidates in `edits_SHEET.md` "Not changed here").
- Supersedes nothing in the older parts.
