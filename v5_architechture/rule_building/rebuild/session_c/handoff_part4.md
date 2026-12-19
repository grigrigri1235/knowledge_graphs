# Session C handoff, part 4 (written 2026-12-19)

RB = `v5_architechture/rule_building/rebuild/`. Branch `v5-extract`, main checkout. Root `/home/azureuser/code_projects`.
Read first: `RB/session_c/report_part3.pdf` (user-facing summary, decision box), `RB/session_c/log.md` (grep "part 3"), `RB/session_c/brief_fix.md` (rules for test writers/builders, now with new_failures.sh).
Cost rules (user): hand off at 120k lead context. Agent reports at most 100 words. At most 8 agents at once. Agents aim at 100k tokens; the block-analysis agent hit 140k, so split analysis work.

## Done in part 3 (85722fd .. 46af9d7)
- Red tests fixed (9f0d33c). Suite green at 8183f94: 4714 pass, 4 skip, 0 fail.
- Per-call live loop (R5, user ruling D1 = skip calls after a block): plan `RB/session_c/plan_multicall.{md,pdf}` (approved), tests 896e6d0 + b5b2636, contracts 6201720, code A3 commit (git log --grep "Session C fix A3"), spec PDF e228cb9.
- `replay --domain` fails on mismatch (f143803); runbook fixed (bc41bef, b5e841f: `TAU_BENCH_DIR=<tau-bench>/tau_bench/envs`).
- Retro `RB/session_c/retro_part3.md`; env fixes: brief + `predicate_correctness/scripts/new_failures.sh` + `tests/v5/known_failures.txt` (e115716), project hook blocking pytest outside `~/.venvs/v5` (`.claude/settings.json`, 8d043ea).
- Stand-in run ($0): build 25 rules exit 0; replay 15 conv, 168 checks, 15 blocks (8 true, 6 false, 1 unclear). Details `RB/session_c/standin_results.md`. Outputs `predicate_correctness/output/v5_rebuild_standin/` (untracked).
- Wiki `v5_architechture/wiki/rebuild-session-c.md` (part 3), `agent-environment-fixes.md` (740b947). `next_time.md` updated.

## A3 review items (all resolved 2026-12-19, see log.md part 3)
From A3 review `RB/session_c/reviews/review_A3_multicall.md` (also in report decision box):
1. Bad JSON args in call k>0 crash after earlier calls ran (episode.py:145). Lead pick: treat as block, later calls "not run". Test first.
2. D3 cap per call never fires for [read, blocked write] messages (episode.py:167). Lead pick: count per message (any block +1, no block resets). Changes user-approved D3, so needs yes.
3. RULED by user 2026-12-19: no flag, old baselines not needed.
4. `test_zero_cost_guard.py::test_reset_counter_keeps_guard_on` leaves footer at "refused 1". Pick: reset counter in teardown (test writer).
On yes: test writer (Sonnet) then builder, per brief_fix.md; then one full run via new_failures.sh.

## Next after that
- Suite at 9bee849: 4734 pass, 4 skip, footer refused 0. A3 review F1/F2 done (0a16c46).
- Stand-in top 3 fixes before any paid run (standin_results.md §5): cancel_within_24h from DB not a question; rule 5 add S47 branch + K2 wording/window; K3 window whole chat. These touch the rule builder / question design: recon + short plan (tex+md) + user approval first.
- Fidelity note for any rerun: stand-ins must answer once, no retry after build errors (C3 stand-in retried once).

## Suggested skills
- `chief-of-staff` (keep coordinating), `handoff` at the end.
- Test writers: `tdd`. Builders on seam/e2e failures: `diagnosing-bugs`.
- Plans/reports for user: tex+pdf; `write-claude-leads` only if the user wants to steer text.
