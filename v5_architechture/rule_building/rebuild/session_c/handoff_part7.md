# Session C handoff, part 7 (written 2026-12-19)

RB = `v5_architechture/rule_building/rebuild/`. PC = `predicate_correctness/`.
Work in the existing worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5` (enter it with EnterWorktree `path`). Background jobs cannot edit the main checkout. Untracked run outputs live only in this worktree: `PC/output/v5_rebuild_standin{,_p4,_p5}/`. `PC/data/partner_runs/luna_val` is a symlink to the main checkout.
You are the coordinator (chief-of-staff). All work goes to subagents. Hand off at 120k lead context by starting a new coordinator session (`claude --bg`) with a handoff like this one.

## User rules (2026-12-19, still in force)
Same as `RB/session_c/handoff_part5.md` "User rules". In short: minor decisions to Fable (`fable`), majors parked for the user, $0 only, stand-ins answer once, tdd for test writers, diagnosing-bugs for builders on seam/e2e/replay bugs, done rule `PC/scripts/new_failures.sh`, agents under 100k, reports at most 100 words, at most 8 at once, retro about 1 in 5, short plain chat, .tex→PDF for the user.
On 2026-12-19 the user said "continue merge go on". So: continue part 6 (R9), and merge. The coordinator's git cannot touch the main checkout. Merge = the user runs `git merge --ff-only v5-extract-p5` in the main checkout. Remind them at the end. The user said they pushed, but `git ls-remote` showed no `v5-extract-p5` on origin. The job has no GitHub login.

## Done (commits on v5-extract-p5, see `git log d7ee897..`)
- Part 5: replay run 3, analysis, R9-R11, `report_part4.pdf`, wiki, log (up to 3ac621a).
- Part 6: R9 tests (c40c4d4), prompt s1-6 (22984c1, suite 0 new failures), `PC/scripts/replay_round.py` (5071f45), run 4 analysis + stand-in brief run-once line (5e49d90).
- Run 4: build `PC/output/v5_rebuild_standin_p5/airline_build` exit 0, 25 rules, 0 stubs. The C6 stand-in re-ran the build without `TAU_BENCH_DIR` (exit 2, compiled/ wiped). The lead re-ran it with env from cached answers (same build). Replay `PC/output/v5_rebuild_standin_p5/replay`: 168 checks, 157 allow, 11 block, 0 errors.
- R9 §9c checks: 1 pass, 2 pass, **3 fail (29#5 allowed)**, 4 pass. Per R9: report the trade as it is, park M2. No round 3.
- Analysis: `RB/session_c/analysis_p6_blocks.md` (B1: 8 true / 2 false / 1 unclear; run 3 9/2/1), `analysis_p6_rules.md` (B2: rule diff, R10 must-have list, write audit clean).

## Next
1. **Diagnose 19#7 s26** (Sonnet + `~/.claude/skills/diagnosing-bugs/SKILL.md`). B1 says: integer `free_baggage_allowance` fails the bool check in `formula.evaluate`, so run-4 rule r12 (bags) blocks every book call. Decide: code bug (runtime/formula typing) or a stand-in formula error the build should reject. Test first, then fix. If the fix changes Stage 1 requests, a new build is needed (ask Fable whether that is worth it). If runtime only, re-run the run 4 replay command (answers cached; new keys may appear → Haiku per runbook §4, `replay_round.py`).
2. 4#8 s18 false block: the new K1 "different details" case fires while the call args are not shown. Note it in the report. Ask Fable if any action is needed.
3. Retro (by hand from transcripts, see `retro_part5.md`): C6 stand-in (env slip; brief line already added) and B1 (85k tokens, 39 calls).
4. Report `RB/session_c/report_part6.{tex,pdf}` (style of `report_part4.tex`): R9 change, runs 3 and 4 side by side (do not pick the better one), pass-check table, the 29#5 trade (S47 branch reads any shown record), 19#7 bug and fix, M2 parked (options in R9 M2, Fable pick b) plus M1. Send it with SendUserFile.
5. Wiki `v5_architechture/wiki/rebuild-session-c.md` part 6 entry (dated, cite commits), `agent-environment-fixes.md`, `RB/session_c/log.md` part 6. End with the handoff skill.

## Parked for the user
- M1: tool output in the judge's window (Fable: defer).
- M2: how a sentence reaches a second action (R9 M2 table; Fable pick b). Run 4 shows prompt text alone gives a too-wide S47 branch.
- Merge `v5-extract-p5` → `v5-extract` (user runs it), and push.

## Suggested skills
- `chief-of-staff` (coordinate), `handoff` at the end.
- Agents: `diagnosing-bugs` (19#7), `tdd` (test writers).
