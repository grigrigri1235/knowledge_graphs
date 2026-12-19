# Session C handoff, part 10 (written 2026-12-19): after the spec fix pass

RB = `v5_architechture/rule_building/rebuild/`, RR = `v5_architechture/rule_building/`, PC = `predicate_correctness/`, SA = `RB/session_c/spec_audit/`.
Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5` (EnterWorktree `path`). User rules: `RB/session_c/handoff_part5.md` "User rules" (agents <100k, <=8 at once, reports short, $0, retro ~1 in 5, .tex→PDF for the user, short plain chat).
Lead rule (retro_part9.md): commit by path only. Never `git commit -a` or `git add -A` while agents edit this worktree.

## Done in part 9 (see `git log b79bade..HEAD`, and `wiki/rebuild-session-c.md` part 9 entry, 7886a47)
- Spec fix pass from `SA/fixes_general.md` is complete: all 9 packages, waves 1-6.
- Report recompiled 6ff2a31, 39 pages, sent to the user. 8 low rows are still open in `SA/review_recompile.md`.
- Retro `RB/session_c/retro_part9.md`. The rules it led to are in `SA/brief_concretize.md` step 5 and `SA/brief_implement.md` step 6 (54b0850).
- Drift base c8041cd (79d0029). `bash PC/scripts/contract_drift.sh` exits 0 at that point.

## Waiting on the user
- U1 (git hook that blocks commits which drift from contracts): Fable says no. Asked, no answer yet.
- U2 (recheck about 500 status tags in the design sheet): Fable says defer. The candidates are listed in `SA/edits_SHEET.md` under "Not changed here, for the lead".
- Optional: fix the 8 low rows in `SA/review_recompile.md`. Not asked for.
- Optional: a git-guardrails hook that blocks `commit -a` and `add -A` (retro_part9.md section 2, candidate 2). This changes the user's config, so ask first.
- Merge: the user runs `git merge --ff-only v5-extract-p5 && git push` in the main checkout, on `v5-extract`. The job cannot push.

## Next
Nothing is queued. Ask the user what comes next: U1/U2, the low rows, or new work.

## Suggested skills
- `chief-of-staff` (coordinate), `retro` (for agent sessions that go wrong), `handoff` at the end.
