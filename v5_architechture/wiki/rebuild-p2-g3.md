# Rebuild phase 2, group G3 (2026-12-19)

On 2026-12-19, the G3 session built paid_gate, conversation, state, window, questions, fact_eval, guard and replay with blind tests.
They were merged into `v5-extract` at `6c3303a`. Tests were fixed against the real G1 backends at `a804c61`.
Source: `rule_building/rebuild/p2/g3/log.md`. Handoff: `next_time_g3.md` at the repo root.

## What happened
- About 1,100 cases and 1,250 G3 tests. Builders that started from the contract before the tests landed passed at once for conversation, questions, window and guard.
- Every code review asked for fixes, so tests alone missed real gaps. The Fable paid_gate review found 7 escape paths (audit-hook liveness, multiprocessing spawn, clients imported before install). The guard review found that a rule outside every circuit was never selected, so its action was allowed.
- 6 disputes went to the arbiter, and every one ruled that the test was wrong.

## Problems and fixes (lessons)
- The disk filled up (six 1.4 GB worktrees plus caches). A file was blanked (state.py at 0 bytes). The user freed space, and the planning session moved the worktrees to sparse checkouts.
- paid_gate tests left real `_llmcache` folders in pytest's shared temp dir, which crashed later pytest runs in every group. Fix: `--basetemp=$(mktemp -d)` and no real `_llmcache` paths.
- A builder ran `git stash` in a shared worktree. The lane brief now forbids stash, checkout, reset and restore.
- Cost: lead contexts grew too large. From then on the planning session set a 120k lead hand-off, reports of at most 100 words, batched launches, one review per module and no re-review.

## User decisions in this session
- Q1-Q3 yes (window floor for unknown tools, replay `--policy` as set answers, accept a ```json fence). Recorded in `p2/g3/user_questions.md`.
- On 2026-12-19, after being asked, the user said "continue". The lead took that as "merge paid_gate now, with no Fable re-review".
