# Next time: start here (2026-12-20)

Older versions: `git log -- next_time.md`.

## State
- The v5 rebuild is done and pushed: branch `v5-extract` at 6a8145c on origin. Phases 1-2 and Session C parts 1-10 are complete. Nothing is queued.
- Spec (updated to match the code): `v5_architechture/rule_building/report/report_full.pdf` (39 pages).
- Results: `v5_architechture/rule_building/rebuild/session_c/final_report.pdf` (4 pages, part 7). It does not cover the part 8-10 spec fix pass. That pass is in `rebuild/session_c/handoff_part10.md` and in `wiki/rebuild-session-c.md`.
- History per phase: `v5_architechture/wiki/rebuild-session-a.md`, `rebuild-p2-g1/g2/g3.md`, `rebuild-session-c.md`. Decisions: `v5_architechture/rule_building/decisions.md` (tail).
- Open, deferred by Fable (user OK, 2026-12-20): M1, U2. U1 is no. There are 8 optional low rows in `rebuild/session_c/spec_audit/review_recompile.md`.
- The worktree `.claude/worktrees/session-c-p5` (branch `v5-extract-p5`) is merged and can be removed.

## The user's rules
- $0 only. No paid calls. Never set an API key.
- Sonnet writes. Opus and Fable review and make the final call. Many small agents (under 100k tokens, 8 at once at most), reports of 100 words at most.
- Anything for the user: `.tex` to PDF with real tables and figures. Check the rendered pages. Chat is short and plain.
- Commits name their paths. Never `git add -A` or `commit -a`. Ask before pushing.
- Prefs: `v5_architechture/wiki/index.md`.
