# Session C handoff, part 6 (written 2026-12-19)

RB = `v5_architechture/rule_building/rebuild/`. PC = `predicate_correctness/`.
Part 5 ran in worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5` (from `v5-extract` d7ee897). Background jobs cannot edit the main checkout. So work in a worktree again: branch from `v5-extract-p5`, not main.
Untracked inputs are not in git. In the p5 worktree they were copied or linked by hand: `PC/output/v5_rebuild_standin{,_p4}/` (copied) and `PC/data/partner_runs/luna_val` (symlink to the main checkout). Do the same in a new worktree.
You are the coordinator (chief-of-staff). All work goes to subagents. Hand off at 120k lead context.

## User rules (2026-12-19, still in force)
Same as `RB/session_c/handoff_part5.md` "User rules": user away, minor decisions to Fable, majors parked, $0 only, stand-ins answer once, tdd for test writers, diagnosing-bugs for builders on seam/e2e failures, done rule `PC/scripts/new_failures.sh`, agents under 100k, at most 8 at once, retro about 1 in 5, short chat, .tex→PDF for the user.

## Done in part 5 (commits on v5-extract-p5)
- Replay run 3 complete: `PC/output/v5_rebuild_standin_p4/replay/` (untracked). 168 checks, 156 allow, 12 block, 0 errors. Blocks 9 true / 2 false / 1 unclear (part 3: 8/6/1).
- Analysis `RB/session_c/analysis_p5_{blocks,allows,rules}.md`, rulings R9-R11 in `ar_rulings_part4.md`, retro `retro_part5.md` (dc0c170).
- Retro fixes: `PC/scripts/block_view.py`, `rule_map.py` + tests, brief/runbook lines (18fe15d).
- Report `RB/session_c/report_part4.{tex,pdf}` (8421f39). Sent to the user.
- Wiki `rebuild-session-c.md` + index + `agent-environment-fixes.md`, log part 5 (6cbf92d).
- Branch `v5-extract-p5` is local only. Push failed (no GitHub credentials in the job). Not merged into `v5-extract`. The user decides.

## Next (part 6), only if the user starts it
1. R9 (Fable, minor): the last allowed prompt round for S47. Add the "one sentence, two actions" lines to `_P3`, bump to `s1-6`, tests first, then stand-in run 4 with the pass checks in R9 (9a-9c). Read R9 before planning. If run 4 fails, park M2 (options in R9, Fable pick b).
2. R10: add a coverage diff and a must-have rule list to the analysis. Analysis only.
3. R11: compare 36#3 again in run 4 (second sample).
4. Replay helper: the part 5 lead used a round script in its job tmp (gone). Sketch: run replay → read `pending.json` → group keys by conv (from `checks.jsonl` `pending`) → batch 8-10 keys per Haiku (runbook §4). Consider making it `PC/scripts/replay_round.py`.

## Parked for the user
- M1: tool output in the judge's window. Fable pick: defer.
- Merge of `v5-extract-p5` into `v5-extract`.

## Suggested skills
- `chief-of-staff` (coordinate), `handoff` at the end.
- Agents: `tdd` (test writers), `diagnosing-bugs` (builders on seam/e2e or build failures).
