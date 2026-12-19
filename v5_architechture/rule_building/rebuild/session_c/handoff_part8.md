# Session C handoff, part 8 (written 2026-12-19)

RB = `v5_architechture/rule_building/rebuild/`. PC = `predicate_correctness/`.
Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5` (enter with EnterWorktree `path`). Untracked run outputs live only here: `PC/output/v5_rebuild_standin{,_p4,_p5}/` (run 4 after fix: `_p5/replay_fix`).
User rules: as in `RB/session_c/handoff_part5.md` "User rules" (Fable for minor, park majors, $0, stand-ins answer once, tdd / diagnosing-bugs, done rule `PC/scripts/new_failures.sh`, agents <100k, <=8 at once, retro ~1 in 5, .tex→PDF).

## Done in part 7 (`git log 7d63336..e9fdecb`)
- 19#7 s26: runtime bug, fixed 77c128e. Replay re-run a0705d1 (`RB/session_c/replay_fix_diff.md`): 168 checks, 158 allow, 10 block.
- 4#8 s18: Fable says note only. It stays an open item: the confirm question shows no call args.
- Retro `RB/session_c/retro_part6.md`. Env fixes 47d822e (block_view `--vs`, analysis brief lines) and 69e288d (build exits before wiping compiled/ without TAU_BENCH_DIR).
- Report `RB/session_c/report_part6.pdf` (sent to user). Wiki and log e9fdecb.

## Open
- 2026-12-19 later: phase 3 final report done (`session_c/final_report.pdf`, b606fb8). All three plan goal conditions recorded as met (condition 2 by count only). Merge df5391a done by user.
- The planned part 6 work is done. Nothing runs without a user decision.
- Decided 2026-12-19: M1 defer (tool result is a fact), M2 a (leave it, prompt s1-6 stays). Known limit for the final report: two-action sentences (S47) not reliably split per action (26#4, 26#13 run 3; 29#5 run 4).
- Merge: user runs `git merge --ff-only v5-extract-p5` on `v5-extract` in the main checkout, then pushes.
- Not checked: report line "uncited sentences stay at 23".
- Possible lint: the conftest autouse fixture in 69e288d sets TAU_BENCH_DIR for all tests. Check that it does not hide env bugs.

## Suggested skills
- `chief-of-staff` (coordinate), `grilling` if the user wants to settle M1/M2, `handoff` at the end.
